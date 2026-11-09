package main

import (
	"os"

	"golang.org/x/sys/windows"
)

// redirectStderr points the process's stderr at f. The Go runtime looks up STD_ERROR_HANDLE on every
// write, so a fatal error ("concurrent map writes", a panic on another goroutine) lands in f; a
// -H windowsgui build otherwise has no console and the trace is lost.
func redirectStderr(f *os.File) error {
	if err := windows.SetStdHandle(windows.STD_ERROR_HANDLE, windows.Handle(f.Fd())); err != nil {
		return err
	}
	os.Stderr = f
	return nil
}
