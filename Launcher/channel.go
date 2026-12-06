package main

// F-241: the DEV channel. A test host runs the launcher with --channel dev. On top of the release register
// it reads DEV/patch_register.json, whose entries replace or add to the release ones; every file of a DEV
// entry (and of its bundle members) downloads from DEV/<the same folder as release>, e.g. DEV/EXE64/.
// A DEV "launcher" block replaces the release one and is served from DEV/LAUNCHER/. Release launchers never
// read DEV/, so publishing a test build there cannot reach players.

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strings"
	"sync"
	"time"
)

const ChannelDev = "dev"

var (
	channel    = "" // "" = release; ChannelDev = release + the DEV overlay
	devMu      sync.RWMutex
	devServed  = map[string]bool{} // file and bundle-member names the DEV overlay serves
	devLaunchr = false             // the DEV register carries its own launcher block
)

func devChannel() bool { return channel == ChannelDev }

// fetchDevRegister reads DEV/patch_register.json. A missing one (404) is an empty overlay, not an error.
func fetchDevRegister() (*PatchRegister, error) {
	client := &http.Client{Timeout: time.Duration(Timeout) * time.Second}
	resp, err := client.Get(DevBaseURL + "patch_register.json")
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode == http.StatusNotFound {
		return &PatchRegister{}, nil
	}
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("HTTP %s", resp.Status)
	}
	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, err
	}
	var dev PatchRegister
	if err := json.Unmarshal(body, &dev); err != nil {
		return nil, err
	}
	return &dev, nil
}

// applyDevOverlay merges dev into reg and records which names DEV/ serves.
func applyDevOverlay(reg *PatchRegister, dev *PatchRegister) {
	served := map[string]bool{}
	if reg.Patches == nil {
		reg.Patches = map[string]PatchEntry{}
	}
	for name, e := range dev.Patches {
		reg.Patches[name] = e
		served[name] = true
		for _, f := range e.Files {
			served[f.Name] = true
		}
	}
	if dev.Launcher != nil {
		reg.Launcher = dev.Launcher
	}
	devMu.Lock()
	devServed = served
	devLaunchr = dev.Launcher != nil
	devMu.Unlock()
	if len(served) > 0 {
		logInfoOnce(fmt.Sprintf("dev:%d:%v", len(dev.Patches), dev.Launcher != nil),
			fmt.Sprintf("DEV channel: %d entries override the release register", len(dev.Patches)))
	}
}

func isDevServed(name string) bool {
	devMu.RLock()
	defer devMu.RUnlock()
	return devServed[name]
}

// devURL moves a release folder URL under DEV/ (MPQ/ -> DEV/MPQ/).
func devURL(releaseURL string) string {
	if strings.HasPrefix(releaseURL, BaseURL) {
		return DevBaseURL + strings.TrimPrefix(releaseURL, BaseURL)
	}
	return releaseURL
}

// launcherURL is the folder the self-update binary comes from.
func launcherURL() string {
	devMu.RLock()
	defer devMu.RUnlock()
	if devLaunchr {
		return DevBaseURL + "LAUNCHER/"
	}
	return LauncherURL
}
