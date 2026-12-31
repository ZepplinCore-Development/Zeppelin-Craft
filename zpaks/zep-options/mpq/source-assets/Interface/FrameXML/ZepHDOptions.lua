-- F-234: Video Options as themed pages. Built-in UI loaded from ZepFrameXML.toc (F-232), not an addon.
--   Display             the stock Resolution page, renamed, plus the Renderer (Vulkan) check box
--   View Distance       Lighting   Shadows   Atmosphere   Terrain & Grass   Water   Textures & Effects   Performance
-- The stock Effects page and the F-232 Advanced page are absorbed: their controls are rebuilt here on the same CVars
-- (with the stock special cases: inverted texture resolution, terrain detail via Get/SetTerrainMip, restart and logout
-- prompts, player texture availability, the x64 far clip range and step) and their entries leave the category list.
-- farclip keeps F-232's step of 50 yd over the x64 range (177 to 10000 from GetCVarMin/Max): the stock tenth of the
-- range would leave 11 stops. The stock graphics quality preset slider is not carried over: its presets span several pages now.
-- Each themed page has a box at the bottom: the live hd*Info status lines, or, while the mouse is over a control, what
-- it does and its measured cost.
-- Many HD CVars register on the first world frame, after this file loads, so a page builds its controls the first time
-- it is shown; a control whose CVar the running renderer never registered is left out. A control marked d3d9 / vulkan
-- is shown greyed out under the other renderer (user, 2026-11-03), and only then does the box name the renderer it needs
-- (plus entry.other, the running renderer's counterpart).

-- The login screen loads this very file too: ZepOptionsCompat.lua (loaded first) says what differs there.
-- Measure Costs and the CPU profiler need the world and stop loading at the login screen.
local Z = ZepOptionsCompat;
local IN_GLUE, SETUP_EVENT, FONT, TOOLTIP, LOGOUT_REQUIREMENT = Z.IN_GLUE, Z.SETUP_EVENT, Z.FONT, Z.TOOLTIP, Z.LOGOUT_REQUIREMENT;
local GetCVar, GetCVarDefault, SetSelectedID = Z.GetCVar, Z.GetCVarDefault, Z.SetSelectedID;
local CheckButton_Enable, CheckButton_Disable = Z.CheckButton_Enable, Z.CheckButton_Disable;

local VULKAN_KEY = "zepVulkanRenderer";
local STATUS_INTERVAL = 0.5;

local COLUMN_X = { 0, 200 };
local SLIDER_WIDTH = 170;
local CHECK_HEIGHT = 26;
local SLIDER_HEIGHT = 40;
local SLIDER_LABEL = 14;
local INFO_HEIGHT = 106;
local STATUS_LINES = 5;

-- Measured costs come from the user's own performance logs on one machine.
local RIG = "RTX 3080 Ti, 3840x2160, Vulkan";
local NO_COST = "no measurable cost.";
-- Zeppelin F-223A: this session's measured costs (Performance page, Measure Costs), by CVar or key: { text = "..." }.
local benchResults = {};
local benchMsaa; -- Multisampling for Measure Costs: () -> { entry, own, ownText, off } (format numbers), set by its slider

-- Zeppelin F-223A: Cataclysm's own presets (HdCataViewDistance.h Profiles): view distance in yards; object detail
-- distance x0.5 / 0.75 / 1 / 1.25 / 1.5.
local CATA_VIEW = { [0] = "Off", "Low (185 yd)", "Fair (507 yd)", "Good (727 yd)", "High (1057 yd)", "Ultra (1250 yd)" };
-- Zeppelin I-471 (user, 2026-12-14): the M2 alpha-key threshold is always per model (m2AlphaKey 1); Stock and Retail
-- everywhere only ever lost leaves or outlined old effects, so the menu has no control for it. A value saved from the
-- old Leaf Cut-Out slider is put back to 1 here; the CVar stays for console A/B.
if ( GetCVar("m2AlphaKey") ~= nil and GetCVar("m2AlphaKey") ~= "1" ) then SetCVar("m2AlphaKey", 1); end
-- Zeppelin ACI-475: the preset sliders' steps (user, 2026-12-13). The stock Shadow Quality preset (extShadowQuality) has
-- no control (user, 2026-11-03): the client derives its shadow mode from the hdShadow* settings.
local QUALITY_OFF_HIGH = { [0] = "Off", "Low", "Medium", "High" };
local QUALITY_OFF_ULTRA = { [0] = "Off", "Low", "Medium", "High", "Ultra" };
local WEATHER = { [-1] = "Server", [0] = "Clear", "Rain", "Snow", "Sandstorm" };
local TEXTURE_FILTER = { [0] = "Bilinear", "Trilinear", "2x", "4x", "8x", "16x" };
local LOW_HIGH = { [0] = LOW or "Low", HIGH or "High" };
local PLAYER_TEXTURE = { [8] = LOW or "Low", [9] = HIGH or "High" };

local function C (entry) entry.kind = CONTROLTYPE_CHECKBOX; return entry; end
local function S (entry) entry.kind = CONTROLTYPE_SLIDER; return entry; end

-- Defined further down (they read the running renderer); the preset sliders below call them.
local VulkanRunning, MsaaRunning;

-- [[ Zeppelin ACI-475: preset sliders (user, 2026-12-13) ]] --
-- Only what the player sees gets a control. P{} is one slider whose steps each set several CVars:
--   key    the control's id (no CVar of its own); needs = a CVar that must exist for it to be shown
--   steps  [position] = { cvar = value, ... }: written when the slider moves; toggle = the on/off CVar of step 0
--   read   (get) -> position, or derived from steps: the step nearest to the CVars as they are (weights per CVar)
--   write  (position, panel), or the step's values
-- The position is derived from the CVars each time the page opens, and nothing is written unless the player moves the
-- slider, so an old config keeps its picture until then. Children (parent = key) are greyed below parentMin (1).
local putSaved; -- Measure Costs: the value each CVar had before the test in progress wrote it
local function Put (cvar, value)
	if ( GetCVar(cvar) ~= nil ) then
		if ( putSaved and putSaved[cvar] == nil ) then putSaved[cvar] = GetCVar(cvar); end
		SetCVar(cvar, value);
	end
end

local function StepRead (entry, get)
	if ( entry.toggle and get(entry.toggle) == "0" ) then
		return 0;
	end
	local best, bestScore = entry.minValue, nil;
	for position = entry.minValue, entry.maxValue do
		local step = entry.steps[position];
		if ( step and not (entry.toggle and position == 0) ) then
			local score = 0;
			for cvar, value in pairs(step) do
				local now = tonumber(get(cvar) or "");
				if ( now ) then
					score = score + abs(now - value) * (entry.weights and entry.weights[cvar] or 1);
				end
			end
			-- ties go to the higher step: it keeps or improves the picture
			if ( not bestScore or score <= bestScore ) then
				best, bestScore = position, score;
			end
		end
	end
	return best;
end

local function P (entry)
	entry.kind = CONTROLTYPE_SLIDER;
	entry.label = entry.key;
	entry.read = entry.read or function (get) return StepRead(entry, get); end
	entry.write = entry.write or function (position)
		for cvar, value in pairs(entry.steps[floor(position + 0.5)] or {}) do Put(cvar, value); end
	end
	return entry;
end

-- A strength slider whose 0 is Off: 0 writes the on/off CVar (toggle) 0, anything else 1 plus the strength.
local function OffSlider (entry)
	entry.needs = entry.needs or entry.toggle;
	entry.zeroText = entry.zeroText or "Off";
	entry.zeroBelow = entry.zeroBelow or entry.valueStep / 2;
	entry.read = function (get)
		if ( get(entry.toggle) == "0" ) then return entry.minValue; end
		return tonumber(get(entry.strength) or "") or 1;
	end
	entry.write = function (value)
		if ( value < entry.zeroBelow ) then
			Put(entry.toggle, 0);
		else
			Put(entry.strength, value);
			Put(entry.toggle, 1);
		end
	end
	return P(entry);
end

-- Character shadows: one map covers the whole range, so the client sizes it from hdShadowCharQuality and the range to
-- keep each step's sharpness (texels per yard; Medium = 2048 over 20 yd, the old default). A config from before it
-- (hdShadowCharQuality -1: hdShadowChar 0..2 = off / 1024 / 2048) shows the quality whose density is nearest.
local CHAR_DENSITY = { 25.6, 51.2, 102.4 };
local function Log2 (x) return math.log(x) / math.log(2); end
local function CharShadowsRead (get)
	local quality = tonumber(get("hdShadowCharQuality") or "");
	if ( quality and quality >= 0 ) then return quality; end
	local size = tonumber(get("hdShadowChar") or "") or 0;
	if ( size <= 0 ) then return 0; end
	local density = 512 * 2 ^ size / (2 * (tonumber(get("hdShadowCharRadius") or "") or 20));
	local best, bestScore = 1, nil;
	for q, want in ipairs(CHAR_DENSITY) do
		local score = abs(Log2(density / want));
		if ( not bestScore or score <= bestScore + 1e-3 ) then best, bestScore = q, score; end
	end
	return best;
end
local function CharShadowsWrite (quality)
	quality = floor(quality + 0.5);
	-- Darken Characters in Shade is automatic: only while characters cast no live shadow (the original Lowest and Low)
	Put("hdShadowUnitDim", quality == 0 and 1 or 0);
	if ( GetCVar("hdShadowCharQuality") ~= nil ) then
		Put("hdShadowCharQuality", quality);
	else
		Put("hdShadowChar", min(quality, 2)); -- a client without it: Low 1024, Medium and High 2048
	end
end

-- One darkness for the soft sun shadows and the contact shadows of both renderers.
local function DarknessRead (get)
	return tonumber(get("hdSunStrength") or get("hdContactShadowStrength") or "") or 1;
end
local function DarknessWrite (value)
	Put("hdSunStrength", value);
	Put("hdSunContactStrength", value);
	Put("hdContactShadowStrength", value);
end

-- World shadows: Off, then Low / Medium / High as hard + buildings + tiles, soft + standard + tiles, soft + everything
-- + every frame. hdShadowWorld (the cascades' size) is 2048 at every step; the soft shadows weigh most in the match.
local WORLD_STEPS = {
	[1] = { hdShadowWorld = 2, hdShadowWorldCasters = 0, hdShadowWorldUpdate = 0, hdSunShadows = 0 },
	[2] = { hdShadowWorld = 2, hdShadowWorldCasters = 1, hdShadowWorldUpdate = 0, hdSunShadows = 1 },
	[3] = { hdShadowWorld = 2, hdShadowWorldCasters = 2, hdShadowWorldUpdate = 1, hdSunShadows = 1 },
};
local WORLD_WEIGHTS = { hdShadowWorld = 0, hdShadowWorldCasters = 1, hdShadowWorldUpdate = 2, hdSunShadows = 4 };
local function WorldShadowsRead (get)
	if ( get("hdShadowWorld") == "0" and get("hdSunShadows") ~= "1" ) then return 0; end
	return StepRead({ minValue = 1, maxValue = 3, steps = WORLD_STEPS, weights = WORLD_WEIGHTS }, get);
end
local function WorldShadowsWrite (quality)
	quality = floor(quality + 0.5);
	if ( quality <= 0 ) then
		Put("hdShadowWorld", 0);
		Put("hdSunShadows", 0);
		return;
	end
	for cvar, value in pairs(WORLD_STEPS[quality]) do Put(cvar, value); end
end

-- Stock controls that need more than "slider on a CVar".
local function BaseMipSetup (slider)
	-- Lower BaseMip is better quality, so the slider shows it upside down (as the stock one does).
	slider.SetValue = function (self, value)
		self:SetDisplayValue(value);
		local minValue, maxValue = self:GetMinMaxValues();
		BlizzardOptionsPanel_SetCVarSafe(self.cvar, maxValue - value + minValue);
	end
	slider.GetCurrentValue = function (self)
		local minValue, maxValue = self:GetMinMaxValues();
		return minValue - BlizzardOptionsPanel_GetCVarSafe(self.cvar) + maxValue;
	end
end

local function BaseMipAfter (slider)
	local minValue, maxValue = slider:GetMinMaxValues();
	slider.defaultValue = maxValue - (tonumber(GetCVarDefault("BaseMip")) or maxValue) + minValue;
end

local function TerrainMipSetup (slider)
	-- No CVar of its own: GetTerrainMip / SetTerrainMip read and write shadowLevel the other way round.
	slider.SetValue = function (self, value)
		self:SetDisplayValue(value);
		SetTerrainMip(value);
	end
	slider.GetCurrentValue = function () return GetTerrainMip(); end
	slider.defaultValue = 1 - (tonumber(GetCVarDefault("shadowLevel")) or 0);
end

local function PlayerTextureAfter (slider)
	if ( not IsPlayerResolutionAvailable() ) then
		slider:Disable();
	end
end

local PAGES = {
	{
		name = "ZepVideoViewPanel", title = "View Distance",
		subText = "How far the world is drawn.",
		columns = {
			{
				S{ cvar = "farclip", text = "FARCLIP", minValue = 177, maxValue = 1277, valueStep = 50,
				   info = "How far away terrain and objects are drawn, in yards. Higher shows more of the world. Greyed out unless Cataclysm View Distance is Off." },
				S{ cvar = "horizonFarclipScale", text = "Horizon Distance", minValue = 3, maxValue = 12, valueStep = 0.5, bench = true,
				   tooltip = "How far past the view distance the low-detail horizon terrain is drawn, as a multiple of the view distance.",
				   info = "How far past the view distance the low-detail horizon is drawn, as a multiple of it. Greyed out unless Cataclysm View Distance is Off." },
				-- Zeppelin ACI-475 (user, 2026-12-14): a setting that can be switched off is one slider with Off at the left
				-- (was a Cataclysm View Distance check box + a View Quality slider).
				P{ key = "zepCataView", needs = "hdCataViewDistance", text = "Cataclysm View Distance", minValue = 0, maxValue = 5, valueStep = 1, names = CATA_VIEW, benchLow = 1, benchSettle = 1.5,
				   steps = { [0] = { hdCataViewDistance = 0 }, { hdCataViewDistance = 1, hdCataViewQuality = 0 }, { hdCataViewDistance = 1, hdCataViewQuality = 1 },
				             { hdCataViewDistance = 1, hdCataViewQuality = 2 }, { hdCataViewDistance = 1, hdCataViewQuality = 3 }, { hdCataViewDistance = 1, hdCataViewQuality = 4 } },
				   read = function (get)
					   if ( get("hdCataViewDistance") ~= "1" ) then return 0; end
					   return min(max(floor((tonumber(get("hdCataViewQuality") or "") or 4) + 0.5), 0), 4) + 1;
				   end,
				   info = "Off: the original distance rules (the sliders above), which grey out otherwise. Low to Ultra: Cataclysm's preset: how far the world is drawn (185, 507, 727, 1057 or 1250 yards) and how far small and medium objects stay visible (half, three quarters, normal, 1.25 or 1.5 times the normal distance). The low-detail horizon always reaches four times the view distance, large buildings 2050 yards." },
			},
			{
			},
		},
		status = {
			{ "View Distance", "hdCataViewInfo" },
			{ "Horizon Culling", "hdCataHorizonInfo" },
		},
	},
	{
		-- Zeppelin F-223E: the shadows moved to their own page (the split shadow controls did not fit here).
		name = "ZepVideoLightingPanel", title = "Lighting",
		subText = "Ambient occlusion, highlights, bloom and sun rays.",
		columns = {
			{
				-- Zeppelin ACI-475 (user, 2026-12-13): on/off, samples (hdAOQuality) and resolution (hdAOResolution) as one slider.
				P{ key = "zepAO", needs = "hdAOQuality", toggle = "hdAO", text = "Ambient Occlusion", minValue = 0, maxValue = 4, valueStep = 1, names = QUALITY_OFF_ULTRA, vulkan = true,
				   steps = { [0] = { hdAO = 0 }, { hdAO = 1, hdAOQuality = 1, hdAOResolution = 3 }, { hdAO = 1, hdAOQuality = 1, hdAOResolution = 2 },
				             { hdAO = 1, hdAOQuality = 2, hdAOResolution = 0 }, { hdAO = 1, hdAOQuality = 3, hdAOResolution = 0 } },
				   info = "Soft shading where objects meet the ground and each other, and in creases and corners. Higher steps keep the shading of thin crevices and small objects finer and less grainy.",
				   cost = "Low to Ultra about 4 ms GPU per frame at 4K with 4x MSAA; Medium (the default) about 1.5 ms." },
				S{ cvar = "hdAOStrength", parent = "zepAO", vulkan = true, text = "Occlusion Strength", minValue = 0, maxValue = 2, valueStep = 0.05,
				   tooltip = "How dark the ambient occlusion is." },
				-- Zeppelin ACI-475: on/off + strength as one slider; the threshold (hdBloomThreshold) has no control any more.
				OffSlider{ key = "zepBloom", toggle = "hdBloom", strength = "hdBloomStrength", text = "Bloom", minValue = 0, maxValue = 3, valueStep = 0.05,
				   info = "A soft glow around the brightest parts of the world: the sky, lamps, snow in sunlight. 1 is normal.", cost = NO_COST },
				OffSlider{ key = "zepRays", toggle = "hdRays", strength = "hdRaysStrength", scene = "sun", text = "Sun Rays", minValue = 0, maxValue = 3, valueStep = 0.05,
				   info = "Shafts of light streaming from the sun, drawn while the sun is on screen. 1 is normal." },
			},
			{
				-- Zeppelin ACI-475 (after Mado's MODELES1): WoW Forever's lighting of the models per pixel (HdVulkanModelLights).
				C{ cvar = "hdModelForever", text = "Forever Model Lighting", vulkan = true,
				   info = "Lights characters, creatures and objects per pixel as WoW Forever does: light from the sky, horizon and ground, and the sun wrapping round their shape. Off is the original per-vertex light. Works with Multisampling.",
				   cost = "under 1% of the frame (F-219 iGPU, 1080p, 4x MSAA)." },
				C{ cvar = "specular", text = "TERRAIN_HIGHLIGHTS", logout = 1, tooltipRequirement = LOGOUT_REQUIREMENT,
				   info = "Shiny highlights on terrain and objects where the light catches them. Takes effect after you log out." },
				-- Zeppelin ACI-475 (after Mado's TRAME1): dither before the 8-bit stores of the fog and the bloom.
				C{ cvar = "hdDither", text = "Smooth Gradients", vulkan = true,
				   info = "Adds an invisible grain of one colour step to the fog and the bloom, so soft gradients such as the glow round the sun in fog, or a dusk sky, do not show bands or rings.",
				   cost = NO_COST },
				OffSlider{ key = "zepGI", toggle = "hdGI", strength = "hdGIStrength", d3d9 = true, text = "Bounce Light", minValue = 0, maxValue = 2, valueStep = 0.05,
				   info = "Light bounces once off nearby surfaces and picks up their colour: a red wall tints the ground in front of it. 1 is normal." },
			},
		},
		status = {
			{ "Occlusion", "hdAOInfo", vulkan = true },
			{ "Model Lighting", "hdModelForeverInfo", vulkan = true },
			{ "Global Illumination", "hdGIInfo", d3d9 = true },
		},
	},
	{
		-- Zeppelin F-223A: everything about lamps on its own page (user, 2026-11-04).
		name = "ZepVideoLampsPanel", title = "Lamps",
		subText = "Lamps, torches and fires lighting the world; time of day and weather.",
		columns = {
			{
				-- Zeppelin ACI-475 (user, 2026-12-13): on/off + resolution (hdLightPassResolution) as one slider; the shape
				-- (hdLightPassShape 0.25) has no control any more.
				P{ key = "zepLamps", needs = "hdLightPass", toggle = "hdLightPass", text = "Lamp Lighting", minValue = 0, maxValue = 3, valueStep = 1, names = QUALITY_OFF_HIGH, vulkan = true,
				   other = "On Direct3D 9 use Per-Pixel Lamps.",
				   steps = { [0] = { hdLightPass = 0 }, { hdLightPass = 1, hdLightPassResolution = 3 }, { hdLightPass = 1, hdLightPassResolution = 2 }, { hdLightPass = 1, hdLightPassResolution = 0 } },
				   info = "Every lamp, fire and glowing object lights the world around it, with no limit per object. Low and Medium draw the light softer; High gives the crispest pools of light.",
				   cost = "High about 2.6 ms GPU per frame at 4K with many lamps; Low about a sixth of that." },
				S{ cvar = "hdLightPassStrength", parent = "zepLamps", text = "Lamp Brightness", minValue = 0, maxValue = 4, valueStep = 0.25, decimals = 2, vulkan = true,
				   info = "How bright the lamp light is. 1 is normal.", cost = NO_COST },
				-- Zeppelin F-223A: Zeppelin\LampCatalog.txt (PATCH-V); feeds both renderers' lamp lights.
				C{ cvar = "hdLampCatalog", text = "Light Classic Lamps",
				   info = "Lamps, lanterns, torches, braziers, candles and fires that have no light of their own light the world around them, as the game's few lit lamps do. About 400 classic models. Used by Lamp Lighting (Vulkan) and Per-Pixel Lamps (Direct3D 9)." },
				C{ cvar = "hdLights", text = "Per-Pixel Lamps", d3d9 = true,
				   other = "On Vulkan use Lamp Lighting.",
				   tooltip = "Lamps and fires light the ground per pixel, as in WoW Forever, instead of per vertex. Needs Forever Lighting." },
			},
			{
				-- Zeppelin F-223E: the Time & Weather page folded into Atmosphere (user, 2026-11-04); ACI-475: moved on here when the
				-- fog's own settings filled Atmosphere (lamps are seen at night). Client-side only (hdTime, hdWeather).
				S{ cvar = "hdTime", text = "Time of Day", minValue = -1, maxValue = 23.5, valueStep = 0.5, clock = true, live = true,
				   info = "Forces the hour on your screen, so you can see an area by day, at dusk or at night. Real Time follows the server's clock. The server and other players do not change.",
				   cost = NO_COST },
				S{ cvar = "hdWeather", text = "Weather", minValue = -1, maxValue = 3, valueStep = 1, names = WEATHER, live = true,
				   info = "Forces rain, snow, a sandstorm or a clear sky on your screen. Server follows the zone's own weather. Stays through zone changes until set back to Server." },
				S{ cvar = "hdWeatherIntensity", text = "Weather Strength", minValue = 0, maxValue = 1, valueStep = 0.05, live = true,
				   info = "How heavy the forced rain, snow or sand is, and how thick its fog." },
			},
		},
		status = {
			{ "Lamp Lighting", "hdLightPassInfo", vulkan = true },
			{ "Lamps", "hdLightsInfo", d3d9 = true },
		},
	},
	{
		-- Zeppelin ACI-475 (user, 2026-12-13): one Quality slider per kind of shadow plus its range; the CVars behind
		-- each step are in the preset helpers above (CharShadows*, WorldShadows*, Contact*, Darkness*).
		name = "ZepVideoShadowPanel", title = "Shadows",
		subText = "Shadows of characters, of the world, and where things touch the ground.",
		columns = {
			{
				P{ key = "zepCharShadows", needs = "hdShadowChar", text = "Character Shadows", minValue = 0, maxValue = 3, valueStep = 1, names = QUALITY_OFF_HIGH,
				   read = CharShadowsRead, write = CharShadowsWrite,
				   info = "Live shadows of characters and creatures around you. Higher is sharper, and keeps the same sharpness whatever the range below. Off: a round blob under each one, and characters standing in shade are drawn darker instead.",
				   cost = "on the F-219 iGPU at 1080p 4x: Off to High within 4 ms GPU per frame." },
				S{ cvar = "hdShadowCharRadius", parent = "zepCharShadows", text = "Character Shadow Range", minValue = 10, maxValue = 40, valueStep = 5,
				   -- an old config (hdShadowCharQuality -1) takes its shown quality, so the sharpness holds over the new range
				   onSet = function (panel)
					   if ( GetCVar("hdShadowCharQuality") == "-1" ) then CharShadowsWrite(panel.zepByKey.zepCharShadows:GetValue()); end
				   end,
				   info = "How many yards around you characters and creatures cast live shadows. The original is 20.",
				   cost = "on the F-219 iGPU at 1080p 4x: 40 yards about +4 ms GPU per frame over 20." },
				P{ key = "zepShadowDarkness", text = "Shadow Darkness", minValue = 0, maxValue = 1, valueStep = 0.05, decimals = 2,
				   read = DarknessRead, write = DarknessWrite,
				   info = "How dark the soft sun shadows and the contact shadows are. 1 is full; lower lets more light into the shade.",
				   cost = NO_COST },
			},
			{
				P{ key = "zepWorldShadows", needs = "hdShadowWorld", text = "World Shadows", minValue = 0, maxValue = 3, valueStep = 1, names = QUALITY_OFF_HIGH,
				   read = WorldShadowsRead, write = WorldShadowsWrite,
				   msaaNote = "Soft edges need Effects With Multisampling (Anti-Aliasing page).",
				   info = "Sun shadows of buildings, trees and objects. Low: hard edges, buildings only. Medium: soft edges, trees too. High: everything, and moving things far away (windmill blades, birds) cast shadows that keep up with them.",
				   cost = "F-219 iGPU 1080p 4x, against Off: Low +7, Medium +52, High +66 ms GPU." },
				S{ cvar = "hdShadowWorldDistance", parent = "zepWorldShadows", text = "World Shadow Range", minValue = 0.5, maxValue = 2, valueStep = 0.25, decimals = 2, bench = true,
				   info = "How far the world's shadows reach: 1 is the original, about 640 yards. Further is softer and blurrier, as the same detail is spread wider.",
				   cost = "on the F-219 iGPU at 1080p 4x: 2 cost no more than 1 (within 4 ms)." },
				-- Zeppelin ACI-475 (user, 2026-12-14): on/off settings are check boxes. Vulkan: part of the soft sun shadows
				-- (World Shadows Medium and up), on their own under Multisampling alone; Direct3D 9: hdContactShadow.
				C{ cvar = "hdSunContact", text = "Contact Shadows", vulkan = true, parent = "zepWorldShadows", parentMin = 2, msaaAlone = true,
				   info = "Small, sharp shadows where things touch the ground and each other: feet, stones, grass, the foot of a wall.",
				   cost = "on the F-219 iGPU at 1080p 4x: about +12 ms GPU per frame." },
				C{ cvar = "hdContactShadow", text = "Contact Shadows", d3d9 = true,
				   info = "Small, sharp shadows where things touch the ground and each other: feet, stones, grass, the foot of a wall.",
				   cost = "not measured on Direct3D 9." },
			},
		},
		status = {
			{ "Sun Shadows", "hdSunInfo", vulkan = true },
			{ "Contact Shadows", "hdContactShadowInfo", d3d9 = true },
		},
	},
	{
		name = "ZepVideoAtmospherePanel", title = "Atmosphere",
		subText = "Volumetric fog, and how it meets the sun, the hills and the lamps.",
		columns = {
			{
				-- Zeppelin ACI-475 (user, 2026-12-13): fog on/off, light shafts and their samples as one slider; the fog grid
				-- (hdFogGrid 1), its resolution and Shade Softness have no control any more.
				P{ key = "zepFog", needs = "hdFog", toggle = "hdFog", text = "Volumetric Fog", minValue = 0, maxValue = 3, valueStep = 1, names = QUALITY_OFF_HIGH,
				   steps = { [0] = { hdFog = 0 }, { hdFog = 1, hdFogShadow = 0 }, { hdFog = 1, hdFogShadow = 1, hdFogShaftSamples = 2 }, { hdFog = 1, hdFogShadow = 1, hdFogShaftSamples = 4 } },
				   weights = { hdFogShadow = 4 },
				   info = "Fog that fills the air in layers, lit by the sun. Low: the fog darkens under trees and roofs but draws no beams. Medium: beams of light through trees and windows. High: finer, less grainy beams.",
				   -- ACI-480: 77 readings of the Fog stage, median 0.86 ms (user's log, Gilneas City, 2026-12-30, on the fog grid).
				   -- The old ratios (Medium 1.2x, High 1.7x) were the per-pixel march's; on the grid the steps are not measured apart.
				   cost = "High about 0.9 ms GPU per frame (Gilneas City); Low and Medium not measured." },
				S{ cvar = "hdFogDensity", parent = "zepFog", text = "Fog Density", minValue = 0, maxValue = 3, valueStep = 0.05,
				   tooltip = "How thick the fog is. 1 is Forever's.", cost = NO_COST },
				S{ cvar = "hdFogSun", parent = "zepFog", text = "Fog Sunlight", minValue = 0, maxValue = 3, valueStep = 0.05,
				   tooltip = "How much the sun lights the fog, and so how bright the light shafts are against the shade. 1 is Forever's.", cost = NO_COST },
			},
			{
				-- Zeppelin I-475 (after Mado's PAGES1): hills and mountains shade the grid fog's sunlight
				C{ cvar = "hdFogTerrainShadow", parent = "zepFog", text = "Hills Shade the Fog", vulkan = true, live = true, bench = true,
				   tooltip = "Hills and mountains cast their shadow into the fog, so the fog behind a hill stays dark when the sun is low behind it. Without it the sun lights the fog straight through the terrain (the sun's shadow maps hold models and buildings only). Needs Volumetric Fog.",
				   cost = "about 1 ms on an integrated GPU at 1080p (Rocktusk Farm, Durotar, at sunset), against 28 ms for the fog without it." },
				-- Zeppelin I-475 (after Mado's LAMPES1): lamps light the grid's fog; Death Effect moved to Textures & Effects for room
				S{ cvar = "hdFogLamps", parent = "zepFog", text = "Lamp Glow in Fog", minValue = 0, maxValue = 4, valueStep = 0.25, vulkan = true, live = true, bench = true,
				   tooltip = "How brightly lamps, torches, fires and braziers light the fog around them, as a glow that fades with distance. There is no glow where there is no fog. 0 is off.",
				   cost = "about 3 ms on an integrated GPU at 1080p in a lamp-lit town at night (Darkshire, 49 lamps), against 28 ms for the fog without it." },
				-- Zeppelin I-475 (after Mado's BANC3): Lumenveil's fog banks in the grid; Full-Screen Glow moved to Textures & Effects for room
				S{ cvar = "hdFogBanks", parent = "zepFog", text = "Fog Banks", minValue = 0, maxValue = 4, valueStep = 0.25, vulkan = true, live = true, bench = true,
				   tooltip = "Low banks of mist that gather over lakes, the sea and damp ground at dawn, dusk and night, drifting with the wind (Lumenveil's fog banks). Higher is thicker. 0 is off.",
				   cost = "about 3 ms on an integrated GPU at 1080p (Menethil Harbor at dawn), against 29 ms for the fog without them, and 0.3 ms of CPU." },
				-- Zeppelin ACI-475 (after Mado's SOLEIL1): the sun and moon glares fade behind thick fog (HdFog.cpp).
				C{ cvar = "hdFogGlare", parent = "zepFog", scene = "sun", text = "Fog Dims the Sun Glare",
				   info = "The glare round the sun and moon fades when thick fog lies between you and them, so a foggy dawn has no full-strength sun disc. Clear air leaves it unchanged. Needs Volumetric Fog.",
				   cost = NO_COST },
				-- Zeppelin ACI-475 (after Mado's BRUIT1): For Ever's drifting fog noise (forever_data\\hd_forever_fognoise.txt).
				S{ cvar = "hdFogNoise", parent = "zepFog", text = "Drifting Fog", minValue = 0, maxValue = 1, valueStep = 0.25, decimals = 2, zeroText = "Off", zeroBelow = 0.05, vulkan = true, bench = true,
				   info = "Breaks the fog layers WoW Forever marks as patchy into thicker and thinner wisps drifting with the wind. Off is even fog; 1 (default) is Forever's full strength.",
				   cost = "no measurable cost (F-219 iGPU, 1080p)." },
			},
		},
		status = {
			{ "Fog", "hdFogInfo" },
			{ "Bloom and Rays", "hdBloomInfo" },
		},
	},
	{
		name = "ZepVideoTerrainPanel", title = "Terrain & Grass",
		subText = "Ground detail, ground clutter and the grass.",
		columns = {
			{
				S{ cvar = "environmentDetail", text = "ENVIRONMENT_DETAIL", minValue = 0.5, maxValue = 1.5, valueStep = 0.25, bench = true,
				   info = "How far trees, rocks and other objects in the world are drawn, as a share of the view distance." },
				S{ label = "TerrainMip", text = "TERRAIN_MIP", minValue = 0, maxValue = 1, valueStep = 1, names = LOW_HIGH,
				   logout = 1, tooltip = OPTION_TOOLTIP_TERRAIN_TEXTURE, tooltipRequirement = LOGOUT_REQUIREMENT, setup = TerrainMipSetup,
				   info = "How detailed the blending of the ground textures is. Takes effect after you log out." },
				S{ cvar = "groundEffectDensity", scene = "grass", text = "GROUND_DENSITY", minValue = 16, maxValue = 64, valueStep = 8,
				   info = "How much grass and small ground clutter grows." },
				S{ cvar = "groundEffectDist", scene = "grass", text = "GROUND_RADIUS", minValue = 70, maxValue = 510, valueStep = 20,
				   info = "How far away grass and ground clutter are drawn, in yards." },
			},
			{
				-- Zeppelin F-223E: a tick box, HD or Blizzard (user, 2026-11-13); HD Classic (2) is console only now.
				C{ cvar = "hdGrassLight", scene = "grass", text = "HD Grass Shader",
				   tooltip = "Grass lit like the HD terrain, with wind and parting. Off is Blizzard's original grass." },
				-- Zeppelin F-223E: no Grass Wind / Grass Parting check boxes: 0 is off (the client: HdGrassWind.cpp).
				S{ cvar = "hdGrassWindStrength", scene = "grass", text = "Grass Wind", minValue = 0, maxValue = 3, valueStep = 0.1, zeroText = "Off", zeroBelow = 0.05, bench = true,
				   tooltip = "Grass sways with the zone's wind, gusts and weather, and lies still under roofs and behind walls. 1 is the zone's wind as authored; Off is no wind. Needs the HD grass shader." },
				S{ cvar = "hdGrassReactRadius", scene = "grass", text = "Grass Parting", minValue = 0, maxValue = 4, valueStep = 0.25, decimals = 2, zeroText = "Off", zeroBelow = 0.1, bench = true,
				   tooltip = "Grass bends away from players, creatures and mounts moving through it; how wide, as a multiple of the unit's size (doubled while mounted). Off is no parting. Needs the HD grass shader." },
			},
		},
		status = {
			{ "Grass Shaders", "hdGrassInfo" },
			{ "Wind", "hdGrassWindInfo" },
		},
	},
	{
		-- Zeppelin F-223A: all the anti-aliasing on its own page, Multisampling included (the stock drop-down, moved
		-- here from the Display page below; user, 2026-11-05). topSpace leaves room for it above the columns.
		name = "ZepVideoAAPanel", title = "Anti-Aliasing", topSpace = 56,
		subText = "Multisampling, edge smoothing and temporal anti-aliasing.",
		columns = {
			{
				-- Zeppelin ACI-475 (I-442): the G-buffer drawn multisampled with the world (HdVulkanAlphaAA.cpp UpdateMsaaGBuffer).
				C{ cvar = "hdMsaaGBuffer", text = "Effects With Multisampling", vulkan = true,
				   info = "Lets soft sun shadows, finer ambient occlusion and Temporal AA Medium and High work with Multisampling. Off, they are greyed out or simpler while Multisampling is on.",
				   cost = "about 230 MB GPU memory at 1080p 4x; 2.1x the frame time on the F-219 iGPU." },
				-- Zeppelin ACI-442: no Foliage Smoothing control: Multisampling always smooths cut-out edges (HdVulkanAlphaAA.cpp).
				-- Zeppelin F-223A: CMAA2 (Intel, Apache-2.0) on the finished world, after MSAA (hd/HdVulkanCMAA2.cpp).
				C{ cvar = "hdCMAA", text = "Edge Smoothing (CMAA2)", vulkan = true,
				   info = "Smooths the jagged edges Multisampling leaves: the water's edge along the shore, leaves and fences against the sky. Works with or without Multisampling. Does not stop the shimmer of moving grass.",
				   cost = "about +0.2 to 0.6 ms GPU per frame at 4K." },
			},
			{
				-- Zeppelin ACI-475 (user, 2026-12-13): TAA + Object Motion folded into one quality slider; Frame Weight (0.1) and
				-- Texture Sharpness (hdTAAMipBias -1) have no control any more.
				P{ key = "zepTAA", needs = "hdTAA", toggle = "hdTAA", text = "Temporal AA", minValue = 0, maxValue = 3, valueStep = 1, names = QUALITY_OFF_HIGH, vulkan = true,
				   steps = { [0] = { hdTAA = 0 }, { hdTAA = 1, hdTAAMotion = 0 }, { hdTAA = 1, hdTAAMotion = 1 }, { hdTAA = 1, hdTAAMotion = 2 } },
				   msaaNote = "Medium and High need Effects With Multisampling, else look Low.",
				   info = "Stops edges, grass and lamp halos shimmering by blending frames. Low: moving characters may leave a faint ghost. Medium: no ghost behind characters. High: none behind moving objects either.",
				   cost = "Low about +0.5 to 1 ms GPU per frame at 4K; Medium and High about +1 ms GPU and +0.3 ms CPU more." },
				S{ cvar = "hdTAASharpen", parent = "zepTAA", text = "Temporal AA Sharpness", minValue = 0, maxValue = 1, valueStep = 0.05, vulkan = true,
				   info = "Sharpens the picture, which Temporal AA softens slightly, without adding halos.", cost = NO_COST },
			},
		},
		status = {
			{ "Foliage AA", "hdAlphaAAInfo", vulkan = true },
			{ "CMAA2", "hdCMAAInfo", vulkan = true },
			{ "TAA", "hdTAAInfo", vulkan = true },
		},
	},
	{
		-- Cataclysm water on Vulkan (its lava, hdCataMagma, registers only once the water runs and is on by default, so it has
		-- no control); WoW Forever's water on Direct3D 9.
		name = "ZepVideoWaterPanel", title = "Water",
		subText = "Water, lava and slime.",
		columns = {
			{
				C{ cvar = "hdCataWater", scene = "water", text = "Cataclysm Water", vulkan = true,
				   other = "On Direct3D 9 use HD Water.",
				   tooltip = "Cataclysm's water: reflections of the world and ripples.",
				   cost = "about +1 ms GPU per frame." },
				C{ cvar = "hdWater", scene = "water", text = "HD Water", d3d9 = true,
				   other = "On Vulkan use Cataclysm Water.",
				   tooltip = "WoW Forever's water: depth colour, reflections of the world and foam." },
				-- Zeppelin F-234: both renderers; on Vulkan they hang under Cataclysm Water (parentVulkan).
				OffSlider{ key = "zepRipples", toggle = "hdWaterRipples", strength = "hdWaterRippleStrength", scene = "water", text = "Ripples", minValue = 0, maxValue = 2, valueStep = 0.05,
				   parent = "hdWater", parentVulkan = "hdCataWater",
				   info = "Rings spread on the water around players and creatures in it. 1 is normal." },
				OffSlider{ key = "zepWaves", toggle = "hdWaterWaves", strength = "hdWaterWaveScale", scene = "water", text = "Waves", minValue = 0, maxValue = 4, valueStep = 0.05,
				   parent = "hdWater", parentVulkan = "hdCataWater",
				   info = "Moving waves on the water instead of flat ripples; how high they are (1 is the water's own). On Vulkan they reach about 250 yards around you." },
				-- Zeppelin I-475: the fog stops at the water surface (after Mado's EAUPROF1)
				C{ cvar = "hdFogWaterDepth", scene = "water", text = "Fog Stops at Water", sub = true, parent = "hdCataWater", vulkan = true,
				   tooltip = "The fog ends at the surface of lakes and the sea instead of running on to the bottom, so deep water is not fogged over. Needs Volumetric Fog.",
				   cost = "no measurable cost (three depth copies per frame while water is in view)." },
			},
			{
			},
		},
		status = {
			{ "Cataclysm Water", "hdCataWaterInfo", vulkan = true },
			{ "HD Water", "hdWaterInfo", d3d9 = true },
		},
	},
	{
		name = "ZepVideoTexturesPanel", title = "Textures & Effects",
		subText = "Texture detail and filtering, spell effects and particles.",
		columns = {
			{
				S{ cvar = "BaseMip", text = "TEXTURE_DETAIL", minValue = 0, maxValue = 1, valueStep = 1, names = LOW_HIGH,
				   setup = BaseMipSetup, after = BaseMipAfter,
				   info = "The resolution of world and model textures. Low halves it." },
				S{ cvar = "textureFilteringMode", text = "ANISOTROPIC", minValue = 0, maxValue = 5, valueStep = 1, names = TEXTURE_FILTER,
				   gameRestart = 1, tooltipRequirement = OPTION_RESTART_REQUIREMENT,
				   info = "How sharp textures stay when seen at an angle or far away: bilinear, trilinear, then 2x to 16x anisotropic. Takes effect after a restart." },
				S{ cvar = "texLodBias", text = "Texture Sharpness", minValue = -1, maxValue = 1, valueStep = 0.1,
				   tooltip = "Texture mipmap bias. Negative values are sharper at a distance, positive values are blurrier and faster." },
				S{ cvar = "componentTextureLevel", text = "PLAYER_DETAIL", minValue = 8, maxValue = 9, valueStep = 1, names = PLAYER_TEXTURE,
				   gameRestart = 1, tooltipRequirement = OPTION_RESTART_REQUIREMENT, after = PlayerTextureAfter,
				   info = "The resolution of character textures (skin, hair and armour). Takes effect after a restart." },
				S{ cvar = "SkyCloudLOD", text = "Cloud Detail", minValue = 0, maxValue = 3, valueStep = 1,
				   tooltip = "Resolution of the sky's cloud layer (128 to 1024 pixels)." },
				-- Zeppelin I-475: moved from Atmosphere (the fog grid's sliders filled its right column)
				S{ cvar = "weatherDensity", scene = "weather", text = "WEATHER_DETAIL", minValue = 0, maxValue = 3, valueStep = 1,
				   info = "How much rain, snow and dust is drawn when the zone has weather." },
			},
			{
				S{ cvar = "spellEffectLevel", text = "Spell Detail", minValue = 0, maxValue = 9, valueStep = 1,
				   tooltip = "How many particles spell effects emit. 9 is full detail." },
				S{ cvar = "particleDensity", text = "PARTICLE_DENSITY", minValue = 0.1, maxValue = 1, valueStep = 0.1, bench = true,
				   info = "How many particles fires, smoke, sparks and other effects in the world emit." },
				C{ cvar = "ffxNetherWorld", scene = "invisible", text = "Invisibility Effect",
				   tooltip = "Tints the screen while you are invisible or in the spirit world." },
				C{ cvar = "ffxGlow", text = "FULL_SCREEN_GLOW",
				   info = "The original full-screen glow: a soft bloom over the whole picture." },
				C{ cvar = "ffxDeath", scene = "dead", text = "DEATH_EFFECT",
				   info = "The grey, blurred screen while you are a ghost." },
				C{ cvar = "projectedTextures", text = "PROJECTED_TEXTURES",
				   info = "Spell circles and other effects painted onto the ground under them." },
				C{ cvar = "showfootprints", scene = "moving", text = "Footprints",
				   tooltip = "Characters and creatures leave footprints on the ground." },
				C{ cvar = "showfootprintparticles", scene = "moving", text = "Footstep Dust",
				   tooltip = "Footsteps kick up dust and splash particles." },
			},
		},
		status = {},
	},
	{
		name = "ZepVideoPerformancePanel", title = "Performance",
		subText = "Frame rate limits, the performance log and the CPU profile.",
		columns = {
			{
				C{ cvar = "hdCataRenderPerf", text = "Performance Log",
				   tooltip = "Every 2 seconds, write the frame rate, frame times, CPU and GPU time and the settings in use to Logs\\CataRenderPerf.log, with the time of day, to compare renderers and settings.",
				   info = "Every 2 seconds, writes frame rate, frame times, CPU and GPU time and the settings in use to Logs\\CataRenderPerf.log, to compare settings." },
				C{ cvar = "scriptProfile", text = "Addon CPU in Log", sub = true, parent = "hdCataRenderPerf",
				   tooltip = "Also write each addon's CPU time to the performance log. Takes effect after a /reload or relog. Costs a little CPU while on, so turn it off when you are done.",
				   info = "Also writes each addon's CPU time to the performance log, after a /reload or relog. Costs a little CPU while on: turn it off when done." },
			},
			{
				S{ cvar = "maxFPS", text = "Max Frame Rate", minValue = 0, maxValue = 300, valueStep = 10, zeroText = "Unlimited",
				   tooltip = "Frame rate cap while the game window has focus. 0 means unlimited." },
				S{ cvar = "maxFPSBk", text = "Max Background Frame Rate", minValue = 0, maxValue = 300, valueStep = 10, zeroText = "Unlimited",
				   tooltip = "Frame rate cap while the game window is in the background. 0 means unlimited." },
			},
		},
		status = {
			{ "Last Frame", "hdCataRenderPerfInfo" },
		},
	},
};

-- The Vulkan effects register their CVars only when Vulkan runs (hdAOQuality is one of them).
function VulkanRunning ()
	return GetCVar("hdAOQuality") ~= nil;
end

local function RendererName ()
	return strlower(GetCVar("gxApi") or "") == "vulkan" and "Vulkan" or "Direct3D 9";
end

local function ForRenderer (entry)
	return not ((entry.d3d9 and VulkanRunning()) or (entry.vulkan and not VulkanRunning()));
end

-- Zeppelin F-223A: the client reports it in hdSunInfo ("... MSAA is on ..."), so this is the running state, not a
-- Multisampling value still waiting for a restart. ACI-475: hdSunInfo says so only while Multisampling blocks the G-buffer
-- effects, so Effects With Multisampling (hdMsaaGBuffer) on un-greys every noMsaa entry.
function MsaaRunning ()
	return VulkanRunning() and strfind(GetCVar("hdSunInfo") or "", "MSAA is on", 1, true) ~= nil;
end

-- Zeppelin F-223E: an entry with vulkanAs stands for another setting under Vulkan (same control, the Vulkan CVar).
local function Resolve (entry)
	if ( entry.prepare ) then
		entry.prepare(entry); -- Zeppelin ACI-475: a preset slider that depends on the renderer and Multisampling
	end
	if ( not entry.vulkanAs or not VulkanRunning() ) then
		return entry;
	end
	local resolved = { baseCvar = entry.cvar };
	for k, v in pairs(entry) do resolved[k] = v; end
	for k, v in pairs(entry.vulkanAs) do resolved[k] = v; end
	resolved.vulkanAs = nil;
	return resolved;
end

-- Usable now: the running renderer has it, and Multisampling does not switch it off (entry.noMsaa: needs the G-buffer,
-- which Multisampling blocks unless Effects With Multisampling is on).
local function Usable (entry)
	return ForRenderer(entry) and not (entry.noMsaa and MsaaRunning());
end

local function Exists (entry)
	if ( not ForRenderer(entry) ) then
		return false;
	end
	if ( entry.needs ) then
		return GetCVar(entry.needs) ~= nil; -- Zeppelin ACI-475: a preset slider, shown when its CVars exist
	end
	return entry.label or entry.key or GetCVar(entry.cvar) ~= nil;
end

-- entry.text is either a stock global string name (FARCLIP) or the label itself.
local function Label (entry)
	local text = _G[entry.text];
	return type(text) == "string" and text or entry.text;
end

local function FormatValue (entry, value)
	if ( entry.clock ) then
		-- Zeppelin F-223E: hours as a clock; below 0 the client follows the server's time.
		if ( value < 0 ) then
			return "Real Time";
		end
		local minutes = floor(value * 60 + 0.5);
		return format("%02d:%02d", floor(minutes / 60), minutes % 60);
	elseif ( entry.zeroText and value < (entry.zeroBelow or 0.5) ) then
		return entry.zeroText;
	elseif ( entry.decimals ) then
		return format("%."..entry.decimals.."f", value);
	elseif ( entry.names ) then
		return entry.names[floor(value + 0.5)] or format("%d", value);
	elseif ( entry.valueStep < 0.1 ) then
		return format("%.2f", value);
	elseif ( entry.valueStep < 1 ) then
		return format("%.1f", value);
	end
	return format("%d", value);
end

local function Slider_UpdateText (self, value)
	_G[self:GetName().."Text"]:SetText(Label(self.zepEntry)..": "..FormatValue(self.zepEntry, value));
end

local function Slider_OnValueChanged (self, value)
	self.newValue = value;
	Slider_UpdateText(self, value);
	-- Zeppelin F-223E: a preview control (time of day, weather) takes effect while it is dragged.
	if ( self.zepEntry.live and self:GetParent():IsVisible() ) then
		SetCVar(self.zepEntry.cvar, value);
	end
	if ( self:GetParent():IsVisible() ) then
		VideoOptionsFrameApply:Enable();
	end
end

-- [[ The explanation box ]] --

-- Only a greyed-out control (one for the other renderer, or one Multisampling switches off) gets this line.
local function Needs (entry)
	if ( Usable(entry) ) then
		-- Zeppelin ACI-475: a control that works under Multisampling with less than its full effect says so
		return (entry.msaaNote and MsaaRunning()) and ("|cffffd100"..entry.msaaNote.."|r") or "";
	elseif ( ForRenderer(entry) ) then
		return "|cffff2020Needs Multisampling off or Effects With Multisampling on|r (Anti-Aliasing page).";
	end
	local text = "|cffff2020Needs "..(entry.vulkan and "Vulkan" or "Direct3D 9")..".|r";
	return entry.other and (text.." "..entry.other) or text;
end

local function Explain (entry)
	local text = entry.info or entry.tooltip or _G["OPTION_TOOLTIP_"..entry.text] or "";
	if ( entry.tooltipRequirement and not entry.info ) then
		text = text.." "..entry.tooltipRequirement;
	end
	return text;
end

local function ShowStatus (panel)
	local box = panel.zepBox;
	box.info:Hide();
	box.status:Show();
	box.wait = 0;
end

local function ShowInfo (panel, entry)
	local box = panel.zepBox;
	box.name:SetText(Label(entry));
	box.text:SetText(Explain(entry));
	box.works:SetText(Needs(entry));
	local measured = benchResults[entry.key or entry.cvar or ""];
	if ( measured ) then
		box.cost:SetText("|cffffd100Measured on this PC:|r "..measured.text);
	elseif ( entry.cost ) then
		box.cost:SetText("|cffffd100Cost|r ("..RIG.."): "..entry.cost);
	else
		box.cost:SetText("|cffffd100Cost:|r not measured yet.");
	end
	box.status:Hide();
	box.info:Show();
end

local function HookExplain (panel, control, entry)
	-- F-234: the explanation box replaces the hover tooltip on the themed pages (user, 2026-11-01): the stock template's
	-- OnEnter shows GameTooltip first, this hook runs after it and hides it again.
	control:HookScript("OnEnter", function () if ( TOOLTIP ) then TOOLTIP:Hide(); end ShowInfo(panel, entry); end);
	control:HookScript("OnLeave", function () ShowStatus(panel); end);
end

local function BuildBox (panel)
	local name = panel:GetName();
	local box = CreateFrame("Frame", name.."Box", panel, "OptionsBoxTemplate");
	box:SetPoint("BOTTOMLEFT", 16, 8);
	box:SetPoint("BOTTOMRIGHT", -16, 8);
	box:SetHeight(INFO_HEIGHT);
	box:SetBackdropBorderColor(0.4, 0.4, 0.4);
	box:SetBackdropColor(0.15, 0.15, 0.15);
	_G[name.."BoxTitle"]:SetText("");
	panel.zepBox = box;

	-- What the control under the mouse does.
	local info = CreateFrame("Frame", nil, box);
	info:SetAllPoints();
	info:Hide();
	box.info = info;
	box.name = info:CreateFontString(nil, "ARTWORK", FONT.Normal);
	box.name:SetPoint("TOPLEFT", 10, -8);
	box.name:SetPoint("RIGHT", -10, 0);
	box.name:SetJustifyH("LEFT");
	box.text = info:CreateFontString(nil, "ARTWORK", FONT.HighlightSmall);
	box.text:SetPoint("TOPLEFT", box.name, "BOTTOMLEFT", 0, -3);
	box.text:SetPoint("RIGHT", -10, 0);
	box.text:SetHeight(40);
	box.text:SetJustifyH("LEFT");
	box.text:SetJustifyV("TOP");
	box.works = info:CreateFontString(nil, "ARTWORK", FONT.HighlightSmall);
	box.works:SetPoint("TOPLEFT", box.text, "BOTTOMLEFT", 0, -1);
	box.works:SetPoint("RIGHT", -10, 0);
	box.works:SetHeight(11);
	box.works:SetJustifyH("LEFT");
	box.cost = info:CreateFontString(nil, "ARTWORK", FONT.HighlightSmall);
	box.cost:SetPoint("TOPLEFT", box.works, "BOTTOMLEFT", 0, 0);
	box.cost:SetPoint("RIGHT", -10, 0);
	box.cost:SetHeight(26);
	box.cost:SetJustifyH("LEFT");
	box.cost:SetJustifyV("TOP");

	-- Otherwise: what each effect on the page reports it is doing right now (its read-only ...Info CVar). One line
	-- each, cut short rather than wrapped, so a long report cannot push the others out of the box.
	local status = CreateFrame("Frame", nil, box);
	status:SetAllPoints();
	box.status = status;
	local header = status:CreateFontString(nil, "ARTWORK", FONT.Normal);
	header:SetPoint("TOPLEFT", 10, -8);
	header:SetJustifyH("LEFT");
	box.header = header;
	local hint = status:CreateFontString(nil, "ARTWORK", FONT.DisableSmall);
	hint:SetPoint("TOPRIGHT", -10, -9);
	hint:SetJustifyH("RIGHT");
	box.hint = hint;
	box.lines = {};
	for i = 1, STATUS_LINES do
		local line = status:CreateFontString(nil, "ARTWORK", FONT.HighlightSmall);
		line:SetHeight(12);
		line:SetJustifyH("LEFT");
		line:SetPoint("TOPLEFT", (i == 1) and header or box.lines[i - 1], "BOTTOMLEFT", 0, (i == 1) and -3 or 0);
		line:SetPoint("RIGHT", -10, 0);
		box.lines[i] = line;
	end

	box.wait = 0;
	status:SetScript("OnUpdate", function (self, elapsed)
		box.wait = box.wait - elapsed;
		if ( box.wait > 0 ) then
			return;
		end
		box.wait = STATUS_INTERVAL;
		local rows = panel.zepStatus or {};
		if ( #rows > 0 ) then
			header:SetText("Status ("..RendererName()..")");
			hint:SetText("Point at a setting for details.");
		else
			header:SetText("Renderer: "..RendererName());
			hint:SetText("");
			box.lines[1]:SetText("Point at a setting to see what it does and what it costs.");
		end
		for i = (#rows > 0) and 1 or 2, STATUS_LINES do
			local row = rows[i];
			box.lines[i]:SetText(row and (row[1]..": "..(GetCVar(row[2]) or "not started")) or "");
		end
	end);
end

-- [[ Controls ]] --

local function AddCheck (panel, entry, x, y)
	local check = CreateFrame("CheckButton", panel:GetName().."Check"..(#panel.controls + 1), panel, "VideoOptionsSmallCheckButtonTemplate");
	local sub = entry.sub and not (entry.msaaAlone and MsaaRunning());
	check:SetPoint("TOPLEFT", panel.subText, "BOTTOMLEFT", x + (sub and 16 or 0), y);
	check.type = CONTROLTYPE_CHECKBOX;
	check.cvar = entry.cvar;
	check.label = entry.label;
	panel.options[entry.cvar or entry.label] = entry;
	BlizzardOptionsPanel_RegisterControl(check, panel);
	return check;
end

local function AddSlider (panel, entry, x, y)
	local slider = CreateFrame("Slider", panel:GetName().."Slider"..(#panel.controls + 1), panel, "OptionsSliderTemplate");
	slider:SetWidth(SLIDER_WIDTH);
	slider:SetPoint("TOPLEFT", panel.subText, "BOTTOMLEFT", x + 4, y - SLIDER_LABEL);
	slider.type = CONTROLTYPE_SLIDER;
	slider.cvar = entry.cvar;
	slider.label = entry.label;
	slider.zepEntry = entry;
	slider.SetDisplayValue = slider.SetValue;
	slider.SetValue = function (self, value)
		self:SetDisplayValue(value);
		BlizzardOptionsPanel_SetCVarSafe(self.cvar, value);
	end
	if ( entry.key ) then
		-- Zeppelin ACI-475: a preset slider writes its step's CVars and reads its position back from them
		slider.cvar = nil;
		slider.SetValue = function (self, value)
			self:SetDisplayValue(value);
			entry.write(value, panel);
		end
		slider.GetCurrentValue = function () return entry.read(GetCVar); end
		slider.defaultValue = entry.read(function (cvar) return GetCVar(cvar) ~= nil and GetCVarDefault(cvar) or nil; end);
	elseif ( entry.setup ) then
		entry.setup(slider);
	elseif ( entry.invert ) then
		-- Zeppelin I-440: the slider runs against the CVar (as BaseMipSetup): right = the CVar's lowest value.
		slider.SetValue = function (self, value)
			self:SetDisplayValue(value);
			BlizzardOptionsPanel_SetCVarSafe(self.cvar, entry.maxValue - value + entry.minValue);
		end
		slider.GetCurrentValue = function (self)
			return entry.minValue - BlizzardOptionsPanel_GetCVarSafe(self.cvar) + entry.maxValue;
		end
	end
	if ( entry.onSet ) then
		-- Zeppelin ACI-475: a range that other settings follow (Character Shadow Range: the map size)
		local set = slider.SetValue;
		slider.SetValue = function (self, value) set(self, value); entry.onSet(panel); end
	end
	slider:SetScript("OnValueChanged", Slider_OnValueChanged);
	panel.options[entry.cvar or entry.label] = entry;
	BlizzardOptionsPanel_RegisterControl(slider, panel);
	return slider;
end

-- A control for the other renderer: drawn greyed out, not registered with the panel (its CVar may not exist under this
-- renderer, so Okay, Cancel, Defaults and Apply must never touch it).
local function AddGreyed (panel, entry, x, y)
	panel.zepGreyed = (panel.zepGreyed or 0) + 1;
	local name = panel:GetName().."Greyed"..panel.zepGreyed;
	local control;
	if ( entry.kind == CONTROLTYPE_CHECKBOX ) then
		control = CreateFrame("CheckButton", name, panel, "VideoOptionsSmallCheckButtonTemplate");
		control:SetPoint("TOPLEFT", panel.subText, "BOTTOMLEFT", x + (entry.sub and 16 or 0), y);
		_G[name.."Text"]:SetText(Label(entry));
		control:SetChecked(false);
		CheckButton_Disable(control);
	else
		control = CreateFrame("Slider", name, panel, "OptionsSliderTemplate");
		control:SetWidth(SLIDER_WIDTH);
		control:SetPoint("TOPLEFT", panel.subText, "BOTTOMLEFT", x + 4, y - SLIDER_LABEL);
		control:SetMinMaxValues(entry.minValue, entry.maxValue);
		control:SetValueStep(entry.valueStep);
		control:SetValue(entry.minValue);
		_G[name.."Text"]:SetText(Label(entry));
		_G[name.."Low"]:SetText(FormatValue(entry, entry.minValue));
		_G[name.."High"]:SetText(FormatValue(entry, entry.maxValue));
		BlizzardOptionsPanel_Slider_Disable(control);
	end
	return control;
end

local function BuildControls (panel)
	local def = panel.zepDef;
	-- Setting up the sliders runs their OnValueChanged while the page is visible, which would light up Apply.
	local applyWasEnabled = VideoOptionsFrameApply:IsEnabled() == 1 or VideoOptionsFrameApply:IsEnabled() == true;
	local byKey, greyed, valueDeps, offDeps = {}, {}, {}, {};
	for column, entries in ipairs(def.columns) do
		local x, y = COLUMN_X[column], -10 - (def.topSpace or 0);
		-- The running renderer's controls first, then the other renderer's greyed out at the foot of the column, so a
		-- shared control never sits under the other renderer's parent (Ripples under HD Water on Vulkan).
		local ordered = {};
		-- Zeppelin F-223A: the other renderer's settings are not shown at all (user, 2026-11-04: Vulkan first); only a
		-- setting Multisampling switches off is drawn greyed, at the foot of its column.
		for _, entry in ipairs(entries) do entry = Resolve(entry); if ( Usable(entry) ) then tinsert(ordered, entry); end end
		for _, entry in ipairs(entries) do entry = Resolve(entry); if ( ForRenderer(entry) and not Usable(entry) ) then tinsert(ordered, entry); end end
		for _, entry in ipairs(ordered) do
			-- Zeppelin F-234: a control shared by both renderers can hang under a different parent on Vulkan.
			local parent = (entry.parentVulkan and VulkanRunning()) and entry.parentVulkan or entry.parent;
			if ( entry.msaaAlone and MsaaRunning() ) then
				parent = nil;
			end
			if ( not Usable(entry) and (not parent or greyed[parent] or byKey[parent]) ) then
				greyed[entry.cvar or entry.label] = AddGreyed(panel, entry, x, y);
				if ( entry.baseCvar ) then greyed[entry.baseCvar] = greyed[entry.cvar]; end
				y = y - (entry.kind == CONTROLTYPE_CHECKBOX and CHECK_HEIGHT or SLIDER_HEIGHT);
				HookExplain(panel, greyed[entry.cvar or entry.label], entry);
			elseif ( Exists(entry) and (not parent or byKey[parent]) ) then
				local control;
				if ( entry.kind == CONTROLTYPE_CHECKBOX ) then
					control = AddCheck(panel, entry, x, y);
					y = y - CHECK_HEIGHT;
				else
					control = AddSlider(panel, entry, x, y);
					y = y - SLIDER_HEIGHT;
				end
				byKey[entry.cvar or entry.label] = control;
				if ( entry.baseCvar ) then byKey[entry.baseCvar] = control; end -- children name the Direct3D 9 setting
				control.zepDep = entry;
				if ( parent and (entry.parentValue or byKey[parent].type == CONTROLTYPE_SLIDER) ) then
					-- Zeppelin F-223A: usable only while the parent slider sits on parentValue (Coverage Edges needs
					-- Foliage AA = Coverage): greyed by the parent's value, not its on/off state.
					valueDeps[parent] = valueDeps[parent] or {};
					tinsert(valueDeps[parent], control);
				elseif ( parent ) then
					BlizzardOptionsPanel_SetupDependentControl(byKey[parent], control);
				end
				if ( entry.offWhen ) then
					tinsert(offDeps, { control = control, parent = parent, off = entry.offWhen });
				end
				HookExplain(panel, control, entry);
			end
		end
	end
	panel.zepByKey = byKey;
	for parentKey, deps in pairs(valueDeps) do
		local parentControl = byKey[parentKey];
		if ( parentControl ) then
			local function Follow (self, value)
				value = value or self:GetValue();
				-- Zeppelin ACI-475: under a preset slider a child works from parentMin (1) up
				local position = floor(value + 0.5);
				for _, dep in ipairs(deps) do
					local e = dep.zepDep;
					local on = (e.parentValue and position == e.parentValue) or (not e.parentValue and position >= (e.parentMin or 1));
					if ( dep.type == CONTROLTYPE_CHECKBOX ) then
						if ( on ) then CheckButton_Enable(dep, true); else CheckButton_Disable(dep); end
					elseif ( on ) then
						BlizzardOptionsPanel_Slider_Enable(dep);
					else
						BlizzardOptionsPanel_Slider_Disable(dep);
					end
				end
			end
			parentControl:HookScript("OnValueChanged", Follow);
			parentControl.zepFollow = Follow;
		end
	end

	-- Zeppelin I-440: a slider that only counts while a check box is off (Shade Softness: Light Shafts off) is greyed
	-- while that box is ticked, or its parent is not.
	for _, dep in ipairs(offDeps) do
		local parentCheck, offCheck = dep.parent and byKey[dep.parent], byKey[dep.off];
		if ( offCheck ) then
			local function Follow ()
				if ( (not parentCheck or parentCheck:GetChecked()) and not offCheck:GetChecked() ) then
					BlizzardOptionsPanel_Slider_Enable(dep.control);
				else
					BlizzardOptionsPanel_Slider_Disable(dep.control);
				end
			end
			offCheck:HookScript("OnClick", Follow);
			if ( parentCheck ) then parentCheck:HookScript("OnClick", Follow); end
			panel:HookScript("OnShow", Follow);
			dep.control.zepFollow = Follow;
		end
	end

	-- The same set-up the stock panels get on PLAYER_ENTERING_WORLD / SET_GLUE_SCREEN (labels, tooltips, ranges, values).
	BlizzardOptionsPanel_OnEvent(panel, SETUP_EVENT);
	for _, control in ipairs(panel.controls) do
		local entry = control.zepEntry;
		if ( entry ) then
			if ( entry.after ) then
				entry.after(control);
			elseif ( entry.invert ) then
				control.defaultValue = entry.maxValue - (tonumber(GetCVarDefault(entry.cvar)) or entry.maxValue) + entry.minValue;
			end
			local minValue, maxValue = control:GetMinMaxValues();
			_G[control:GetName().."Low"]:SetText(entry.ends and entry.ends[1] or FormatValue(entry, minValue));
			_G[control:GetName().."High"]:SetText(entry.ends and entry.ends[2] or FormatValue(entry, maxValue));
			Slider_UpdateText(control, control:GetValue());
		end
	end
	panel.refresh(panel);
	for _, control in pairs(byKey) do
		if ( control.zepFollow ) then control.zepFollow(control); end
	end
	if ( not applyWasEnabled ) then
		VideoOptionsFrameApply:Disable();
	end
end

local function BuildPage (def)
	local panel = CreateFrame("Frame", def.name, VideoOptionsFramePanelContainer);
	panel.name = def.title;
	panel.options = {};
	panel.controls = {};
	panel.zepDef = def;
	panel:Hide();

	local titleText = panel:CreateFontString(def.name.."Title", "ARTWORK", FONT.NormalLarge);
	titleText:SetPoint("TOPLEFT", 16, -16);
	titleText:SetText(def.title);

	panel.subText = panel:CreateFontString(def.name.."SubText", "ARTWORK", FONT.HighlightSmall);
	panel.subText:SetPoint("TOPLEFT", titleText, "BOTTOMLEFT", 0, -8);
	panel.subText:SetPoint("RIGHT", -32, 0);
	panel.subText:SetJustifyH("LEFT");
	panel.subText:SetText(def.subText);

	BuildBox(panel);

	panel:SetScript("OnShow", function (self)
		if ( not self.zepBuilt ) then
			self.zepBuilt = true;
			self.zepStatus = {};
			for _, row in ipairs(def.status) do
				if ( ForRenderer(row) ) then
					tinsert(self.zepStatus, row);
				end
			end
			BuildControls(self);
		end
		ShowStatus(self);
	end);

	VideoOptionsPanel_OnLoad(panel, nil, nil, nil, def.refresh);
	return panel;
end

-- [[ View distance lock ]] --
-- Cataclysm View Distance takes the far clip from its View Quality preset and the horizon from that, so View Distance
-- and Horizon Distance do nothing while it is on: greyed out then. The check box's unsaved state counts.
local function LockViewDistance (panel)
	local byKey = panel.zepByKey;
	if ( not byKey ) then
		return;
	end
	local cata = byKey.zepCataView;
	local locked = cata and floor(cata:GetValue() + 0.5) > 0 or false;
	for _, key in ipairs({ "farclip", "horizonFarclipScale" }) do
		local slider = byKey[key];
		if ( slider ) then
			if ( locked ) then
				BlizzardOptionsPanel_Slider_Disable(slider);
			else
				BlizzardOptionsPanel_Slider_Enable(slider);
			end
		end
	end
	if ( cata and not cata.zepLockHooked ) then
		cata.zepLockHooked = true;
		cata:HookScript("OnValueChanged", function () LockViewDistance(panel); end);
	end
end

PAGES[1].refresh = function (self)
	BlizzardOptionsPanel_Refresh(self);
	LockViewDistance(self);
end

local built = {};
for _, def in ipairs(PAGES) do
	tinsert(built, BuildPage(def));
end

-- [[ Display: the stock Resolution page plus the renderer switch ]] --
-- The renderer has no 0/1 CVar of its own: the check box writes gxApi and the stock restart alert follows. It sits in
-- the free slot under Disable Resize, level with Fix Input Lag.
local display = VideoOptionsResolutionPanel;
display.name = "Display";
VideoOptionsResolutionPanelTitle:SetText("Display");
display.options[VULKAN_KEY] = { text = "Vulkan Renderer", default = "0", gameRestart = 1,
	tooltip = "Draw the game with Vulkan instead of Direct3D 9. If Vulkan cannot start, the game falls back to Direct3D 9. The HD effects on the other pages say which renderer they need.",
	tooltipRequirement = OPTION_RESTART_REQUIREMENT };
local vulkan = CreateFrame("CheckButton", "VideoOptionsResolutionPanelZepVulkan", display, "VideoOptionsSmallCheckButtonTemplate");
vulkan:SetPoint("TOPLEFT", VideoOptionsResolutionPanelDisableResize, "BOTTOMLEFT", -16, -4);
vulkan.type = CONTROLTYPE_CHECKBOX;
vulkan.label = VULKAN_KEY;
vulkan.GetValue = function ()
	return strlower(GetCVar("gxApi") or "") == "vulkan" and "1" or "0";
end
BlizzardOptionsPanel_RegisterControl(vulkan, display);
display:HookScript("OnEvent", function (self, event)
	if ( event == SETUP_EVENT ) then
		vulkan.SetValue = function (self, value)
			self.value = value;
			SetCVar("gxApi", value == "1" and "vulkan" or "d3d9");
		end
	end
end);

-- [[ Multisampling on the Anti-Aliasing page ]] --
-- Zeppelin F-223A (user, 2026-11-05): Multisampling lives on the Anti-Aliasing page. ACI-475 (user, 2026-12-14): a slider
-- Off / 2x / 4x / 8x instead of the stock drop-down of colour/depth/sample formats. The stock drop-down stays registered
-- with the Display panel, hidden: the slider only sets its newValue, so Okay / Cancel / Defaults and the graphics restart
-- run exactly as before. Each step is the format with the running colour/depth bits (else the deepest) for that count;
-- only counts the GPU offers are steps.
do
	local msaa = VideoOptionsResolutionPanelMultiSampleDropDown;
	local aa = ZepVideoAAPanel;
	if ( msaa and aa ) then
		msaa:Hide();
		msaa.Show = function () end;
		if ( VideoOptionsResolutionPanelUseUIScale ) then -- in game only
		VideoOptionsResolutionPanelUseUIScale:ClearAllPoints();
		VideoOptionsResolutionPanelUseUIScale:SetPoint("TOPLEFT", VideoOptionsResolutionPanelResolutionDropDown, "BOTTOMRIGHT", 16, -2);
		end

		local steps, stepOf = {}, {};
		local function Formats ()
			wipe(steps); wipe(stepOf);
			local list = { GetMultisampleFormats() };
			local cur = GetCurrentMultisampleFormat() or 1;
			local curColor, curDepth = list[cur * 3 - 2], list[cur * 3 - 1];
			local best = {};
			for i = 1, #list, 3 do
				local index, color, depth, count = (i + 2) / 3, list[i], list[i + 1], list[i + 2];
				local b = best[count];
				local score = ((color == curColor and depth == curDepth) and 10000 or 0) + color * 10 + depth;
				if ( not b or score > b.score ) then best[count] = { index = index, score = score }; end
			end
			for count in pairs(best) do tinsert(steps, count); end
			sort(steps);
			for i, count in ipairs(steps) do stepOf[best[count].index] = i; steps[i] = { count = count, index = best[count].index }; end
			for i = 1, #list, 3 do
				local index, count = (i + 2) / 3, list[i + 2];
				if ( not stepOf[index] ) then
					for k, step in ipairs(steps) do if ( step.count == count ) then stepOf[index] = k; end end
				end
			end
		end
		local function StepName (i)
			local count = steps[i] and steps[i].count or 1;
			return count <= 1 and "Off" or (count.."x");
		end

		local entry = { text = "Multisampling", key = "zepMsaa",
			info = "Smooths the jagged edges of everything drawn: characters, buildings, terrain. Higher is smoother. Applies when you press Okay (the screen flickers once).",
			cost = "4x about 2x the frame time with Effects With Multisampling on the F-219 iGPU at 1080p; 8x more again, and more GPU memory." };
		local slider = CreateFrame("Slider", "ZepVideoAAPanelMultisample", aa, "OptionsSliderTemplate");
		slider:SetWidth(SLIDER_WIDTH);
		slider:SetPoint("TOPLEFT", aa.subText, "BOTTOMLEFT", COLUMN_X[1] + 4, -10 - SLIDER_LABEL);
		slider:SetValueStep(1);
		local label, low, high = _G[slider:GetName().."Text"], _G[slider:GetName().."Low"], _G[slider:GetName().."High"];
		local busy;
		local function Show (i)
			label:SetText("Multisampling: "..StepName(i));
		end
		local function Refresh ()
			Formats();
			busy = true;
			slider:SetMinMaxValues(1, max(#steps, 1));
			low:SetText(StepName(1)); high:SetText(StepName(#steps));
			local i = stepOf[msaa.newValue or GetCurrentMultisampleFormat() or 1] or 1;
			slider:SetValue(i); Show(i);
			busy = nil;
			if ( #steps < 2 ) then slider:Disable(); else slider:Enable(); end
		end
		slider:SetScript("OnValueChanged", function (self, value)
			local i = floor(value + 0.5);
			Show(i);
			if ( busy or not steps[i] ) then return; end
			local index = steps[i].index;
			SetSelectedID(msaa, index);
			msaa.newValue = (index ~= msaa.value) and index or nil;
		end);
		HookExplain(aa, slider, entry);
		benchMsaa = function ()
			Formats();
			local own = GetCurrentMultisampleFormat() or 1;
			local off = steps[1] and steps[1].count <= 1 and steps[1].index or nil;
			local ownStep = stepOf[own];
			if ( ownStep == 1 ) then off = own; end
			return { entry = entry, own = own, ownText = StepName(ownStep or 1), off = off };
		end
		aa:HookScript("OnShow", Refresh);
		hooksecurefunc(msaa, "RefreshValue", function () if ( aa:IsShown() ) then Refresh(); end end);
		Refresh();
	end
end

-- [[ Category list ]] --
-- Display, the themed pages, then whatever else registered (stereo, loot beam, ...). The stock Effects page leaves the
-- list, so its Okay / Cancel / Defaults never run on controls nobody can see.
local list = VideoOptionsFrame.categoryList;
local rest = {};
for _, panel in ipairs(list) do
	if ( panel ~= display and panel ~= VideoOptionsEffectsPanel ) then
		local ours = false;
		for _, page in ipairs(built) do
			if ( page == panel ) then
				ours = true;
			end
		end
		if ( not ours ) then
			tinsert(rest, panel);
		end
	end
end
wipe(list);
tinsert(list, display);
for _, page in ipairs(built) do
	tinsert(list, page);
end
for _, panel in ipairs(rest) do
	tinsert(list, panel);
end
VideoOptionsEffectsPanel:Hide();
VideoOptionsFrameCategoryFrame:update();

-- The login screen has no world to measure: Measure Costs and the CPU profiler are in-game only.
if ( IN_GLUE ) then
	return;
end

-- [[ Zeppelin F-223A: Measure Costs (rewritten for ACI-480) ]] --
-- Names what makes the frame rate poor here, on this PC: every setting is switched from the player's own value to off (or
-- its lowest) while the player stands still, and the time a frame gets shorter by is what the setting costs.
--   /zepbench         two rounds, own value against off; the button on the Performance page
--   /zepbench quick   one round
--   /zepbench range   the lowest against the highest value of each setting, whatever the player uses
--   /zepbench stop    stops and puts everything back
-- The run is own, A off, own, B off, own ... : each "off" window is compared with the own-settings windows on both sides
-- of it, so a scene that slowly changes cancels out. The own windows also say how far off a figure can be: each against
-- the mean of its two neighbours should differ by nothing, and what it does differ by is the noise.
-- Times come from the client's hdBenchClock (HdBenchClock.cpp): frame, processor (the game thread less its waits for the
-- graphics card and the screen) and graphics card, in milliseconds a frame. A client without it, or Direct3D 9, gives the
-- frame time only. Results: chat, each setting's box, Logs\Bench.log (hdBenchLog).
-- Left out, and said so in the log: settings already at their lowest, settings that need a logout or restart, and those
-- whose cost the scene cannot show (death, invisibility, footprints, weather).
-- Each window: its settling time (a setting's first frames can hitch: shaders compiling, terrain loading) and BENCH_SKIP
-- frames are thrown away, then at least BENCH_MEASURE seconds and BENCH_MIN frames are kept; the figure is the mean of the
-- middle 60% of them. A full run must stay inside the client's 5 minute AFK timer (user, 2026-11-04).
local BENCH_SETTLE, BENCH_MEASURE, BENCH_SKIP, BENCH_MIN = 0.3, 1.0, 4, 12;
local BENCH_LINES = 10; -- results named in chat; at least the first BENCH_TOP, however small
local BENCH_TOP = 5;
local BENCH_TAG = "|cffffd100Measure Costs:|r ";
local bench = CreateFrame("Frame");
bench:Hide();
local benchText = UIParent:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge");
benchText:SetPoint("TOP", UIParent, "TOP", 0, -120);
benchText:Hide();

local function BenchLog (line)
	if ( GetCVar("hdBenchLog") ) then -- the client's Logs\Bench.log writer (HdCataRenderPerf.cpp)
		SetCVar("hdBenchLog", line);
	end
end

local function BenchSay (line)
	DEFAULT_CHAT_FRAME:AddMessage(line);
end

local SCENE_NOTE = { water = "only costs with water in view", sun = "only costs with the sun in view",
	grass = "depends on how much grass is in view" };
local function SceneSkip (scene)
	if ( scene == "dead" and not UnitIsDeadOrGhost("player") ) then return "needs your character dead"; end
	if ( scene == "invisible" and not IsStealthed() ) then return "needs your character stealthed or invisible"; end
	if ( scene == "moving" ) then return "needs your character moving"; end
	if ( scene == "weather" and (tonumber(GetCVar("hdWeather") or "") or -1) < 1 ) then return "needs rain or snow (force it with Weather on the Lamps page)"; end
	return nil;
end

-- Parts of a preset slider worth a figure of their own: { parent key, label, CVar, value that switches it off }.
local BENCH_PARTS = {
	zepWorldShadows = {
		{ key = "benchSun", text = "Soft Sun Shadows", cvar = "hdSunShadows", off = 0, offText = "Off" },
		{ key = "benchShadowUpdate", text = "World Shadows Redrawn Every Frame", cvar = "hdShadowWorldUpdate", off = 0, offText = "Off" },
		{ key = "benchShadowCasters", text = "World Shadows of Trees and Objects", cvar = "hdShadowWorldCasters", off = 0, offText = "Buildings only" },
	},
};

local benchEntries;
local function BenchParentOn (e)
	local parent = (e.parentVulkan and VulkanRunning()) and e.parentVulkan or e.parent;
	if ( not parent or (e.msaaAlone and MsaaRunning()) ) then
		return true;
	end
	local p = benchEntries[parent];
	if ( not p or not p.key ) then
		return GetCVar(parent) ~= "0";
	end
	local position = p.read(GetCVar);
	if ( e.parentValue ) then
		return position == e.parentValue;
	end
	return position >= (e.parentMin or 1);
end

-- A test: low() switches the setting off, high() to its highest (range only); own / lowText / highText name the values.
local function BenchCandidates (range)
	local tests, skipped = {}, {};
	benchEntries = {};
	for _, def in ipairs(PAGES) do
		for _, entries in ipairs(def.columns) do
			for _, raw in ipairs(entries) do
				local e = Resolve(raw);
				if ( e.key or e.cvar ) then benchEntries[e.key or e.cvar] = e; end
			end
		end
	end
	local function Skip (label, why) tinsert(skipped, label..": "..why); end
	local function Add (e)
		if ( e.d3d9 and VulkanRunning() and e.key ) then
			Skip(Label(e), "Direct3D 9 only, not drawn now");
			return;
		end
		if ( not Usable(e) or not Exists(e) or e.logout or e.gameRestart or e.restart or e.setup or e.after or e.label and not e.key or (e.live and not e.bench) ) then
			return;
		end
		local low, high, own = 0, 1, nil;
		if ( e.key ) then
			if ( not e.needs ) then return; end -- a colour or darkness slider
			low, high = e.benchLow or e.minValue, e.maxValue;
			own = e.read(GetCVar);
		else
			if ( e.kind == CONTROLTYPE_SLIDER ) then
				-- Strength, colour and radius sliders change the look, not the frame rate: left out unless marked bench.
				if ( not e.names and (e.decimals or e.valueStep < 1) and not e.bench ) then return; end
				low, high = e.minValue, e.maxValue;
			end
			own = tonumber(GetCVar(e.cvar)) or low;
		end
		if ( (e.cvar == "farclip" or e.cvar == "horizonFarclipScale") and GetCVar("hdCataViewDistance") == "1" ) then
			Skip(Label(e), "Cataclysm View Distance decides it");
			return;
		end
		if ( not BenchParentOn(e) ) then
			Skip(Label(e), "the setting it belongs to is off");
			return;
		end
		local skip = e.scene and SceneSkip(e.scene);
		if ( skip ) then
			Skip(Label(e), skip);
			return;
		end
		if ( not range and own <= low + 0.001 ) then
			Skip(Label(e), "already off or at its lowest");
			return;
		end
		local function Name (value)
			if ( e.kind == CONTROLTYPE_CHECKBOX ) then return value == 0 and "Off" or "On"; end
			return FormatValue(e, value);
		end
		local function Set (value)
			if ( e.key ) then e.write(value); else Put(e.cvar, value); end
		end
		tinsert(tests, { entry = e, key = e.key or e.cvar, label = Label(e), settle = e.benchSettle, own = Name(own), lowText = Name(low), highText = Name(high),
			low = function () Set(low); end, high = function () Set(high); end });
		if ( not range and BENCH_PARTS[e.key or ""] ) then
			for _, part in ipairs(BENCH_PARTS[e.key]) do
				local value = tonumber(GetCVar(part.cvar) or "");
				if ( value and value ~= part.off ) then
					tinsert(tests, { entry = part, key = part.key, label = part.text, own = "On", lowText = part.offText,
						low = function () Put(part.cvar, part.off); end });
				end
			end
		end
	end
	for _, def in ipairs(PAGES) do
		if ( def.name ~= "ZepVideoPerformancePanel" ) then
			for _, entries in ipairs(def.columns) do
				for _, raw in ipairs(entries) do Add(Resolve(raw)); end
			end
		end
	end
	-- Multisampling restarts the graphics device at every change (about a second), so it is measured once, at the end.
	local ms = benchMsaa and not range and benchMsaa();
	if ( ms and ms.off and ms.own ~= ms.off ) then
		tests.last = { entry = ms.entry, key = ms.entry.key, label = Label(ms.entry), settle = 3, own = ms.ownText, lowText = "Off",
			low = function () SetMultisampleFormat(ms.off); RestartGx(); end,
			restore = function () SetMultisampleFormat(ms.own); RestartGx(); end };
	elseif ( ms and not range ) then
		Skip(Label(ms.entry), "already off or at its lowest");
	end
	return tests, skipped;
end

-- The run as a flat list of windows. "base" windows are what the others are compared with: the own settings, or in a
-- range run the setting's lowest value.
local function BenchPhases (tests, range, rounds)
	local phases = {};
	local function Window (side, test, settle) tinsert(phases, { side = side, test = test, settle = settle or BENCH_SETTLE }); end
	if ( range ) then
		for _, t in ipairs(tests) do
			Window("base", t, t.settle); Window("alt", t, t.settle); Window("base", t, t.settle);
		end
		return phases;
	end
	Window("base", nil, 1);
	for _ = 1, rounds do
		for _, t in ipairs(tests) do
			Window("alt", t, t.settle); Window("base", nil, t.settle);
		end
	end
	if ( tests.last ) then
		Window("alt", tests.last, tests.last.settle); Window("base", nil, tests.last.settle);
	end
	return phases;
end

-- Puts back every CVar the current test wrote (Put remembers them).
local function BenchRestore (run)
	local saved = putSaved;
	putSaved = nil;
	for cvar, value in pairs(saved or {}) do SetCVar(cvar, value); end
	if ( run.restore ) then
		local restore = run.restore;
		run.restore = nil;
		restore();
	end
end

local function BenchClock (on)
	if ( GetCVar("hdBenchClock") ~= nil ) then
		SetCVar("hdBenchClock", on and "1" or "0");
	end
end

local function BenchStop (run)
	bench:Hide();
	benchText:Hide();
	BenchClock(false);
	BenchRestore(run);
	SetCVar("maxFPS", run.maxFPS);
	SetCVar("maxFPSBk", run.maxFPSBk);
	bench.run = nil;
end

local function BenchCancel ()
	if ( bench.run ) then
		BenchStop(bench.run);
		BenchSay(BENCH_TAG.."cancelled; settings restored.");
		BenchLog("bench cancelled");
	end
end

-- What a frame waits for. cpu and gpu are nil without the client's clock.
local function BenchLimit (w)
	if ( not w.cpu or not w.gpu ) then
		return nil;
	end
	local cpu, gpu = w.cpu >= w.frame * 0.9, w.gpu >= w.frame * 0.9;
	if ( cpu and gpu ) then return "both", "the processor and the graphics card are both at their limit"; end
	if ( cpu ) then return "processor", "the processor is the limit"; end
	if ( gpu or w.gpu > w.cpu ) then return "graphics card", "the graphics card is the limit"; end
	return "other", "neither is the limit: VSync, a frame cap or the driver holds the frame";
end

local function BenchMean (list, field)
	local sum, n = 0, 0;
	for _, w in ipairs(list) do
		if ( w[field] ) then sum = sum + w[field]; n = n + 1; end
	end
	return n > 0 and sum / n or nil;
end

local function BenchDelta (window, before, after, field, sign)
	if ( window[field] and before[field] and after[field] ) then
		return sign * ((before[field] + after[field]) / 2 - window[field]);
	end
end

local function BenchMs (value)
	return value and format("%.2f", value) or "-";
end

local function BenchFinish (run)
	BenchStop(run);
	local phases, range = run.phases, run.range;
	local bases, nulls, tested, order = {}, {}, {}, {};
	for i, w in ipairs(phases) do
		if ( w.side == "base" ) then
			tinsert(bases, w);
			local a, b = phases[i - 2], phases[i + 2];
			if ( range ) then
				-- a setting's two windows at its lowest value differ by noise only (scaled to the noise of a cost)
				if ( b and b.side == "base" and b.test == w.test ) then tinsert(nulls, abs(w.frame - b.frame) * 0.87); end
			elseif ( a and b ) then
				tinsert(nulls, abs((a.frame + b.frame) / 2 - w.frame));
			end
		else
			local t, before, after = w.test, phases[i - 1], phases[i + 1];
			if ( not tested[t] ) then tested[t] = {}; tinsert(order, t); end
			local sign = range and -1 or 1;
			tinsert(tested[t], { frame = BenchDelta(w, before, after, "frame", sign), cpu = BenchDelta(w, before, after, "cpu", sign),
				gpu = BenchDelta(w, before, after, "gpu", sign), base = (before.frame + after.frame) / 2, window = w });
		end
	end
	-- The usual size of a difference that means nothing, from the middle one, so a single hitch does not count; twice
	-- that is what a cost must exceed to be believed.
	sort(nulls);
	local noise = max(0.05, 2 * 1.48 * (nulls[ceil(#nulls / 2)] or 0));
	local own = { frame = BenchMean(bases, "frame"), cpu = BenchMean(bases, "cpu"), gpu = BenchMean(bases, "gpu") };
	local limit, limitText = BenchLimit(own);
	for _, t in ipairs(order) do
		local list = tested[t];
		t.cost, t.cpu, t.gpu = BenchMean(list, "frame"), BenchMean(list, "cpu"), BenchMean(list, "gpu");
		t.margin = noise / math.sqrt(#list);
		t.clear = t.cost > t.margin;
		t.rounds = {};
		for _, r in ipairs(list) do tinsert(t.rounds, format("%.2f", r.frame)); end
		if ( range ) then
			t.from, t.to = BenchMean(list, "base"), nil;
			t.to = t.from + t.cost;
			t.change = t.lowText.." to "..t.highText;
		else
			t.from = own.frame;
			t.to = max(own.frame - t.cost, 0.1);
			t.change = t.own.." to "..t.lowText;
		end
		t.after = BenchLimit({ frame = BenchMean({ list[1].window }, "frame"), cpu = list[1].window.cpu, gpu = list[1].window.gpu });
	end
	sort(order, function (a, b) if ( a.cost == b.cost ) then return a.key < b.key; end return a.cost > b.cost; end);

	local where = tostring(GetRealZoneText());
	local head;
	if ( range ) then
		head = where..". Highest value against the lowest, most expensive first";
	else
		head = format("%s, %.0f fps, %.1f ms a frame", where, 1000 / own.frame, own.frame);
		if ( limit ) then
			head = head..format(" (processor %.1f, graphics card %.1f): |cffffffff%s|r", own.cpu, own.gpu, limitText);
		end
		head = head..". What each setting costs, most expensive first";
	end
	BenchSay(BENCH_TAG..head..":");
	BenchLog(format("bench base frame_ms=%.3f cpu_ms=%s gpu_ms=%s limit=\"%s\" noise_ms=%.2f windows=%d", own.frame, BenchMs(own.cpu), BenchMs(own.gpu),
		limit or "unknown", noise, #bases));
	for i, t in ipairs(order) do
		local split = (t.cpu and t.gpu) and format("; processor %.1f, graphics card %.1f", t.cpu, t.gpu) or "";
		local fps = format("%.0f to %.0f fps", 1000 / t.from, 1000 / t.to);
		if ( i <= BENCH_TOP or (i <= BENCH_LINES and t.clear) ) then
			BenchSay(format("  %d. %s, %s: |cffffffff%.1f ms|r (%s%s)%s", i, t.label, t.change, t.cost, fps, split, t.clear and "" or " |cff808080too small to be sure|r"));
		end
		local text;
		if ( t.clear ) then
			text = format("%s: %.1f ms a frame, %s%s.", t.change, t.cost, fps, split);
		else
			text = format("%s: too small to measure (under %.1f ms)%s.", t.change, t.margin, split);
		end
		if ( t.entry.scene and SCENE_NOTE[t.entry.scene] ) then
			text = text.." ("..SCENE_NOTE[t.entry.scene]..")";
		end
		benchResults[t.key] = { text = text };
		BenchLog(format("bench rank=%d cost_ms=%.2f cpu_ms=%s gpu_ms=%s sure=%s label=\"%s\" change=\"%s\" fps=%.1f->%.1f rounds=%s limit_after=\"%s\"", i, t.cost,
			BenchMs(t.cpu), BenchMs(t.gpu), t.clear and "yes" or "no", t.label, t.change, 1000 / t.from, 1000 / t.to, table.concat(t.rounds, "/"), t.after or "unknown"));
	end
	BenchSay(format("Differences under about %.1f ms mean nothing here. The costs overlap, so they do not add up.", noise / math.sqrt(range and 1 or run.rounds)));
	BenchSay("Point at a setting in Video Options to see its cost. All results: Logs\\Bench.log.");
	BenchLog("bench done");
end

local function BenchStartPhase (run)
	local w = run.phases[run.index];
	-- The setting switched off in the window before goes back first.
	BenchRestore(run);
	if ( w.side == "alt" or run.range ) then
		local t = w.test;
		run.restore = t.restore;
		putSaved = {};
		if ( run.range and w.side == "alt" ) then t.high(); else t.low(); end
	end
	run.elapsed, run.measured, run.seen = 0, 0, 0;
	run.samples = {};
	run.timing = false;
	local t = w.test or (run.phases[run.index + 1] or run.phases[run.index - 1]).test;
	benchText:SetText(format("Measuring costs: %s (%d%%)\nStand still and do not move the camera.  /zepbench stop to cancel",
		t.label, floor((run.index - 1) / #run.phases * 100)));
end

local function BenchEndPhase (run)
	local w = run.phases[run.index];
	BenchClock(false);
	sort(run.samples);
	local first, last, sum = floor(#run.samples * 0.2) + 1, ceil(#run.samples * 0.8), 0;
	for i = first, last do sum = sum + run.samples[i]; end
	w.frame = sum / (last - first + 1);
	local info = GetCVar("hdBenchClockInfo");
	if ( info ) then
		local frame, cpu, gpu = strmatch(info, "frame=([%d%.%-]+) cpu=([%d%.%-]+) gpu=([%d%.%-]+)");
		frame, cpu, gpu = tonumber(frame), tonumber(cpu), tonumber(gpu);
		if ( frame and frame > 0 ) then w.frame = frame; end
		if ( cpu and cpu >= 0 ) then w.cpu = cpu; end
		if ( gpu and gpu >= 0 ) then w.gpu = gpu; end
	end
end

bench:SetScript("OnUpdate", function (self, elapsed)
	local run = self.run;
	if ( not run ) then
		self:Hide();
		return;
	end
	if ( not run.timing ) then
		-- One long frame (terrain loading, the graphics device restarting) does not use up the settling time.
		run.elapsed = run.elapsed + min(elapsed, 0.25);
		run.seen = run.seen + 1;
		if ( run.elapsed > run.phases[run.index].settle and run.seen > BENCH_SKIP ) then
			run.timing = true;
			BenchClock(true);
		end
		return;
	end
	tinsert(run.samples, elapsed * 1000);
	run.measured = run.measured + elapsed;
	if ( run.measured < BENCH_MEASURE or #run.samples < BENCH_MIN ) then
		return;
	end
	BenchEndPhase(run);
	run.index = run.index + 1;
	if ( run.index > #run.phases ) then
		BenchFinish(run);
		return;
	end
	BenchStartPhase(run);
end);

bench:RegisterEvent("PLAYER_LEAVING_WORLD");
bench:SetScript("OnEvent", BenchCancel);

local function BenchStart (quick, range)
	if ( bench.run ) then
		return;
	end
	local tests, skipped = BenchCandidates(range);
	if ( #tests == 0 ) then
		BenchSay(BENCH_TAG.."nothing to measure.");
		return;
	end
	if ( VideoOptionsFrame:IsShown() ) then
		VideoOptionsFrame:Hide();
	end
	local rounds = quick and 1 or 2;
	local run = { phases = BenchPhases(tests, range, rounds), index = 1, rounds = rounds, range = range, maxFPS = GetCVar("maxFPS"), maxFPSBk = GetCVar("maxFPSBk") };
	SetCVar("maxFPS", "0");
	SetCVar("maxFPSBk", "0"); -- a window without focus is held at its background cap (the first user run read 29.7 fps flat)
	local seconds = 0;
	for _, w in ipairs(run.phases) do seconds = seconds + w.settle + BENCH_MEASURE + 0.15; end
	local count = #tests + (tests.last and 1 or 0);
	BenchSay(BENCH_TAG..format("%d settings, about %d seconds. Stand still where the frame rate is poor and do not touch the mouse.", count, ceil(seconds / 10) * 10));
	if ( GetCVar("gxVSync") == "1" ) then
		BenchSay("|cffff2020VSync is on:|r the frame rate cannot go above your screen's refresh, so costs below that are hidden. Turn VSync off (Display page, restart) for true figures.");
	end
	BenchLog(format("bench start mode=%s renderer=%s resolution=%s msaa=%s vsync=%s record_thread=%s zone=\"%s\" settings=%d windows=%d", range and "range" or (quick and "quick" or "own"),
		RendererName(), tostring(GetCVar("gxResolution")), tostring(GetCVar("gxMultisample")), tostring(GetCVar("gxVSync")), tostring(GetCVar("hdVkRecordThread")),
		tostring(GetRealZoneText()), count, #run.phases));
	for _, line in ipairs(skipped) do BenchLog("bench skipped "..line); end
	bench.run = run;
	benchText:Show();
	BenchStartPhase(run);
	bench:Show();
end

SLASH_ZEPBENCH1 = "/zepbench";
SlashCmdList.ZEPBENCH = function (msg)
	msg = strlower(strtrim(msg or ""));
	if ( msg == "stop" ) then
		BenchCancel();
	else
		BenchStart(msg == "quick", msg == "range");
	end
end

do
	local panel = ZepVideoPerformancePanel;
	local button = CreateFrame("Button", "ZepBenchButton", panel, "UIPanelButtonTemplate");
	button:SetWidth(170);
	button:SetHeight(22);
	button:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -16, INFO_HEIGHT + 16);
	button:SetText("Measure Costs");
	button:SetScript("OnClick", function ()
		if ( VideoOptionsFrameApply:IsEnabled() == 1 or VideoOptionsFrameApply:IsEnabled() == true ) then
			BenchSay(BENCH_TAG.."apply or cancel your changes first.");
			return;
		end
		BenchStart(false);
	end);
	local info = { text = "Measure Costs",
		info = "Finds what costs the most frames where you stand: switches each setting off for a moment and lists the dearest first. Stand still for about 4 minutes (/zepbench quick: about 2).",
		cost = "nothing afterwards: every setting goes back to its own value." };
	button:HookScript("OnEnter", function () ShowInfo(panel, info); end);
	button:HookScript("OnLeave", function () ShowStatus(panel); end);
end

-- [[ Zeppelin I-480: Record CPU Profile ]] --
-- One button for the client's sampling profiler (CVar hdCpuProfile): it records what the game's main thread is doing
-- for a minute (or until pressed again) and writes Logs\CpuProfile.log. No console command needed.
do
	local PROFILE_SECONDS = 60;
	local panel = ZepVideoPerformancePanel;
	local button = CreateFrame("Button", "ZepCpuProfileButton", panel, "UIPanelButtonTemplate");
	button:SetWidth(170);
	button:SetHeight(22);
	button:SetPoint("RIGHT", ZepBenchButton, "LEFT", -8, 0);
	button:SetText("Record CPU Profile");
	local timer = CreateFrame("Frame");
	timer:Hide();
	local left = 0;
	local function Stop (cancelled)
		timer:Hide();
		SetCVar("hdCpuProfile", "0");
		button:SetText("Record CPU Profile");
		DEFAULT_CHAT_FRAME:AddMessage("|cffffd100CPU Profile:|r "..(cancelled and "stopped early; " or "done; ").."written to Logs\\CpuProfile.log in the game folder.");
	end
	timer:SetScript("OnUpdate", function (self, elapsed)
		left = left - elapsed;
		if ( left <= 0 ) then
			Stop(false);
		else
			button:SetText(format("Recording... %d s", ceil(left)));
		end
	end);
	button:SetScript("OnClick", function ()
		if ( timer:IsShown() ) then
			Stop(true);
			return;
		end
		if ( GetCVar("hdCpuProfile") == nil ) then
			DEFAULT_CHAT_FRAME:AddMessage("|cffffd100CPU Profile:|r this client version has no profiler.");
			return;
		end
		SetCVar("hdCpuProfile", "1");
		left = PROFILE_SECONDS;
		timer:Show();
		DEFAULT_CHAT_FRAME:AddMessage(format("|cffffd100CPU Profile:|r recording for %d seconds. Close this window and play as usual where the frame rate is poor; press the button again to stop early.", PROFILE_SECONDS));
	end);
	local info = { text = "Record CPU Profile",
		info = "Records what the game's main thread spends its time on for 60 seconds (press again to stop early), then writes Logs\\CpuProfile.log. Keep playing while it records: it follows you after this window is closed. Send the file with the performance log.",
		cost = "almost nothing while recording, nothing afterwards." };
	button:HookScript("OnEnter", function () ShowInfo(panel, info); end);
	button:HookScript("OnLeave", function () ShowStatus(panel); end);
end

