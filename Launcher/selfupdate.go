package main

// F-224: launcher self-update.
//
// The register may carry a top-level "launcher" block naming the current launcher version and one binary
// per OS, served from LAUNCHER/. When it is newer than this build, the launcher downloads its own
// replacement next to itself, verifies the md5, swaps it in (Windows: the running exe is renamed to .old,
// which Windows allows; Linux: renamed over the running binary) and restarts. Launchers older than 3.1.0
// ignore the block, so they are replaced once by hand.

import (
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"time"

	"fyne.io/fyne/v2/dialog"
)

type LauncherAsset struct {
	File     string  `json:"file"`
	Checksum string  `json:"checksum"`
	SizeMB   float64 `json:"size_mb"`
}

type LauncherRelease struct {
	Version string         `json:"version"`
	Windows *LauncherAsset `json:"windows,omitempty"`
	Linux   *LauncherAsset `json:"linux,omitempty"`
}

// asset is the binary for this OS, or nil.
func (r *LauncherRelease) asset() *LauncherAsset {
	if r == nil {
		return nil
	}
	if runtime.GOOS == "windows" {
		return r.Windows
	}
	return r.Linux
}

// versionNewer reports whether dotted version a is newer than b ("3.10.0" > "3.9.2").
func versionNewer(a, b string) bool {
	pa, pb := strings.Split(a, "."), strings.Split(b, ".")
	for i := 0; i < len(pa) || i < len(pb); i++ {
		var x, y int
		if i < len(pa) {
			x, _ = strconv.Atoi(pa[i])
		}
		if i < len(pb) {
			y, _ = strconv.Atoi(pb[i])
		}
		if x != y {
			return x > y
		}
	}
	return false
}

func selfPath() (string, error) {
	exe, err := os.Executable()
	if err != nil {
		return "", err
	}
	if real, err := filepath.EvalSymlinks(exe); err == nil {
		return real, nil
	}
	return exe, nil
}

// cleanupSelfUpdate removes the previous binary a Windows self-update left behind.
func cleanupSelfUpdate() {
	if self, err := selfPath(); err == nil {
		os.Remove(self + ".old")
		os.Remove(self + ".new")
	}
}

// updateAttemptFile records the version last attempted, so a release whose binary still reports an older
// version cannot make the launcher update and restart in a loop.
func updateAttemptFile() string {
	return filepath.Join(getAppDirectory(), "logs", "launcher_update_attempt")
}

// launcherUpdateAvailable reports whether the register names a newer launcher for this OS that has not
// already been installed once and come back older (the loop guard, see updateAttemptFile).
func launcherUpdateAvailable(rel *LauncherRelease) bool {
	a := rel.asset()
	if a == nil || a.File == "" || !versionNewer(rel.Version, AppVersion) {
		return false
	}
	if prev, err := os.ReadFile(updateAttemptFile()); err == nil && strings.TrimSpace(string(prev)) == rel.Version {
		logWarningOnce("guard:"+rel.Version, fmt.Sprintf("Launcher update to v%s was already attempted and this is still v%s - skipping", rel.Version, AppVersion))
		return false
	}
	return true
}

// selfUpdate replaces and restarts the launcher when the register names a newer release. It returns
// without doing anything when there is none, and logs and returns when any step fails, so the current
// launcher keeps working. On success it does not return.
func selfUpdate(rel *LauncherRelease, status func(string)) {
	if !launcherUpdateAvailable(rel) {
		return
	}
	a := rel.asset()
	self, err := selfPath()
	if err != nil {
		logError(fmt.Sprintf("Launcher update: cannot locate own binary: %v", err))
		return
	}

	status(fmt.Sprintf("Updating launcher to v%s...", rel.Version))
	logInfo(fmt.Sprintf("Launcher update: v%s -> v%s from %s", AppVersion, rel.Version, launcherURL()+a.File))
	// The attempt is recorded only once the new binary is installed (3.3.2). Recording it up front made a
	// single failed download (slow link, dropped connection) skip that release for good, leaving the
	// player on the old launcher.

	newPath := self + ".new"
	fail := func(msg string, err error) {
		os.Remove(newPath)
		logError(fmt.Sprintf("Launcher update: %s: %v", msg, err))
		status("Launcher update failed - see the log")
	}

	client := &http.Client{Timeout: 60 * time.Minute} // ~35 MB; a slow remote link needs far more than 10 min
	resp, err := client.Get(launcherURL() + a.File)
	if err != nil {
		fail("download", err)
		return
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		fail("download", fmt.Errorf("HTTP %s", resp.Status))
		return
	}
	out, err := os.OpenFile(newPath, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0755)
	if err != nil {
		fail("create "+newPath, err)
		return
	}
	_, err = io.Copy(out, resp.Body)
	out.Close()
	if err != nil {
		fail("download", err)
		return
	}
	if sum, err := fileMD5(newPath); err != nil || !strings.EqualFold(sum, a.Checksum) {
		fail("checksum", fmt.Errorf("got %s, register says %s", sum, a.Checksum))
		return
	}

	if runtime.GOOS == "windows" {
		// A running exe cannot be replaced but can be renamed; the .old copy is removed on the next start.
		os.Remove(self + ".old")
		if err := os.Rename(self, self+".old"); err != nil {
			fail("rename running launcher", err)
			return
		}
		if err := os.Rename(newPath, self); err != nil {
			os.Rename(self+".old", self)
			fail("install new launcher", err)
			return
		}
	} else if err := os.Rename(newPath, self); err != nil {
		fail("install new launcher", err)
		return
	}

	os.MkdirAll(filepath.Dir(updateAttemptFile()), 0755)
	os.WriteFile(updateAttemptFile(), []byte(rel.Version), 0644) // loop guard: see updateAttemptFile

	if headless && runtime.GOOS != "windows" { // F-241: keep the PID, so the caller waits for the synced result
		logInfo(fmt.Sprintf("Launcher update: v%s installed, re-executing", rel.Version))
		if err := reexecSelf(self); err != nil {
			logError(fmt.Sprintf("Launcher update: re-exec v%s: %v", rel.Version, err))
		}
		return
	}
	cmd := exec.Command(self, os.Args[1:]...)
	cmd.Dir = filepath.Dir(self)
	if err := cmd.Start(); err != nil {
		logError(fmt.Sprintf("Launcher update: installed v%s but could not restart it: %v", rel.Version, err))
		status(fmt.Sprintf("Launcher updated to v%s - please restart it", rel.Version))
		return
	}
	logInfo(fmt.Sprintf("Launcher update: v%s installed, restarting", rel.Version))
	os.Exit(0)
}

// selfUpdateRetry is how long a session waits before trying a failed launcher update again: each try
// pauses the patch downloads.
const selfUpdateRetry = 10 * time.Minute

// checkLauncherUpdate (UI worker) puts a newer launcher ahead of every download (3.3.3). It runs at
// startup and on every register poll. A download in progress is cancelled - an archive keeps its .part
// and resumes after the restart - and the update starts once it has stopped (handleResult).
func (ui *MainUI) checkLauncherUpdate() {
	rel := ui.engine.PatchRegister.reg().Launcher
	ui.state.mu.Lock()
	busy := ui.state.selfUpdating ||
		(!ui.state.selfUpdateFailedAt.IsZero() && time.Since(ui.state.selfUpdateFailedAt) < selfUpdateRetry)
	ui.state.mu.Unlock()
	if busy || !launcherUpdateAvailable(rel) {
		return
	}

	ui.state.mu.Lock()
	ui.state.selfUpdating = true
	downloading := ui.state.isUpdating
	if downloading {
		ui.state.selfUpdateWaiting = rel
	}
	ui.state.mu.Unlock()

	if downloading {
		logInfo(fmt.Sprintf("Launcher v%s available - pausing the download to update first", rel.Version))
		ui.statusLabel.SetText(fmt.Sprintf("Launcher v%s available - pausing downloads to update...", rel.Version))
		ui.cancelDownload()
		return
	}
	ui.runSelfUpdate(rel)
}

// runSelfUpdate downloads and installs the new launcher off the UI worker. On success the process
// restarts into it; on failure the downloads carry on and the update is tried again later.
func (ui *MainUI) runSelfUpdate(rel *LauncherRelease) {
	go func() {
		selfUpdate(rel, ui.setStatus) // does not return on success
		ui.do(func() {
			ui.state.mu.Lock()
			ui.state.selfUpdating = false
			ui.state.selfUpdateFailedAt = time.Now()
			ui.state.mu.Unlock()
			ui.populateTable()
			ui.processQueue()
		})
	}()
}

// updateNoticeFile records the version whose "launcher updated" message was shown.
func updateNoticeFile() string {
	return filepath.Join(getAppDirectory(), "logs", "launcher_update_noticed")
}

// showLauncherUpdatedNotice (UI worker) tells the player once that the launcher updated itself. The
// self-update that installed this build wrote its version to updateAttemptFile (3.3.1 and 3.3.2 do so
// as well), so the message also shows after an update from an older launcher.
func (ui *MainUI) showLauncherUpdatedNotice() {
	attempted, err := os.ReadFile(updateAttemptFile())
	if err != nil || strings.TrimSpace(string(attempted)) != AppVersion {
		return
	}
	if noticed, err := os.ReadFile(updateNoticeFile()); err == nil && strings.TrimSpace(string(noticed)) == AppVersion {
		return
	}
	os.WriteFile(updateNoticeFile(), []byte(AppVersion), 0644)
	logInfo(fmt.Sprintf("Launcher updated to v%s - notice shown", AppVersion))
	ui.statusLabel.SetText(fmt.Sprintf("Launcher updated to v%s", AppVersion))
	dialog.ShowInformation("Launcher updated",
		fmt.Sprintf("Your launcher has been updated to version %s.\n\nDownloads carry on from where they left off.", AppVersion),
		ui.window)
}
