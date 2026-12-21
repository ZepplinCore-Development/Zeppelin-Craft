-- Zeppelin F-232 (user, 2026-12-21): what the Video Options files need that differs between the login screen and the
-- game. Loaded first by BOTH Interface\FrameXML\ZepFrameXML.toc and Interface\GlueXML\ZepGlueXML.toc, followed by
-- the same ZepHDOptions.lua and ZepLootBeamOptions.lua: the login screen shows the game's own pages, so the two can
-- never drift. (The x64 client reads a TOC line starting with Interface\ as a full path.) Never copy an options file
-- into GlueXML. The client registers the settings before the login screen loads (HD::RegisterStartupCVars).
local C = {};
ZepOptionsCompat = C;
C.IN_GLUE = (GlueParent ~= nil);
-- The game's GetCVar / GetCVarDefault return nil for a name that does not exist; the login screen's raise
-- "Couldn't find CVar named". The options files test for nil, so at the login screen these return nil too.
C.GetCVar, C.GetCVarDefault = GetCVar, GetCVarDefault;
if ( C.IN_GLUE ) then
	local getCVar, getCVarDefault = GetCVar, GetCVarDefault;
	C.GetCVar = function (name) local ok, value = pcall(getCVar, name); if ( ok ) then return value; end end
	C.GetCVarDefault = function (name) local ok, value = pcall(getCVarDefault, name); if ( ok ) then return value; end end
end
-- The event the stock panels set themselves up on (BlizzardOptionsPanel_OnEvent).
C.SETUP_EVENT = C.IN_GLUE and "SET_GLUE_SCREEN" or "PLAYER_ENTERING_WORLD";
C.FONT = C.IN_GLUE and {
	NormalLarge = "OptionsFontLarge", Normal = "GlueFontNormalSmall",
	HighlightSmall = "OptionsFontHighlightSmall", DisableSmall = "GlueFontDisableSmall",
} or {
	NormalLarge = "GameFontNormalLarge", Normal = "GameFontNormal",
	HighlightSmall = "GameFontHighlightSmall", DisableSmall = "GameFontDisableSmall",
};
C.TOOLTIP = C.IN_GLUE and OptionsTooltip or GameTooltip;
C.SetSelectedID = C.IN_GLUE and GlueDropDownMenu_SetSelectedID or UIDropDownMenu_SetSelectedID;
C.LOGOUT_REQUIREMENT = OPTION_LOGOUT_REQUIREMENT or "Takes effect when you enter the world.";
local function CheckButtonColour (check, colour)
	local text = _G[check:GetName().."Text"];
	if ( text ) then text:SetTextColor(colour.r, colour.g, colour.b); end
end
C.CheckButton_Enable = BlizzardOptionsPanel_CheckButton_Enable or function (check)
	check:Enable(); CheckButtonColour(check, HIGHLIGHT_FONT_COLOR);
end
C.CheckButton_Disable = BlizzardOptionsPanel_CheckButton_Disable or function (check)
	check:Disable(); CheckButtonColour(check, GRAY_FONT_COLOR);
end
