-- ACF-192: what a block stops, for the character sheet. Here a block takes a percentage off the hit and block value
-- raises that percentage, so the stock line "Your block stops N damage" is wrong.
-- ZepBlockData.lua is generated at every PATCH-A parse-build from worldserver.conf (Block.*) and
-- acore_world.zep_block_value_per_pct; with Block.PercentMode off the stock text stays.
-- ZepBlock_GetTooltip() is also used by the ElvUI_Enhanced character frame, so both sheets say the same.

function ZepBlock_GetTooltip()
	local data = ZepBlockData;
	if ( not data or data.percentMode ~= 1 ) then
		return nil;
	end
	local blockValue = GetShieldBlock();
	local perPct = data.perPct[UnitLevel("player")];
	if ( not perPct or perPct < 1 ) then
		perPct = 1;		-- same lower limit as the server
	end
	local reduction = min(data.baseDR + blockValue / perPct, data.capDR);
	return HIGHLIGHT_FONT_COLOR_CODE..format("Blocked hits take %.1f%% less damage (%.1f%% on a critical block).", reduction, reduction * data.critMult)..FONT_COLOR_CODE_CLOSE
		.."\n"..format("Block Value: %d", blockValue)
		.."\n"..format("Block Rating: %d (+%.2f%% block chance)", GetCombatRating(CR_BLOCK), GetCombatRatingBonus(CR_BLOCK));
end

hooksecurefunc("PaperDollFrame_SetBlock", function(statFrame)
	statFrame.tooltip2 = ZepBlock_GetTooltip() or statFrame.tooltip2;
end);
