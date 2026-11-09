package main

import (
	"os"
	"path/filepath"
	"sync"
	"testing"
	"time"
)

// I-405 (3.3.3): the pending-install check never sees the file a download is writing - a split-bundle
// piece is a different name from the launcher line ("PATCH-Q-02.MPQ" vs "PATCH-Q"), which 3.3.1 missed.
func TestStagedNamesSkipActiveDownload(t *testing.T) {
	tmp := getTempDownloadDir()
	piece := filepath.Join(tmp, "PATCH-Q-02.MPQ")
	staged := filepath.Join(tmp, "PATCH-Z.MPQ")
	for _, p := range []string{piece, staged} {
		os.WriteFile(p, []byte("x"), 0644)
		defer os.Remove(p)
	}

	setActiveDownload(piece)
	defer activeDownload.Store("")
	names := map[string]bool{}
	for _, n := range stagedNames(tmp) {
		names[n] = true
	}
	if names["PATCH-Q-02.MPQ"] || !names["PATCH-Z.MPQ"] {
		t.Fatalf("staged names %v: want PATCH-Z.MPQ only, never the piece being written", names)
	}
	for _, p := range getPendingPatches("PATCH-Q") {
		if p == "PATCH-Q-02.MPQ" {
			t.Fatal("the piece being written is listed as pending")
		}
	}

	activeDownload.Store("")
	found := false
	for _, n := range stagedNames(tmp) {
		found = found || n == "PATCH-Q-02.MPQ"
	}
	if !found {
		t.Fatal("a finished staged piece must still install")
	}
}

// The UI worker runs functions one at a time and in order, and do() from inside the worker neither
// blocks nor runs re-entrantly.
func TestUILoopSerialAndReentrant(t *testing.T) {
	l := newUILoop()
	var mu sync.Mutex
	var order []int
	running := 0
	done := make(chan struct{})
	gate := make(chan struct{})
	l.do(func() { <-gate }) // hold the worker until all 200 are queued
	for i := 0; i < 200; i++ {
		i := i
		l.do(func() {
			mu.Lock()
			running++
			if running != 1 {
				t.Error("two UI functions ran at once")
			}
			order = append(order, i)
			mu.Unlock()
			if i == 0 {
				l.do(func() { close(done) }) // queued behind the other 199
			}
			mu.Lock()
			running--
			mu.Unlock()
		})
	}
	close(gate)
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("worker stalled")
	}
	mu.Lock()
	defer mu.Unlock()
	if len(order) != 200 {
		t.Fatalf("ran %d of 200 before the re-entrant one", len(order))
	}
	for i, v := range order {
		if i != v {
			t.Fatalf("out of order at %d: %d", i, v)
		}
	}
}
