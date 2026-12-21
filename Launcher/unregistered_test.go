package main

import (
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"
)

func writeFiles(t *testing.T, dir string, names ...string) {
	t.Helper()
	for _, n := range names {
		p := filepath.Join(dir, n)
		os.MkdirAll(filepath.Dir(p), 0755)
		if err := os.WriteFile(p, []byte("x"), 0644); err != nil {
			t.Fatal(err)
		}
	}
}

func liveRegister() *PatchRegisterClient {
	return &PatchRegisterClient{fetched: true, Register: PatchRegister{Patches: map[string]PatchEntry{
		"PATCH-L.MPQ":      {Version: 120},
		"PATCH-Q":          {Version: 35, Files: []WxlFile{{Name: "PATCH-Q-01.MPQ"}, {Name: "PATCH-Q-02.MPQ"}}},
		"GROUP-Terrain":    {Version: 3, Files: []WxlFile{{Name: "PATCH-T.MPQ"}}},
		SourceClientBundle: {Version: 112, Files: []WxlFile{{Name: SourceClientExe}}},
	}}}
}

// A retired letter (PATCH-S), a player's own archive and a stray locale archive go; the register's
// archives (single, bundle piece, group member) and every stock archive stay, whatever their case.
func TestUnregisteredMPQs(t *testing.T) {
	dir := t.TempDir()
	writeFiles(t, dir,
		"common.MPQ", "common-2.MPQ", "expansion.MPQ", "lichking.MPQ", "patch.MPQ", "patch-2.MPQ", "patch-3.MPQ",
		"PATCH-L.MPQ", "patch-q-01.mpq", "PATCH-Q-02.MPQ", "PATCH-T.MPQ",
		"PATCH-S.MPQ", "patch-4.MPQ", "client_versions.json", "PATCH-L.MPQ.bak",
		"enUS/locale-enUS.MPQ", "enUS/patch-enUS-3.MPQ", "enUS/speech-enUS.MPQ", "enUS/backup-enUS.MPQ",
		"enUS/patch-enUS-4.MPQ", "enUS/realmlist.wtf",
		"enUS/Interface/x.MPQ", "Cache/old.MPQ",
	)
	got := unregisteredMPQs(liveRegister(), dir)
	sort.Strings(got)
	want := []string{"PATCH-S.MPQ", filepath.Join("enUS", "patch-enUS-4.MPQ"), "patch-4.MPQ"}
	sort.Strings(want)
	if strings.Join(got, ",") != strings.Join(want, ",") {
		t.Errorf("unregistered %v, want %v", got, want)
	}
}

// No fetch, or a register with no archives, removes nothing.
func TestUnregisteredMPQsNeedsALiveRegister(t *testing.T) {
	dir := t.TempDir()
	writeFiles(t, dir, "PATCH-S.MPQ")
	pr := liveRegister()
	pr.fetched = false
	if got := unregisteredMPQs(pr, dir); len(got) != 0 {
		t.Errorf("unfetched register removed %v", got)
	}
	empty := &PatchRegisterClient{fetched: true, Register: PatchRegister{Patches: map[string]PatchEntry{"WowClient64": {Version: 1}}}}
	if got := unregisteredMPQs(empty, dir); len(got) != 0 {
		t.Errorf("register without archives removed %v", got)
	}
}

// A DEV-channel archive is on the merged register, so it stays.
func TestUnregisteredMPQsKeepsDevOverlay(t *testing.T) {
	dir := t.TempDir()
	writeFiles(t, dir, "PATCH-D.MPQ")
	pr := liveRegister()
	reg := pr.Register
	applyDevOverlay(&reg, &PatchRegister{Patches: map[string]PatchEntry{"PATCH-D.MPQ": {Version: 1}}})
	pr.Register = reg
	if got := unregisteredMPQs(pr, dir); len(got) != 0 {
		t.Errorf("dev archive removed %v", got)
	}
}
