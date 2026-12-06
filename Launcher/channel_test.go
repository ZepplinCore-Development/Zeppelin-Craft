package main

import "testing"

// F-241: a DEV entry replaces the release one, its file and bundle members download from DEV/<folder>/,
// and everything else keeps coming from the release folders. Without --channel dev nothing moves.
func TestDevOverlayRoutesOnlyDevFiles(t *testing.T) {
	oldBase := BaseURL
	setBaseURL("http://srv:8111/")
	defer setBaseURL(oldBase)
	defer func() { channel = "" }()

	reg := PatchRegister{Patches: map[string]PatchEntry{
		"PATCH-Z.MPQ": {Version: 5},
		"PATCH-A.MPQ": {Version: 2},
		"WowClient64": {Version: 1, Files: []WxlFile{{Name: "WowClient64.exe"}, {Name: "XvidDecoder.dll"}}},
	}}
	dev := PatchRegister{
		Patches: map[string]PatchEntry{
			"PATCH-Z.MPQ": {Version: 6},
			"WowClient64": {Version: 9, Files: []WxlFile{{Name: "WowClient64.exe"}}},
		},
		Launcher: &LauncherRelease{Version: "9.9.9"},
	}
	applyDevOverlay(&reg, &dev)
	defer applyDevOverlay(&PatchRegister{}, &PatchRegister{})

	if reg.Patches["PATCH-Z.MPQ"].Version != 6 || reg.Patches["PATCH-A.MPQ"].Version != 2 {
		t.Fatalf("merge: %+v", reg.Patches)
	}
	if reg.Patches["WowClient64"].Version != 9 || reg.Launcher == nil || reg.Launcher.Version != "9.9.9" {
		t.Fatalf("dev bundle / launcher not applied: %+v %+v", reg.Patches["WowClient64"], reg.Launcher)
	}

	channel = "" // release launcher: never DEV/, even with a stale overlay
	if got := downloadBaseURL("PATCH-Z.MPQ"); got != "http://srv:8111/MPQ/" {
		t.Errorf("release PATCH-Z from %s", got)
	}
	channel = ChannelDev
	for name, want := range map[string]string{
		"PATCH-Z.MPQ":     "http://srv:8111/DEV/MPQ/",
		"WowClient64.exe": "http://srv:8111/DEV/EXE64/",
		"PATCH-A.MPQ":     "http://srv:8111/MPQ/",
		"XvidDecoder.dll": "http://srv:8111/EXE64/", // not a member of the DEV bundle
	} {
		if got := downloadBaseURL(name); got != want {
			t.Errorf("%s from %s, want %s", name, got, want)
		}
	}
	if got := launcherURL(); got != "http://srv:8111/DEV/LAUNCHER/" {
		t.Errorf("launcher from %s", got)
	}
}
