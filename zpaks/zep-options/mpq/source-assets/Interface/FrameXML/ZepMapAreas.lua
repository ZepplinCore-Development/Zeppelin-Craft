-- ACI-759: quest areas on the world map keep working for the whole session.
-- The client draws the areas of at most 4 quests at a time (CGQuestPOIFrame::m_groups) and ignores a
-- 5th. Stock WorldMapFrame_UpdateQuests gives the quest rows their new quests before it clears the old
-- ones, so the selected quest's slot is never freed when the map turns to another zone or the quest is
-- handed in. After four of those no quest shows its area any more, only its numbered button, until /reload.
-- Here every drawn quest is remembered and freed as soon as another one is drawn or the map closes.

local drawn = {};

local function Release(keep)
	for questId in pairs(drawn) do
		if ( questId ~= keep and questId ~= WORLDMAP_SETTINGS.selectedQuestId ) then
			drawn[questId] = nil;
			WorldMapBlobFrame:DrawQuestBlob(questId, false);
		end
	end
end

hooksecurefunc(WorldMapBlobFrame, "DrawQuestBlob", function(self, questId, show)
	if ( not questId or questId == 0 ) then
		return;
	end
	if ( show ) then
		drawn[questId] = true;
		Release(questId);	-- the selected quest stays while another row is hovered
	else
		drawn[questId] = nil;
	end
end);

-- Opening the map selects and draws again (WORLD_MAP_UPDATE), so nothing has to stay while it is closed.
-- That also keeps a slot from pointing at a quest that left the log in the meantime.
WorldMapFrame:HookScript("OnHide", function()
	for questId in pairs(drawn) do
		drawn[questId] = nil;
		WorldMapBlobFrame:DrawQuestBlob(questId, false);
	end
end);
