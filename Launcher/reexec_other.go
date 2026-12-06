//go:build !windows

package main

import (
	"os"
	"syscall"
)

// reexecSelf replaces this process with the binary at self, same args and env (F-241 headless self-update:
// the caller waiting on our PID then waits on the new launcher, not on a detached child).
func reexecSelf(self string) error {
	return syscall.Exec(self, append([]string{self}, os.Args[1:]...), os.Environ())
}
