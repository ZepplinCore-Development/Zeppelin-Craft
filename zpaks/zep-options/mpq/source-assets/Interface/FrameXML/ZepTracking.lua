-- ACF-075 / ACI-520 multi-select minimap tracking (needs the x64 client's multi-select SetTracking).
-- SetTracking(id) toggles one entry, SetTracking() turns everything off. The menu stays open so
-- several entries can be ticked; it is rebuilt when the client reports a tracking change (spell
-- trackers switch on when their aura lands, a moment after the click).

MINIMAP_TRACKING_RARE = "Rare Creatures";

-- Tracking spells show their minimap icon (cells of Interface\Minimap\ZepTrackingIcons, 8x4 grid of
-- 32 px; cell numbers are fixed by the client, see `zep build tracking-icons`), so the menu
-- doubles as the legend. Town entries already use the same art on both.
local ZEP_ICONS = "Interface\\Minimap\\ZepTrackingIcons";
local ZEP_SPELL_CELLS = { [2383] = 0, [2580] = 1, [2481] = 2, [43308] = 3, [30645] = 4 };
local zepCellByName;

local function ZepTracking_Cell(name)
	if ( not zepCellByName ) then
		zepCellByName = {};
		for spellId, cell in pairs(ZEP_SPELL_CELLS) do
			local spellName = GetSpellInfo(spellId);
			if ( spellName ) then
				zepCellByName[spellName] = cell;
			end
		end
	end
	return zepCellByName[name];
end

local function ZepTracking_Toggle(self, id)
	SetTracking(id);
end

local function ZepTracking_None()
	SetTracking();
end

function MiniMapTrackingDropDown_Initialize()
	local anyActive;
	local count = GetNumTrackingTypes();
	for id = 1, count do
		local name, texture, active, category = GetTrackingInfo(id);
		local info = UIDropDownMenu_CreateInfo();
		info.text = name;
		info.checked = active;
		info.func = ZepTracking_Toggle;
		info.arg1 = id;
		info.icon = texture;
		info.keepShownOnClick = 1;
		local cell = ZepTracking_Cell(name);
		if ( cell ) then
			local col, row = cell % 8, floor(cell / 8);
			info.icon = ZEP_ICONS;
			info.tCoordLeft, info.tCoordRight, info.tCoordTop, info.tCoordBottom = col / 8, (col + 1) / 8, row / 4, (row + 1) / 4;
		elseif ( category == "spell" ) then
			info.tCoordLeft, info.tCoordRight, info.tCoordTop, info.tCoordBottom = 0.0625, 0.9, 0.0625, 0.9;
		else
			info.tCoordLeft, info.tCoordRight, info.tCoordTop, info.tCoordBottom = 0, 1, 0, 1;
		end
		UIDropDownMenu_AddButton(info);
		if ( active ) then
			anyActive = 1;
		end
	end

	local info = UIDropDownMenu_CreateInfo();
	info.text = NONE;
	info.checked = not anyActive;
	info.func = ZepTracking_None;
	UIDropDownMenu_AddButton(info);
end

-- The stock frame captured the old initializer at OnLoad; point it at this one (ElvUI opens
-- the same MiniMapTrackingDropDown).
if ( MiniMapTrackingDropDown ) then
	UIDropDownMenu_Initialize(MiniMapTrackingDropDown, MiniMapTrackingDropDown_Initialize, "MENU");
end

-- Re-tick the open menu in place when tracking changes (spell trackers switch on when their
-- aura lands, after the click).
local function ZepTracking_SetCheck(button, checked)
	button.checked = checked;
	if ( checked ) then
		_G[button:GetName().."Check"]:Show();
		_G[button:GetName().."UnCheck"]:Hide();
	else
		_G[button:GetName().."Check"]:Hide();
		_G[button:GetName().."UnCheck"]:Show();
	end
end

local ZepTrackingFrame = CreateFrame("Frame");
ZepTrackingFrame:RegisterEvent("MINIMAP_UPDATE_TRACKING");
ZepTrackingFrame:SetScript("OnEvent", function()
	if ( not MiniMapTrackingDropDown or UIDROPDOWNMENU_OPEN_MENU ~= MiniMapTrackingDropDown or not DropDownList1:IsShown() ) then
		return;
	end
	local anyActive;
	for i = 1, DropDownList1.numButtons or 0 do
		local button = _G["DropDownList1Button"..i];
		if ( button.func == ZepTracking_Toggle ) then
			local _, _, active = GetTrackingInfo(button.arg1);
			ZepTracking_SetCheck(button, active and true or false);
			anyActive = anyActive or active;
		elseif ( button.func == ZepTracking_None ) then
			ZepTracking_SetCheck(button, not anyActive);
		end
	end
end);
