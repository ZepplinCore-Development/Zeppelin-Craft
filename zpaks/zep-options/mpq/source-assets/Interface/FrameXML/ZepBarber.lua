-- ACI-458: the Posture row (Upright / Hunched) of the barber shop window, for characters whose race and sex can choose
-- a body (orc males; `model` lines of Zeppelin\CharCustomizations.txt). It needs client patch 0213: ZepBarberPosture()
-- returns posture, count, isCurrent, or nothing when the character has no such choice. The change is free.

if ( not ZepBarberPosture ) then
	return;		-- older client: the window stays as stock
end

local NAMES = { "Upright", "Hunched" };		-- the same words as at character create (GlueStrings ZEP_POSTURE_*)

local function Step(backward)
	ZepBarberNextPosture(backward);
	PlaySound("UChatScrollButton");
	BarberShop_UpdateCost();
	BarberShop_UpdateBanner(NAMES[ZepBarberPosture()]);
end

-- Stock greys Okay and Reset out while its own rows are unchanged; it runs after every click and on every event.
local function UpdateCost()
	local posture, _, isCurrent = ZepBarberPosture();
	if ( not posture ) then
		return;
	end
	BarberShop_SetLabelColor(BarberShopFrameSelector5Category, isCurrent);
	if ( not isCurrent ) then
		BarberShopFrameOkayButton:Enable();
		BarberShopFrameResetButton:Enable();
	end
end

-- The row goes under the last stock row, with the spacing stock uses for its four-row (tauren skin colour) window.
local function OnShow()
	local row = BarberShopFrameSelector5;
	if ( not ZepBarberPosture() ) then
		row:Hide();
		return;
	end
	local last = BarberShopFrameSelector4:IsShown() and BarberShopFrameSelector4 or BarberShopFrameSelector3;
	BarberShopFrameSelector2:SetPoint("TOPLEFT", BarberShopFrameSelector1, "BOTTOMLEFT", 0, 3);
	BarberShopFrameSelector3:SetPoint("TOPLEFT", BarberShopFrameSelector2, "BOTTOMLEFT", 0, 3);
	row:ClearAllPoints();
	row:SetPoint("TOPLEFT", last, "BOTTOMLEFT", 0, 3);
	row:Show();
	BarberShopFrameMoneyFrame:SetPoint("TOP", row, "BOTTOM", 7, -7);
	BarberShopFrameOkayButton:SetPoint("RIGHT", row, "BOTTOM", -2, -36);
end

-- Blizzard_BarbershopUI loads on demand, at the first visit to a chair. The row is made at once, so ElvUI can skin it.
local loader = CreateFrame("Frame");
loader:RegisterEvent("ADDON_LOADED");
loader:SetScript("OnEvent", function(self, event, addon)
	if ( string.lower(addon) ~= "blizzard_barbershopui" ) then
		return;
	end
	self:UnregisterEvent("ADDON_LOADED");
	local row = CreateFrame("Frame", "BarberShopFrameSelector5", BarberShopFrame, "BarberShopSelectorTemplate");
	row:SetID(5);
	row:Hide();
	BarberShopFrameSelector5Category:SetText("Posture");
	BarberShopFrameSelector5Prev:SetScript("OnClick", function() Step(1); end);
	BarberShopFrameSelector5Next:SetScript("OnClick", function() Step(); end);
	BarberShopFrame:HookScript("OnShow", OnShow);
	hooksecurefunc("BarberShop_UpdateCost", UpdateCost);
end);
