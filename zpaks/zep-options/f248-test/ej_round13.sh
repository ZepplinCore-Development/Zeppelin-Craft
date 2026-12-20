#!/bin/bash
# ACF-248 round 13: zone art = our own screenshots; Zones tiers Azeroth (Eastern Kingdoms / Kalimdor headers) / Outland /
# Northrend; the grid scrolls (no pages); Stormwind folded into Elwynn; no explanation line under the zone map.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots15; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EI(a) for i,x in ipairs(ZepJournalData.instances) do if x.name==a then return i,x end end end"
$Z type "/run function EJ(a,b,t,d) local i,x=EI(a) if not b then return ZepJournal_Select(i,nil,t,d) end for j,e in ipairs(x.enc) do if ZepJournalData.encounters[e].name==b then ZepJournal_Select(i,j,t,d) end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Thousand Needles')" --pause 3
$Z shot $OUT/140-tn-zone-page.png
$Z type "/run EJ('Elwynn Forest')" --pause 3
$Z shot $OUT/141-elwynn-zone-page.png
$Z click 355 201
sleep 2
$Z shot $OUT/142-zones-azeroth-top.png
$Z type "/run local s=ZepJournalGridScroll s:SetVerticalScroll(s:GetVerticalScrollRange()*0.5)" --pause 1
$Z shot $OUT/143-zones-azeroth-mid.png
$Z type "/run local s=ZepJournalGridScroll s:SetVerticalScroll(s:GetVerticalScrollRange())" --pause 1
$Z shot $OUT/144-zones-azeroth-bottom.png
$Z click 518 221
sleep 1
$Z shot $OUT/145-zones-outland.png
$Z click 640 221
sleep 1
$Z shot $OUT/146-zones-northrend.png
$Z click 769 221
sleep 1
$Z shot $OUT/147-dungeons-wotlk.png
$Z click 396 221
sleep 1
$Z shot $OUT/148-dungeons-classic.png
