local E, L, V, P, G = unpack(ElvUI)
local module = E:NewModule("Enhanced_CharacterFrame", "AceHook-3.0", "AceEvent-3.0")

-- ACF-251: the wide character frame itself is built into the client (zep-options FrameXML ZepCharacterPanel.lua) and on
-- for everyone. What is left here is the optional background art behind the models.

local lower = string.lower

function module:UpdateCharacterModelFrame()
	if not module.Initialized then return end

	if E.db.enhanced.character.characterBackground then
		if not CharacterModelFrame.backdrop then
			CharacterModelFrame:CreateBackdrop()
			CharacterModelFrame.backdrop:SetAllPoints(CharacterModelFrame)

			CharacterModelFrame.textureTopLeft = CharacterModelFrame:CreateTexture("$parentTextureTopLeft", "BACKGROUND")
			CharacterModelFrame.textureTopLeft:Point("TOPLEFT", 1, -1)
			CharacterModelFrame.textureTopLeft:Size(216, 246)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 256, 256, 216, 248, 40, 8
			CharacterModelFrame.textureTopLeft:SetTexCoord(0.15625, 1, 0.03125, 1)

			CharacterModelFrame.textureTopRight = CharacterModelFrame:CreateTexture("$parentTextureTopRight", "BACKGROUND")
			CharacterModelFrame.textureTopRight:Point("TOPLEFT", CharacterModelFrame.textureTopLeft, "TOPRIGHT")
			CharacterModelFrame.textureTopRight:Size(19, 246)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 64, 256, 19, 248, 0, 8
			CharacterModelFrame.textureTopRight:SetTexCoord(0, 0.296875, 0.03125, 1)

			CharacterModelFrame.textureBotLeft = CharacterModelFrame:CreateTexture("$parentTextureBotLeft", "BACKGROUND")
			CharacterModelFrame.textureBotLeft:Point("TOPLEFT", CharacterModelFrame.textureTopLeft, "BOTTOMLEFT")
			CharacterModelFrame.textureBotLeft:Size(216, 76)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 256, 128, 216, 76, 40, 0
			CharacterModelFrame.textureBotLeft:SetTexCoord(0.15625, 1, 0, 0.59375)

			CharacterModelFrame.textureBotRight = CharacterModelFrame:CreateTexture("$parentTextureBotRight", "BACKGROUND")
			CharacterModelFrame.textureBotRight:Point("TOPLEFT", CharacterModelFrame.textureTopLeft, "BOTTOMRIGHT")
			CharacterModelFrame.textureBotRight:Size(19, 76)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 64, 128, 19, 76, 0, 0
			CharacterModelFrame.textureBotRight:SetTexCoord(0, 0.296875, 0, 0.59375)

			CharacterModelFrame.backgroundOverlay = CharacterModelFrame:CreateTexture("$parentBackgroundOverlay", "BORDER")
			CharacterModelFrame.backgroundOverlay:SetInside(CharacterModelFrame.backdrop)
			CharacterModelFrame.backgroundOverlay:SetTexture(0, 0, 0)
		else
			CharacterModelFrame.backdrop:Show()
		end

		local desaturate = E.db.enhanced.character.desaturateCharacter and true or false
		local raceEng = lower(E.myrace)

		CharacterModelFrame.textureTopLeft:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_1.blp")
		CharacterModelFrame.textureTopLeft:SetDesaturated(desaturate)
		CharacterModelFrame.textureTopLeft:Show()

		CharacterModelFrame.textureTopRight:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_2.blp")
		CharacterModelFrame.textureTopRight:SetDesaturated(desaturate)
		CharacterModelFrame.textureTopRight:Show()

		CharacterModelFrame.textureBotLeft:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_3.blp")
		CharacterModelFrame.textureBotLeft:SetDesaturated(desaturate)
		CharacterModelFrame.textureBotLeft:Show()

		CharacterModelFrame.textureBotRight:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_4.blp")
		CharacterModelFrame.textureBotRight:SetDesaturated(desaturate)
		CharacterModelFrame.textureBotRight:Show()

		CharacterModelFrame.backgroundOverlay:Show()

		if raceEng == "scourge" then
			CharacterModelFrame.backgroundOverlay:SetAlpha(0.2)
		elseif raceEng == "bloodelf" or raceEng == "nightelf" then
			CharacterModelFrame.backgroundOverlay:SetAlpha(0.7)
		elseif raceEng == "troll" or raceEng == "orc" then
			CharacterModelFrame.backgroundOverlay:SetAlpha(0.5)
		else
			CharacterModelFrame.backgroundOverlay:SetAlpha(0.6)
		end
	elseif CharacterModelFrame.textureTopLeft then
		CharacterModelFrame.backdrop:Hide()
		CharacterModelFrame.textureTopLeft:Hide()
		CharacterModelFrame.textureTopRight:Hide()
		CharacterModelFrame.textureBotLeft:Hide()
		CharacterModelFrame.textureBotRight:Hide()
		CharacterModelFrame.backgroundOverlay:Hide()
	end
end

function module:UpdateInspectModelFrame()
	if not module.Initialized or not InspectModelFrame then return end

	if E.db.enhanced.character.inspectBackground then
		if not InspectModelFrame.backdrop then
			InspectModelFrame:CreateBackdrop("Default")
			InspectModelFrame.backdrop:SetAllPoints(InspectModelFrame)

			InspectModelFrame.textureTopLeft = InspectModelFrame:CreateTexture("$parentTextureTopLeft", "BACKGROUND")
			InspectModelFrame.textureTopLeft:Point("TOPLEFT", 1, -1)
			InspectModelFrame.textureTopLeft:Size(216, 246)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 256, 256, 216, 248, 40, 8
			InspectModelFrame.textureTopLeft:SetTexCoord(0.15625, 1, 0.03125, 1)

			InspectModelFrame.textureTopRight = InspectModelFrame:CreateTexture("$parentTextureTopRight", "BACKGROUND")
			InspectModelFrame.textureTopRight:Point("TOPLEFT", InspectModelFrame.textureTopLeft, "TOPRIGHT")
			InspectModelFrame.textureTopRight:Size(19, 246)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 64, 256, 19, 248, 0, 8
			InspectModelFrame.textureTopRight:SetTexCoord(0, 0.296875, 0.03125, 1)

			InspectModelFrame.textureBotLeft = InspectModelFrame:CreateTexture("$parentTextureBotLeft", "BACKGROUND")
			InspectModelFrame.textureBotLeft:Point("TOPLEFT", InspectModelFrame.textureTopLeft, "BOTTOMLEFT")
			InspectModelFrame.textureBotLeft:Size(216, 76)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 256, 128, 216, 76, 40, 0
			InspectModelFrame.textureBotLeft:SetTexCoord(0.15625, 1, 0, 0.59375)

			InspectModelFrame.textureBotRight = InspectModelFrame:CreateTexture("$parentTextureBotRight", "BACKGROUND")
			InspectModelFrame.textureBotRight:Point("TOPLEFT", InspectModelFrame.textureTopLeft, "BOTTOMRIGHT")
			InspectModelFrame.textureBotRight:Size(19, 76)
			-- texWidth, texHeight, cropWidth, cropHeight, offsetX, offsetY = 64, 128, 19, 76, 0, 0
			InspectModelFrame.textureBotRight:SetTexCoord(0, 0.296875, 0, 0.59375)

			InspectModelFrame.backgroundOverlay = InspectModelFrame:CreateTexture("$parentBackgroundOverlay", "BORDER")
			InspectModelFrame.backgroundOverlay:SetInside(InspectModelFrame.backdrop)
			InspectModelFrame.backgroundOverlay:SetTexture(0, 0, 0)
		else
			InspectModelFrame.backdrop:Show()
		end

		local _, raceEng = UnitRace(InspectFrame.unit)
		raceEng = lower(raceEng)
		local desaturate = E.db.enhanced.character.desaturateInspect and true or false

		InspectModelFrame.textureTopLeft:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_1.blp")
		InspectModelFrame.textureTopLeft:SetDesaturated(desaturate)
		InspectModelFrame.textureTopLeft:Show()

		InspectModelFrame.textureTopRight:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_2.blp")
		InspectModelFrame.textureTopRight:SetDesaturated(desaturate)
		InspectModelFrame.textureTopRight:Show()

		InspectModelFrame.textureBotLeft:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_3.blp")
		InspectModelFrame.textureBotLeft:SetDesaturated(desaturate)
		InspectModelFrame.textureBotLeft:Show()

		InspectModelFrame.textureBotRight:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\"..raceEng.."_4.blp")
		InspectModelFrame.textureBotRight:SetDesaturated(desaturate)
		InspectModelFrame.textureBotRight:Show()

		InspectModelFrame.backgroundOverlay:Show()

		if raceEng == "scourge" then
			InspectModelFrame.backgroundOverlay:SetAlpha(0.2)
		elseif raceEng == "bloodelf" or raceEng == "nightelf" then
			InspectModelFrame.backgroundOverlay:SetAlpha(0.7)
		elseif raceEng == "troll" or raceEng == "orc" then
			InspectModelFrame.backgroundOverlay:SetAlpha(0.5)
		else
			InspectModelFrame.backgroundOverlay:SetAlpha(0.6)
		end
	elseif InspectModelFrame.textureTopLeft then
		InspectModelFrame.backdrop:Hide()
		InspectModelFrame.textureTopLeft:Hide()
		InspectModelFrame.textureTopRight:Hide()
		InspectModelFrame.textureBotLeft:Hide()
		InspectModelFrame.textureBotRight:Hide()
		InspectModelFrame.backgroundOverlay:Hide()
	end
end

function module:UpdatePetModelFrame()
	if not module.Initialized then return end

	if E.db.enhanced.character.petBackground then
		if not PetModelFrame.backdrop then
			PetModelFrame:CreateBackdrop("Default")
			PetModelFrame.backdrop:SetAllPoints(PetModelFrame)

			PetModelFrame.petPaperDollPetModelBg = PetModelFrame:CreateTexture("$parentPetPaperDollPetModelBg", "BACKGROUND")
			PetModelFrame.petPaperDollPetModelBg:SetInside(PetModelFrame.backdrop)
			PetModelFrame.petPaperDollPetModelBg:SetTexCoord(0.00390625, 0.623046875, 0.00390625, 0.689453125)

			PetModelFrame.backgroundOverlay = PetModelFrame:CreateTexture("$parentBackgroundOverlay", "BORDER")
			PetModelFrame.backgroundOverlay:SetInside(PetModelFrame.backdrop)
			PetModelFrame.backgroundOverlay:SetTexture(0, 0, 0)
		else
			PetModelFrame.backdrop:Show()
		end

		if E.myclass == "HUNTER" then
			PetModelFrame.petPaperDollPetModelBg:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\petHunter.blp")
			PetModelFrame.backgroundOverlay:SetAlpha(0.4)
		elseif E.myclass == "WARLOCK" then
			PetModelFrame.petPaperDollPetModelBg:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\petWarlock.blp")
			PetModelFrame.backgroundOverlay:SetAlpha(0.2)
		elseif E.myclass == "DEATHKNIGHT" then
			PetModelFrame.petPaperDollPetModelBg:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\petDeathKnight.blp")
			PetModelFrame.backgroundOverlay:SetAlpha(0.1)
		else
			PetModelFrame.petPaperDollPetModelBg:Hide()
		end

		PetModelFrame.petPaperDollPetModelBg:SetDesaturated(E.db.enhanced.character.desaturatePet and true or false)

		PetModelFrame.petPaperDollPetModelBg:Show()
		PetModelFrame.backgroundOverlay:Show()
	elseif PetModelFrame.petPaperDollPetModelBg then
		PetModelFrame.backdrop:Hide()
		PetModelFrame.petPaperDollPetModelBg:Hide()
		PetModelFrame.backgroundOverlay:Hide()
	end
end

function module:UpdateCompanionModelFrame()
	if not module.Initialized then return end

	if E.db.enhanced.character.companionBackground then
		if not CompanionModelFrame.backdrop then
			CompanionModelFrame:CreateBackdrop("Default")
			CompanionModelFrame.backdrop:SetAllPoints(CompanionModelFrame)

			CompanionModelFrame.backgroundTex = CompanionModelFrame:CreateTexture("$parentBackgroundTex", "BACKGROUND")
			CompanionModelFrame.backgroundTex:SetTexture("Interface\\AddOns\\ElvUI_Enhanced\\Media\\Textures\\backgrounds\\MountJournal-BG")
			CompanionModelFrame.backgroundTex:SetInside(CompanionModelFrame.backdrop)
			CompanionModelFrame.backgroundTex:SetTexCoord(0.00390625, 0.783203125, 0.0078125, 0.984375)

			CompanionModelFrame.backgroundOverlay = CompanionModelFrame:CreateTexture("$parentBackgroundOverlay", "BORDER")
			CompanionModelFrame.backgroundOverlay:SetInside(CompanionModelFrame.backdrop)
			CompanionModelFrame.backgroundOverlay:SetTexture(0, 0, 0)
			CompanionModelFrame.backgroundOverlay:SetAlpha(0.3)
		else
			CompanionModelFrame.backdrop:Show()
		end

		CompanionModelFrame.backgroundTex:SetDesaturated(E.db.enhanced.character.desaturateCompanion and true or false)

		CompanionModelFrame.backgroundTex:Show()
		CompanionModelFrame.backgroundOverlay:Show()
	elseif CompanionModelFrame.backgroundTex then
		CompanionModelFrame.backdrop:Hide()
		CompanionModelFrame.backgroundTex:Hide()
		CompanionModelFrame.backgroundOverlay:Hide()
	end
end

function module:Initialize()
	self.Initialized = true

	self:UpdateCharacterModelFrame()
	self:UpdatePetModelFrame()
	self:UpdateCompanionModelFrame()

	self:RegisterEvent("ADDON_LOADED", function(event, addon)
		if addon == "Blizzard_InspectUI" then
			module:UnregisterEvent(event)
			module:SecureHook("InspectFrame_UpdateTalentTab", "UpdateInspectModelFrame")
		end
	end)
end

local function InitializeCallback()
	module:Initialize()
end

E:RegisterModule(module:GetName(), InitializeCallback)