-- Zeppelin I-440: fog tuner. Shows the fog data driving the area the camera is in (ZepFogTuneArea: the light, its fog
-- setting and each layer's values at the current time) and scales each layer's density, sunlight and glow
-- (ZepFogTune). The client keeps the scales per light and rewrites ZepFogTune.txt in the game folder on every change.
local PARAMS = {
    { "Density",  "How thick this layer is. Data value x 0.01 = fog per yard." },
    { "Sunlight", "How much sun this layer scatters (the data's sun intensity)." },
    { "Glow",     "The layer's own colour, lit and in shade." },
}
local MAXV, LAYERS, PER = 4, 3, 12

local f = CreateFrame("Frame", "ZepFogTunerFrame", UIParent)
f:SetWidth(330); f:SetHeight(656)
f:SetPoint("RIGHT", -40, 0)
f:SetBackdrop({ bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background", edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
    tile = true, tileSize = 32, edgeSize = 24, insets = { left = 6, right = 6, top = 6, bottom = 6 } })
f:SetMovable(true); f:EnableMouse(true); f:RegisterForDrag("LeftButton")
f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
f:SetFrameStrata("DIALOG"); f:SetClampedToScreen(true); f:Hide()

local title = f:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
title:SetPoint("TOP", 0, -14); title:SetText("Fog Tuner")
local area = f:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
area:SetPoint("TOP", title, "BOTTOM", 0, -6); area:SetWidth(300)
local source = f:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
source:SetPoint("TOP", area, "BOTTOM", 0, -3); source:SetWidth(300)
local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -4, -4)

local current, loading = 0, false
local state = {}       -- what ZepFogTuneArea returned last
local blocks = {}      -- per layer: head, info, swatches, sliders

local function Base(layer, i)   -- the data's value behind slider i of this layer
    local o = 2 + (layer - 1) * PER
    if i == 1 then return state[o + 3] or 0 end
    if i == 2 then return state[o + 4] or 0 end
end
local function Label(layer, i)
    local s = blocks[layer].sliders[i]
    local m = math.floor(s:GetValue() * 20 + 0.5) / 20
    local base = Base(layer, i)
    if base then
        s.label:SetText(string.format("%s  %.3g |cff909090in data|r  ->  |cffffffff%.3g|r  (x%.2f)", PARAMS[i][1], base, base * m, m))
    else
        s.label:SetText(string.format("%s  x%.2f", PARAMS[i][1], m))
    end
end
local function Push(layer)
    if loading or current == 0 or not ZepFogTune then return end
    local s = blocks[layer].sliders
    ZepFogTune(current, layer - 1, s[1]:GetValue(), s[2]:GetValue(), s[3]:GetValue())
end
local function Load()
    loading = true
    for layer = 1, LAYERS do
        local v = { 1, 1, 1 }
        if current ~= 0 and ZepFogTune then v = { ZepFogTune(current, layer - 1) } end
        for i = 1, 3 do blocks[layer].sliders[i]:SetValue(v[i] or 1); Label(layer, i) end
    end
    loading = false
end

local y = -74
for layer = 1, LAYERS do
    local b = { sliders = {} }
    b.head = f:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    b.head:SetPoint("TOPLEFT", 18, y); b.head:SetText("Layer " .. layer)
    b.glow = f:CreateTexture(nil, "ARTWORK"); b.glow:SetWidth(28); b.glow:SetHeight(12); b.glow:SetPoint("TOPRIGHT", -52, y - 1)
    b.sun = f:CreateTexture(nil, "ARTWORK"); b.sun:SetWidth(28); b.sun:SetHeight(12); b.sun:SetPoint("TOPRIGHT", -18, y - 1)
    b.info = f:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    b.info:SetPoint("TOPLEFT", 18, y - 16); b.info:SetWidth(294); b.info:SetJustifyH("LEFT")
    for i, p in ipairs(PARAMS) do
        local s = CreateFrame("Slider", "ZepFogTunerSlider" .. layer .. i, f, "OptionsSliderTemplate")
        s:SetWidth(270); s:SetHeight(14); s:SetPoint("TOP", 0, y - 40 - i * 34)
        s:SetMinMaxValues(0, MAXV); s:SetValueStep(0.05); s:SetValue(1)
        _G[s:GetName() .. "Low"]:SetText(""); _G[s:GetName() .. "High"]:SetText("")
        s.label = _G[s:GetName() .. "Text"]
        s.label:SetFontObject(GameFontHighlightSmall)
        s.tooltipText = p[2]
        s:SetScript("OnValueChanged", function() Label(layer, i); Push(layer) end)
        b.sliders[i] = s
    end
    blocks[layer] = b
    y = y - 176
end

local function Button(text, x, w, fn)
    local b = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    b:SetWidth(w); b:SetHeight(22); b:SetPoint("BOTTOMLEFT", x, 38); b:SetText(text); b:SetScript("OnClick", fn)
    return b
end
Button("Reset this area", 18, 140, function()
    if current ~= 0 and ZepFogTuneReset then ZepFogTuneReset(current) end
    Load()
end)
Button("Reset every area", 172, 140, function()
    if ZepFogTuneReset then ZepFogTuneReset() end
    Load()
end)
local note = f:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
note:SetPoint("BOTTOM", 0, 14); note:SetWidth(300)
note:SetText("Saved on every change to ZepFogTune.txt in the game folder.")

local function Hex(r, g, b) return string.format("%02X%02X%02X", r * 255 + 0.5, g * 255 + 0.5, b * 255 + 0.5) end
local function Refresh()
    if not ZepFogTuneArea then area:SetText("|cffff4040This client has no fog tuning.|r") source:SetText("") return end
    state = { ZepFogTuneArea() }
    local id = state[1] or 0
    if id ~= current then current = id; Load() end
    if id == 0 or not state[2] then
        area:SetText("No HD fog here (or Volumetric Fog is off)"); source:SetText("")
        for layer = 1, LAYERS do blocks[layer].info:SetText(""); blocks[layer].glow:Hide(); blocks[layer].sun:Hide() end
        return
    end
    local zone, sub = GetRealZoneText() or "", GetSubZoneText() or ""
    area:SetText(zone .. (sub ~= "" and sub ~= zone and (", " .. sub) or ""))
    local mine = select(4, ZepFogTune(id, 0)) and "  |cff40ff40tuned by you|r" or ""
    source:SetText(string.format("Light.dbc %d  -  fog setting %d%s", id, state[2], mine))
    for layer = 1, LAYERS do
        local b, o = blocks[layer], 2 + (layer - 1) * PER
        local flags = state[o + 1] or 0
        local on = flags ~= 0
        for i = 1, 3 do
            local s = b.sliders[i]
            if on then s:Enable(); s:SetAlpha(1) else s:Disable(); s:SetAlpha(0.35) end
            Label(layer, i)
        end
        if on then
            local kind = {}
            if bit.band(flags, 1) ~= 0 then kind[#kind + 1] = "cut by shade (light shafts)" end
            if bit.band(flags, 2) ~= 0 then kind[#kind + 1] = "height follows you" end
            b.info:SetText(string.format("starts %d yd, top %d yd, sun focus %.2f%s\nglow %s   sun %s",
                state[o + 2], state[o + 6], state[o + 5], #kind > 0 and (", " .. table.concat(kind, ", ")) or "",
                Hex(state[o + 7], state[o + 8], state[o + 9]), Hex(state[o + 10], state[o + 11], state[o + 12])))
            b.glow:SetTexture(state[o + 7], state[o + 8], state[o + 9]); b.glow:Show()
            b.sun:SetTexture(state[o + 10], state[o + 11], state[o + 12]); b.sun:Show()
        else
            b.info:SetText("|cff909090not used by this area|r"); b.glow:Hide(); b.sun:Hide()
        end
    end
end

f:SetScript("OnShow", function() current = -1; Refresh() end)
local elapsed = 0
f:SetScript("OnUpdate", function(self, dt)
    elapsed = elapsed + dt
    if elapsed < 0.3 then return end
    elapsed = 0
    Refresh()
end)

SLASH_ZEPFOGTUNER1 = "/fogtune"
SLASH_ZEPFOGTUNER2 = "/fogtuner"
SlashCmdList["ZEPFOGTUNER"] = function() if f:IsShown() then f:Hide() else f:Show() end end
