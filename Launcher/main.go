package main

import (
	"fmt"
	"os"
	"path/filepath"
	"runtime/debug"
	"time"

	"fyne.io/fyne/v2/app"
)

func main() {
	initLogger()

	// Catch panics and write to crash log (critical for -H windowsgui on Windows)
	defer func() {
		if r := recover(); r != nil {
			msg := fmt.Sprintf("FATAL PANIC: %v\n%s", r, debug.Stack())
			logError(msg)
			// Also write to a crash file in case logger isn't working
			crashPath := filepath.Join(getAppDirectory(), "crash.log")
			os.WriteFile(crashPath, []byte(msg), 0644)
		}
	}()

	logInfo(fmt.Sprintf("Zeppelin Launcher v%s starting", AppVersion))
	captureCrashOutput()
	cleanupSelfUpdate() // F-224: the previous binary a self-update left behind

	a := app.New()
	a.Settings().SetTheme(&zeppelinTheme{})

	engine := NewLauncherEngine()

	ui := buildMainWindow(a, engine)
	ui.window.SetIcon(resourceIconPng)

	ui.startApp()
	ui.window.ShowAndRun()
}

// captureCrashOutput sends the process's stderr to logs/crash.log (3.3.3). A Go fatal error on a goroutine
// other than main bypasses the recover above and is written only to stderr, which a -H windowsgui build
// does not have: the launcher just vanished with nothing in debug.log (I-405). The file is appended to,
// with a marker per start, so the trace survives the player restarting the launcher.
func captureCrashOutput() {
	dir := filepath.Join(getAppDirectory(), "logs")
	os.MkdirAll(dir, 0755)
	f, err := os.OpenFile(filepath.Join(dir, "crash.log"), os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644)
	if err != nil {
		logWarning(fmt.Sprintf("crash.log: %v", err))
		return
	}
	fmt.Fprintf(f, "\n--- Zeppelin Launcher v%s started %s ---\n", AppVersion, time.Now().Format(time.RFC3339))
	if err := redirectStderr(f); err != nil {
		logWarning(fmt.Sprintf("crash.log: redirect stderr: %v", err))
	}
}
