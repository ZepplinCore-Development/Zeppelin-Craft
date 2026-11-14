-- Zeppelin I-440: fog tuner. The client keeps one set of fog multipliers per light area (ZepFogTune); this panel edits
-- the area the camera is in and remembers the values (ZepFogTunerDB[light] = {density, sun, ambient, shafts, haze}).
-- Export lists them as the rows of forever_data\hd_forever_fog_tune.txt, to be shipped for everyone.
ZepFogTunerDB = ZepFogTunerDB or {}

local PARAMS = {
    { "Density",      "How thick the fog is, every layer" },
    { "Sunlight",     "How much sun the fog scatters, every layer" },
    { "Glow",         "The fog's own colour, lit and in shade" },
    { "Light Shafts", "Extra sunlight on the near layer the tree shade cuts (the beams)" },
    { "Distant Haze", "Extra density on the layers that start 500 yards or more away" },
}
local MAXV = 4

local f = CreateFrame("Frame", "ZepFogTunerFrame", UIParent)
f:SetWidth(300); f:SetHeight(392)
f:SetPoint("CENTER", 300, 0)
f:SetBackdrop({ bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background", edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
    tile = true, tileSize = 32, edgeSize = 24, insets = { left = 6, right = 6, top = 6, bottom = 6 } })
f:SetMovable(true); f:EnableMouse(true); f:RegisterForDrag("LeftButton")
f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
f:SetFrameStrata("DIALOG"); f:SetClampedToScreen(true); f:Hide()

local title = f:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
title:SetPoint("TOP", 0, -14); title:SetText("Fog Tuner")
local area = f:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
area:SetPoint("TOP", title, "BOTTOM", 0, -6); area:SetWidth(270)
local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -4, -4)

local current, loading = 0, false
local sliders = {}

local function Values() local v = {} for i = 1, 5 do v[i] = sliders[i]:GetValue() end return v end
local function Push()
    if loading or current == 0 or not ZepFogTune then return end
    local v = Values()
    ZepFogTune(current, v[1], v[2], v[3], v[4], v[5])
    ZepFogTunerDB[current] = v
end
local function Load()
    loading = true
    local v = { 1, 1, 1, 1, 1 }
    if current ~= 0 and ZepFogTune then v = { ZepFogTune(current) } end
    for i = 1, 5 do sliders[i]:SetValue(v[i] or 1) end
    loading = false
end

for i, p in ipairs(PARAMS) do
    local s = CreateFrame("Slider", "ZepFogTunerSlider" .. i, f, "OptionsSliderTemplate")
    s:SetWidth(240); s:SetHeight(16); s:SetPoint("TOP", 0, -34 - i * 44)
    s:SetMinMaxValues(0, MAXV); s:SetValueStep(0.05); s:SetValue(1)
    _G[s:GetName() .. "Low"]:SetText("0"); _G[s:GetName() .. "High"]:SetText(MAXV)
    local label = _G[s:GetName() .. "Text"]
    s.tooltipText = p[2]
    s:SetScript("OnValueChanged", function(self, value)
        value = math.floor(value * 20 + 0.5) / 20
        label:SetText(string.format("%s: %.2f", p[1], value))
        Push()
    end)
    label:SetText(string.format("%s: %.2f", p[1], 1))
    sliders[i] = s
end

local function Button(text, x, y, w, fn)
    local b = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    b:SetWidth(w); b:SetHeight(22); b:SetPoint("BOTTOMLEFT", x, y); b:SetText(text); b:SetScript("OnClick", fn)
    return b
end

-- export box
local box = CreateFrame("Frame", "ZepFogTunerExport", UIParent)
box:SetWidth(420); box:SetHeight(260); box:SetPoint("CENTER")
box:SetBackdrop(f:GetBackdrop()); box:SetFrameStrata("FULLSCREEN_DIALOG"); box:Hide()
local scroll = CreateFrame("ScrollFrame", "ZepFogTunerExportScroll", box, "UIPanelScrollFrameTemplate")
scroll:SetPoint("TOPLEFT", 16, -34); scroll:SetPoint("BOTTOMRIGHT", -34, 44)
local edit = CreateFrame("EditBox", nil, scroll)
edit:SetMultiLine(true); edit:SetFontObject(ChatFontNormal); edit:SetWidth(360); edit:SetAutoFocus(false)
edit:SetScript("OnEscapePressed", function() box:Hide() end)
scroll:SetScrollChild(edit)
local boxTitle = box:CreateFontString(nil, "OVERLAY", "GameFontNormal")
boxTitle:SetPoint("TOP", 0, -14); boxTitle:SetText("Ctrl+A, Ctrl+C, then paste to Claude")
local boxClose = CreateFrame("Button", nil, box, "UIPanelButtonTemplate")
boxClose:SetWidth(80); boxClose:SetHeight(22); boxClose:SetPoint("BOTTOM", 0, 14); boxClose:SetText("Close")
boxClose:SetScript("OnClick", function() box:Hide() end)

local function Export()
    local ids = {}
    for id in pairs(ZepFogTunerDB) do if type(id) == "number" then ids[#ids + 1] = id end end
    table.sort(ids)
    local lines = {}
    for _, id in ipairs(ids) do
        local v = ZepFogTunerDB[id]
        lines[#lines + 1] = string.format("T %d %.2f %.2f %.2f %.2f %.2f", id, v[1], v[2], v[3], v[4], v[5])
    end
    edit:SetText(#lines > 0 and table.concat(lines, "\n") or "(nothing tuned yet)")
    box:Show(); edit:SetFocus(); edit:HighlightText()
end

Button("Reset area", 14, 44, 88, function()
    if current ~= 0 and ZepFogTuneReset then ZepFogTuneReset(current) end
    ZepFogTunerDB[current] = nil
    Load()
end)
Button("Reset all", 106, 44, 88, function()
    for id in pairs(ZepFogTunerDB) do if ZepFogTuneReset then ZepFogTuneReset(id) end end
    ZepFogTunerDB = {}
    Load()
end)
Button("Export", 198, 44, 88, Export)
local note = f:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
note:SetPoint("BOTTOM", 0, 16); note:SetWidth(270)
note:SetText("1.00 = as shipped data. Values multiply Fog Density / Fog Sunlight from the HD menu.")

f:SetScript("OnShow", function() if ZepFogTuneArea then current = ZepFogTuneArea() or 0 end Load() end)

local elapsed = 0
f:SetScript("OnUpdate", function(self, dt)
    elapsed = elapsed + dt
    if elapsed < 0.3 then return end
    elapsed = 0
    if not ZepFogTuneArea then area:SetText("|cffff4040This client has no fog tuning.|r") return end
    local id = ZepFogTuneArea() or 0
    if id ~= current then current = id; Load() end
    if id == 0 then
        area:SetText("No HD fog here (or Volumetric Fog is off)")
    else
        local zone, sub = GetRealZoneText() or "", GetSubZoneText() or ""
        local mine = ZepFogTunerDB[id] and "  |cff40ff40(tuned by you)|r" or ""
        area:SetText(string.format("%s%s  -  area %d%s", zone, sub ~= "" and (", " .. sub) or "", id, mine))
    end
end)

local ev = CreateFrame("Frame")
ev:RegisterEvent("PLAYER_LOGIN")
ev:SetScript("OnEvent", function()
    if type(ZepFogTunerDB) ~= "table" then ZepFogTunerDB = {} end
    if not ZepFogTune then return end
    for id, v in pairs(ZepFogTunerDB) do
        if type(id) == "number" and type(v) == "table" then ZepFogTune(id, v[1] or 1, v[2] or 1, v[3] or 1, v[4] or 1, v[5] or 1) end
    end
end)

SLASH_ZEPFOGTUNER1 = "/fogtune"
SLASH_ZEPFOGTUNER2 = "/fogtuner"
SlashCmdList["ZEPFOGTUNER"] = function() if f:IsShown() then f:Hide() else f:Show() end end
