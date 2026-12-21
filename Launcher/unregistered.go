package main

import (
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

// 3.4.1 (ACI-460): a patch letter dropped from the register used to stay in every player's Data/ for good
// and still load in letter order. A retired PATCH-S (October skins) outranked PATCH-L and hid two months
// of skin fixes. The launcher now keeps Data/ to exactly the register plus the stock 3.3.5a archives.

// stockDataMPQs are the archives a stock 3.3.5a install has in Data/ (lower case).
var stockDataMPQs = map[string]bool{
	"common.mpq": true, "common-2.mpq": true, "expansion.mpq": true, "lichking.mpq": true,
	"patch.mpq": true, "patch-2.mpq": true, "patch-3.mpq": true,
}

// stockLocaleMPQs are the archives of a stock locale folder, with the locale (e.g. enus) as %s.
var stockLocaleMPQs = []string{
	"backup-%s.mpq", "base-%s.mpq", "expansion-locale-%s.mpq", "expansion-speech-%s.mpq",
	"lichking-locale-%s.mpq", "lichking-speech-%s.mpq", "locale-%s.mpq", "speech-%s.mpq",
	"patch-%s.mpq", "patch-%s-2.mpq", "patch-%s-3.mpq",
}

// localeDir matches a client locale folder name (enUS, deDE, zhTW, ...).
var localeDir = regexp.MustCompile(`^[a-z]{2}[A-Z]{2}$`)

// registeredMPQs is every archive name the register delivers (lower case): single entries and the
// members of bundles and groups.
func registeredMPQs(pr *PatchRegisterClient) map[string]bool {
	out := map[string]bool{}
	for name, entry := range pr.reg().Patches {
		if isMPQ(name) {
			out[strings.ToLower(name)] = true
		}
		for _, f := range entry.Files {
			if isMPQ(f.Name) {
				out[strings.ToLower(f.Name)] = true
			}
		}
	}
	return out
}

// unregisteredMPQs lists the archives in dataDir and its locale folders that are neither stock nor on the
// register, as paths relative to dataDir. It returns nothing unless the register was fetched and names at
// least one archive, so a failed or empty fetch can never empty Data/.
func unregisteredMPQs(pr *PatchRegisterClient, dataDir string) []string {
	if !pr.fetched {
		return nil
	}
	registered := registeredMPQs(pr)
	if len(registered) == 0 {
		return nil
	}
	entries, err := os.ReadDir(dataDir)
	if err != nil {
		return nil
	}
	var out []string
	for _, d := range entries {
		n := d.Name()
		if d.IsDir() {
			if localeDir.MatchString(n) {
				out = append(out, unregisteredLocaleMPQs(filepath.Join(dataDir, n), n)...)
			}
			continue
		}
		lower := strings.ToLower(n)
		if isMPQ(n) && !stockDataMPQs[lower] && !registered[lower] {
			out = append(out, n)
		}
	}
	return out
}

func unregisteredLocaleMPQs(dir, locale string) []string {
	stock := map[string]bool{}
	for _, f := range stockLocaleMPQs {
		stock[fmt.Sprintf(f, strings.ToLower(locale))] = true
	}
	entries, err := os.ReadDir(dir)
	if err != nil {
		return nil
	}
	var out []string
	for _, d := range entries {
		if !d.IsDir() && isMPQ(d.Name()) && !stock[strings.ToLower(d.Name())] {
			out = append(out, filepath.Join(locale, d.Name()))
		}
	}
	return out
}

// removeUnregisteredMPQs deletes unregisteredMPQs from Data/. Call only while the game is closed: the
// client holds its MPQs open.
func removeUnregisteredMPQs(pr *PatchRegisterClient) []string {
	dataDir := filepath.Join(getAppDirectory(), DataDirectory)
	var removed []string
	for _, rel := range unregisteredMPQs(pr, dataDir) {
		if err := os.Remove(filepath.Join(dataDir, rel)); err != nil {
			logWarning(fmt.Sprintf("Could not remove %s (not on the patch register): %v", rel, err))
			continue
		}
		if memberStore != nil {
			memberStore.ClearVersion(memberKeyPrefix + filepath.Base(rel))
			memberStore.ClearVersion(filepath.Base(rel))
		}
		removed = append(removed, rel)
		logInfo("Removed " + rel + " (not on the patch register and not a stock archive)")
	}
	return removed
}
