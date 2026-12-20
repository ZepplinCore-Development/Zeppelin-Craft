#!/bin/bash
# ACF-248 round 12: zone art = retail Adventure Board zone cards (grid pages per tier + zone header); dungeon art unchanged.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots14; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EI(a) for i,x in ipairs(ZepJournalData.instances) do if x.name==a then return i,x end end end"
$Z type "/run function EJ(a,b,t,d) local i,x=EI(a) if not b then return ZepJournal_Select(i,nil,t,d) end for j,e in ipairs(x.enc) do if ZepJournalData.encounters[e].name==b then ZepJournal_Select(i,j,t,d) end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Thousand Needles')" --pause 3
$Z shot $OUT/130-tn-header.png
$Z click 355 201
sleep 2
$Z shot $OUT/131-zones-classic-p1.png
$Z click 676 579
sleep 1
$Z shot $OUT/132-zones-classic-p2.png
$Z click 676 579
sleep 1
$Z shot $OUT/133-zones-classic-p3.png
$Z click 518 221
sleep 1
$Z shot $OUT/134-zones-bc.png
$Z click 640 221
sleep 1
$Z shot $OUT/135-zones-wotlk.png
$Z click 769 221
sleep 1
$Z shot $OUT/136-dungeons-wotlk.png
