package main

import (
	"os"
	"testing"
)

// The game is never running during the tests, whatever runs on the build machine; a test that needs it
// running sets isWowRunning itself.
func TestMain(m *testing.M) {
	isWowRunning = func() bool { return false }
	os.Exit(m.Run())
}
