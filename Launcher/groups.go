package main

// Launcher groups in the patch list (ACF-167, 3.5.0): several patch letters share one line, and a click on
// that line shows a row per letter with the letter's one-line description.

import (
	"fmt"
	"strings"
)

// maxDescription is the longest description shown. The patch builder allows 80 (DESCRIPTION_MAX in
// cli/lib/patch_register.py); this also cuts what an older register still carries.
const maxDescription = 80

// oneLine puts text on one line, cut at a word to at most maxDescription characters.
func oneLine(text string) string {
	line := []rune(strings.Join(strings.Fields(text), " "))
	if len(line) <= maxDescription {
		return string(line)
	}
	cut := string(line[:maxDescription-3])
	if i := strings.LastIndex(cut, " "); i > 0 {
		cut = cut[:i]
	}
	return strings.TrimRight(cut, " ,;:-") + "..."
}

// GroupMembers returns the letters of a launcher group, or nil for any other entry.
func (c *PatchRegisterClient) GroupMembers(filename string) []WxlFile {
	entry, ok := c.reg().Patches[filename]
	if !ok || entry.BuildSource != "group" {
		return nil
	}
	return entry.Files
}

// memberLetter is "PATCH-I" for "PATCH-I.MPQ".
func memberLetter(name string) string {
	if isMPQ(name) {
		return name[:len(name)-len(".mpq")]
	}
	return name
}

func groupLabel(name string, members int, open bool) string {
	mark := "+" // ASCII, like StateIcons
	if open {
		mark = "-"
	}
	return fmt.Sprintf("[%s] %s (%d patches)", mark, name, members)
}

func groupSummary(members []WxlFile) string {
	names := make([]string, len(members))
	for i, m := range members {
		names[i] = memberLetter(m.Name)
	}
	return oneLine("Contains " + strings.Join(names, ", "))
}

func memberDescription(m WxlFile) string {
	if m.Entry == nil || strings.TrimSpace(m.Entry.Description) == "" {
		return "No description available."
	}
	return oneLine(m.Entry.Description)
}

// memberRow is the list row of one letter in an open group.
func memberRow(pr *PatchRegisterClient, m WxlFile) PatchRow {
	state := "missing"
	if memberStaged(m) {
		state = "pending"
	} else if memberCurrent(pr, m) {
		state = "updated"
	}
	desc := memberDescription(m)
	return PatchRow{
		Filename:    "    " + memberLetter(m.Name),
		State:       state,
		DisplayName: desc,
		Description: desc,
		IsMember:    true,
	}
}
