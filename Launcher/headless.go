package main

// F-241: headless sync for test hosts. `Zeppelin --headless [--channel dev] [--base-url URL]` does what the
// window does on start - launcher self-update, register fetch, download every missing or outdated entry,
// install, realmlist - with no window, prints one SYNC line, and exits:
//   0 = everything current, 1 = a download or install failed, 2 = no register (server down / bad URL).
// It never launches the game. On Linux an open client does not block an install: a file renamed over an
// MPQ a running client holds open leaves that client on the old inode, so a test host can sync while other
// client slots run.

import (
	"fmt"
	"os"
	"runtime"
	"sort"
)

var headless bool

func runHeadless(engine *LauncherEngine) int {
	if runtime.GOOS != "windows" {
		isWowRunning = func() bool { return false }
	}
	pr := engine.PatchRegister
	if !pr.Fetch() {
		fmt.Println("SYNC FAIL register: cannot fetch " + PatchRegisterURL)
		return 2
	}
	if rel := pr.reg().Launcher; rel != nil {
		selfUpdate(rel, logInfo) // re-executes on success; returns when there is nothing to do or it failed
	}
	if isSourceClientMode() {
		removeWarcraftXL(getAppDirectory())
	}
	removeOrphanPieces(pr)
	removeUnregisteredMPQs(pr)
	discardStaleStaged(pr)

	all := pr.GetAllFiles()
	names := make([]string, 0, len(all))
	for n := range all {
		names = append(names, n)
	}
	sort.Strings(names)

	var fetched, failed, pending []string
	for _, name := range names {
		want := all[name]
		have := engine.VersionManager.GetVersion(name)
		exists := engine.CheckFileExists(name)
		if have == want && exists && len(staleBundleMembers(pr, name)) == 0 {
			continue
		}
		progress := make(chan DownloadProgress, 64)
		go func() {
			for range progress {
			}
		}()
		r := performDownload(name, pr, progress, make(chan struct{}))
		close(progress)
		if !r.Success {
			logError(fmt.Sprintf("SYNC %s: %s", name, r.Message))
			failed = append(failed, name)
			continue
		}
		if r.FinalState == "updated" {
			engine.VersionManager.SetVersion(name, want)
		} else if r.FinalState == "pending" { // staged (Windows with the game open): installed below
			pending = append(pending, name)
		}
		fetched = append(fetched, name)
	}
	res := installPendingPatches(pr)
	failed = append(failed, res.FailedPatches...)
	failed = append(failed, res.ValidationFailed...)
	if len(res.FailedPatches)+len(res.ValidationFailed) == 0 {
		for _, n := range pending {
			engine.VersionManager.SetVersion(n, all[n])
		}
	}
	if wow := engine.FindWowInstallation(); wow != "" {
		engine.updateRealmlist(wow)
	}

	ch := channel
	if ch == "" {
		ch = "release"
	}
	status := "OK"
	if len(failed) > 0 {
		status = "FAIL"
	}
	fmt.Printf("SYNC %s channel=%s build=%d entries=%d fetched=%v failed=%v\n",
		status, ch, pr.BuildNumber(), len(names), fetched, failed)
	if len(failed) > 0 {
		return 1
	}
	return 0
}

// exitHeadless runs the headless sync and exits with its code.
func exitHeadless(engine *LauncherEngine) {
	os.Exit(runHeadless(engine))
}
