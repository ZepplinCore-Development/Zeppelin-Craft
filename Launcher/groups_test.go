package main

import (
	"encoding/json"
	"path/filepath"
	"strings"
	"testing"
)

const groupRegister = `{"patches": {
 "GROUP-Extras": {"name": "Extras", "build_source": "group", "version": 2, "files": [
  {"name": "PATCH-I.MPQ", "checksum": "aa", "size_mb": 54.4, "version": 21, "entry": {"name": "Icons", "description": "Custom icons"}},
  {"name": "PATCH-T.MPQ", "checksum": "bb", "size_mb": 150.6, "version": 13, "entry": {"name": "T"}}]},
 "PATCH-Q": {"name": "HD", "build_source": "split", "version": 1, "files": [{"name": "PATCH-Q-01.MPQ"}]},
 "PATCH-Z.MPQ": {"name": "Zepcraft", "build_source": "generated", "version": 9}}}`

func groupClient(t *testing.T) *PatchRegisterClient {
	t.Helper()
	pr := &PatchRegisterClient{}
	if err := json.Unmarshal([]byte(groupRegister), &pr.Register); err != nil {
		t.Fatal(err)
	}
	return pr
}

// Only a launcher group opens: a split bundle's pieces are not patch letters.
func TestGroupMembers(t *testing.T) {
	pr := groupClient(t)
	if n := len(pr.GroupMembers("GROUP-Extras")); n != 2 {
		t.Errorf("Extras has %d members, want 2", n)
	}
	for _, k := range []string{"PATCH-Q", "PATCH-Z.MPQ", "nope"} {
		if pr.GroupMembers(k) != nil {
			t.Errorf("%s is not a group", k)
		}
	}
}

func TestMemberRow(t *testing.T) {
	old := memberStore
	defer func() { memberStore = old }()
	memberStore = &VersionManager{versionFile: filepath.Join(t.TempDir(), "v.json"), versions: map[string]string{}}
	m := groupClient(t).GroupMembers("GROUP-Extras")
	pr := groupClient(t)
	row := memberRow(pr, m[0])
	if strings.TrimSpace(row.Filename) != "PATCH-I" || row.DisplayName != "Custom icons" || !row.IsMember || row.State != "missing" {
		t.Errorf("row %+v", row)
	}
	if got := memberRow(pr, m[1]).DisplayName; got != "No description available." {
		t.Errorf("empty description shows %q", got)
	}
}

func TestOneLine(t *testing.T) {
	if got := oneLine("a\n b\tc "); got != "a b c" {
		t.Errorf("got %q", got)
	}
	exact := strings.Repeat("x", maxDescription)
	if oneLine(exact) != exact {
		t.Error("a line of the maximum length must stay whole")
	}
	got := oneLine(strings.Repeat("word \u00e9t\u00e9, ", 40))
	if n := len([]rune(got)); n > maxDescription || !strings.HasSuffix(got, "...") || strings.Contains(got, "\n") {
		t.Errorf("%d characters: %q", n, got)
	}
}
