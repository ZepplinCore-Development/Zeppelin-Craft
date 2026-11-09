package main

import (
	"fmt"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"

	ps "github.com/mitchellh/go-ps"
)

// isWowRunning reports whether the game is running. A variable so tests do not depend on the host's
// process list (a test client running on the build machine made the resume test stage its piece).
var isWowRunning = wowProcessRunning

func wowProcessRunning() bool {
	processes, err := ps.Processes()
	if err != nil {
		logWarning(fmt.Sprintf("Failed to list processes: %v", err))
		return false
	}
	for _, p := range processes {
		if strings.EqualFold(p.Executable(), LegacyWowExe) || strings.EqualFold(p.Executable(), SourceClientExe) {
			return true
		}
	}
	return false
}

// stagedNames lists the files staged in the temp dir by member name: top-level files as-is, plus every
// file under Extensions/ by its slash-separated relative path (the name it was registered under).
func stagedNames(tempDir string) []string {
	entries, err := os.ReadDir(tempDir)
	if err != nil {
		return nil
	}
	// 3.3.3 (I-405): never the file a download is writing right now. Up to 3.3.2 the 10 s check excluded
	// only the launcher line being downloaded ("PATCH-Q"), not the piece on disk ("PATCH-Q-02.MPQ"), so
	// every tick of a bundle download size-checked the half-written piece, failed it and tried to delete
	// it - and wrote the status line while the download did, which crashed the launcher.
	active := activeDownloadName()
	var names []string
	for _, entry := range entries {
		if !entry.IsDir() && entry.Name() != active {
			names = append(names, entry.Name())
		}
	}
	extRoot := filepath.Join(tempDir, wxlExtensionsDir)
	filepath.WalkDir(extRoot, func(path string, d os.DirEntry, err error) error {
		if err != nil || d.IsDir() {
			return nil
		}
		if rel, rerr := filepath.Rel(tempDir, path); rerr == nil && filepath.ToSlash(rel) != active {
			names = append(names, filepath.ToSlash(rel))
		}
		return nil
	})
	return names
}

func getPendingPatches(excludeDownloading string) []string {
	tempDir := getTempDownloadDir()

	var pending []string
	for _, name := range stagedNames(tempDir) {
		lower := strings.ToLower(name)
		_, isWxl := appBinarySubdir(name)
		if strings.HasSuffix(lower, ".mpq") || strings.HasSuffix(lower, ".exe") || isWxl {
			if excludeDownloading != "" && name == excludeDownloading {
				continue
			}
			pending = append(pending, name)
		}
	}
	return pending
}

// discardStaleStaged deletes staged client binaries that are not the build the register now lists (a
// newer one shipped after they were staged), so they are downloaded again instead of sitting "pending"
// and being installed over the current build. Never called while a download runs: a partial file
// would not match.
func discardStaleStaged(pr *PatchRegisterClient) {
	tempDir := getTempDownloadDir()
	for _, name := range stagedNames(tempDir) {
		path := filepath.Join(tempDir, name)
		if pr.MemberChecksum(name) != "" && !checksumMatches(pr, name, path) {
			logInfo("Discarding stale staged " + name)
			os.Remove(path)
		}
	}
}

type InstallResult struct {
	InstalledCount   int
	FailedPatches    []string
	ValidationFailed []string
}

func installPendingPatches(pr *PatchRegisterClient) InstallResult {
	tempDir := getTempDownloadDir()
	dataDir := filepath.Join(getAppDirectory(), DataDirectory)
	os.MkdirAll(dataDir, 0755)

	result := InstallResult{}

	for _, name := range stagedNames(tempDir) {
		lower := strings.ToLower(name)
		wxlSub, isWxl := appBinarySubdir(name) // WarcraftXL or source-client (F-224) binary
		if !strings.HasSuffix(lower, ".mpq") && !strings.HasSuffix(lower, ".exe") && !isWxl {
			continue
		}

		tempFile := filepath.Join(tempDir, name)

		var targetFile string
		if isWxl { // F-195: WarcraftXL binary → app dir (host under Utils/, extensions under Extensions/)
			dir := getAppDirectory()
			if wxlSub != "" {
				dir = filepath.Join(dir, wxlSub)
			}
			targetFile = filepath.Join(dir, name)
			os.MkdirAll(filepath.Dir(targetFile), 0755)
		} else if strings.HasSuffix(lower, ".mpq") {
			targetFile = filepath.Join(dataDir, name)
		} else {
			targetFile = filepath.Join(getAppDirectory(), name)
		}

		if !validatePendingPatchFile(pr, name, tempFile) {
			logError(fmt.Sprintf("Pending patch validation failed: %s - removing", name))
			result.FailedPatches = append(result.FailedPatches, name)
			result.ValidationFailed = append(result.ValidationFailed, name)
			os.Remove(tempFile)
			if memberStore != nil {
				memberStore.ClearVersion(stagedKeyPrefix + name)
			}
			continue
		}

		os.Remove(targetFile)
		if err := os.Rename(tempFile, targetFile); err != nil {
			result.FailedPatches = append(result.FailedPatches, name)
			logError(fmt.Sprintf("Failed to install pending patch %s: %v", name, err))
			continue
		}

		result.InstalledCount++
		recordInstalledMember(pr, name) // a bundle member: remember the md5 it was installed at
		logInfo(fmt.Sprintf("Installed pending patch: %s", name))
	}

	return result
}

func validatePendingPatchFile(pr *PatchRegisterClient, filename, tempFile string) bool {
	if pr.MemberChecksum(filename) != "" { // a client binary: same size every build, so compare md5
		ok := checksumMatches(pr, filename, tempFile)
		logInfo(fmt.Sprintf("Pending patch checksum validation: %v for %s", ok, filename))
		return ok
	}

	expectedSize := getServerFileSize(downloadBaseURL(filename) + filepath.ToSlash(filename))

	if expectedSize < 0 {
		logWarning(fmt.Sprintf("Could not get server file size for %s - skipping validation", filename))
		return true
	}

	info, err := os.Stat(tempFile)
	if err != nil {
		logError(fmt.Sprintf("Error stating pending patch %s: %v", filename, err))
		return false
	}

	if info.Size() == expectedSize {
		logInfo(fmt.Sprintf("Pending patch validation: PASSED for %s", filename))
		return true
	}
	logError(fmt.Sprintf("Pending patch validation: FAILED for %s (expected %d, got %d)", filename, expectedSize, info.Size()))
	return false
}

func getServerFileSize(url string) int64 {
	client := &http.Client{Timeout: time.Duration(Timeout) * time.Second}
	req, err := http.NewRequest("HEAD", url, nil)
	if err != nil {
		return -1
	}
	resp, err := client.Do(req)
	if err != nil {
		return -1
	}
	defer resp.Body.Close()
	return resp.ContentLength
}
