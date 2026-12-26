package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"sync"
	"time"
)

// WxlFile is one member of a bundle entry (F-195): a real file downloaded as part of a single logical
// launcher line. The bundle's Version bumps whenever any member's checksum changes.
type WxlFile struct {
	Name     string      `json:"name"`
	Checksum string      `json:"checksum"`
	SizeMB   float64     `json:"size_mb"`
	Version  int         `json:"version,omitempty"` // group bundles (3.3.2): the member's own patch version
	Entry    *PatchEntry `json:"entry,omitempty"`   // group bundles: the letter's full register entry (3.5.0 reads its description)
}

type PatchEntry struct {
	Name         string    `json:"name"`
	Description  string    `json:"description"`
	Requires     []string  `json:"requires"`
	RequiredFor  []string  `json:"required_for"`
	BuildSource  string    `json:"build_source"`
	Version      int       `json:"version"`
	SizeMB       float64   `json:"size_mb"`
	Checksum     string    `json:"checksum"`
	LastModified string    `json:"last_modified"`
	Files        []WxlFile `json:"files,omitempty"` // non-empty => this entry is a multi-file bundle
}

type ServerMetadata struct {
	BuildNumber         int    `json:"build_number"`
	LastBuildTimestamp  string `json:"last_build_timestamp"`
	DBCVersion          int    `json:"dbc_version"`
	PatchBuilderVersion string `json:"patch_builder_version"`
}

type PatchRegister struct {
	FormatVersion  string                `json:"format_version"`
	LastUpdated    string                `json:"last_updated"`
	ServerMetadata ServerMetadata        `json:"server_metadata"`
	Patches        map[string]PatchEntry `json:"patches"`
	Launcher       *LauncherRelease      `json:"launcher,omitempty"` // F-224: self-update; older launchers ignore it
}

type PatchRegisterClient struct {
	mu         sync.RWMutex // 3.3.3: Fetch (UI worker) replaces Register while the download goroutine reads it
	Register   PatchRegister
	fetched    bool
	modeLogged bool
}

func NewPatchRegisterClient() *PatchRegisterClient {
	return &PatchRegisterClient{}
}

func (c *PatchRegisterClient) Fetch() bool {
	client := &http.Client{Timeout: time.Duration(Timeout) * time.Second}
	resp, err := client.Get(PatchRegisterURL)
	if err != nil {
		logError(fmt.Sprintf("Failed to fetch patch register: %v", err))
		return false
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		logError(fmt.Sprintf("Failed to read patch register: %v", err))
		return false
	}

	var reg PatchRegister
	if err := json.Unmarshal(body, &reg); err != nil {
		logError(fmt.Sprintf("Failed to parse patch register: %v", err))
		return false
	}
	if devChannel() { // F-241: a DEV fetch failure fails the whole fetch, so a test host never runs release-only by accident
		dev, err := fetchDevRegister()
		if err != nil {
			logError(fmt.Sprintf("Failed to fetch DEV register: %v", err))
			return false
		}
		applyDevOverlay(&reg, dev)
	}

	c.mu.Lock()
	c.Register = reg
	c.mu.Unlock()
	c.fetched = true
	_, source := reg.Patches[SourceClientBundle] // F-224: the register decides which client this install runs
	if sourceClientMode.Swap(source) != source || !c.modeLogged {
		c.modeLogged = true
		logInfo("Client: " + gameExecutable())
	}
	return true
}

// reg is the current register; read it through here, never c.Register, from any goroutine.
func (c *PatchRegisterClient) reg() PatchRegister {
	c.mu.RLock()
	defer c.mu.RUnlock()
	return c.Register
}

func (c *PatchRegisterClient) BuildNumber() int {
	return c.reg().ServerMetadata.BuildNumber
}

// BundleFiles returns the member files of a bundle entry (an entry carrying a non-empty Files list, e.g.
// the "WarcraftXL" framework bundle), and ok=false for an ordinary single-file entry.
func (c *PatchRegisterClient) BundleFiles(filename string) ([]WxlFile, bool) {
	entry, ok := c.reg().Patches[filename]
	if !ok || len(entry.Files) == 0 {
		return nil, false
	}
	return entry.Files, true
}

// hexVersion is the display form of a version: the register and the local version store keep it as a
// decimal string (what update detection compares), the Version column shows it as uppercase hex, which
// the patch builder caps at 5 digits.
func hexVersion(version string) string {
	if n, err := strconv.Atoi(version); err == nil && n >= 0 {
		return fmt.Sprintf("%X", n)
	}
	return version
}

func (c *PatchRegisterClient) GetAllFiles() map[string]string {
	result := make(map[string]string)
	for filename, entry := range c.reg().Patches {
		if isSourceClientMode() && legacyEntry(filename) { // F-224: the x64 client replaces Wow.exe + WarcraftXL
			continue
		}
		result[filename] = fmt.Sprintf("%d", entry.Version)
	}
	return result
}

func (c *PatchRegisterClient) GetPatchInfo(filename string) (PatchEntry, bool) {
	entry, ok := c.reg().Patches[filename]
	return entry, ok
}

func (c *PatchRegisterClient) GetDisplayName(filename string) string {
	entry, ok := c.reg().Patches[filename]
	if !ok || entry.Name == "" {
		return filename
	}
	return entry.Name
}
