local E, L, V, P, G = unpack(ElvUI)

P.addOnSkins = {
	skadaTemplate = "Default",
	skadaTemplateGloss = false,
	skadaTitleTemplate = "Default",
	skadaTitleTemplateGloss = true,

	recountTemplate = "Transparent",
	recountTemplateGloss = false,
	recountTitleTemplate = "Default",
	recountTitleTemplateGloss = true,

	omenTemplate = "Transparent",
	omenTemplateGloss = false,
	omenTitleTemplate = "Default",
	omenTitleTemplateGloss = true,

	dbmBarHeight = 22,
	dbmFont = "PT Sans Narrow",
	dbmFontSize = 12,
	dbmFontOutline = "OUTLINE",
	dbmTemplate = "Default",
	DBMSkinHalf = false,

	weakAuraAuraBar = true,
	weakAuraIconCooldown = true,

	chatBarSize = 16,
	chatBarSpacing = 1,
	chatBarTextPoint = "CENTER",
	chatBarTextXOffset = -1,
	chatBarTextYOffset = 0,

	bigwigsBarHeight = 14,
	bigwigsFontSize = 10,
	bigwigsFontOutline = "NONE",

	-- Zeppelin (ACI-197): Details is embedded in the right chat panel by default, as a
	-- "Details" tab beside the Loot / Trade tab (ChatFrame3, set up by E:AutoInstall).
	embed = {
		embedType = "SINGLE",
		leftWindow = "Details",
		rightWindow = "Recount",
		rightChatPanel = true,
		leftWindowWidth = 203,
		belowTopTab = true,
		hideChat = "ChatFrame3",
	}
}