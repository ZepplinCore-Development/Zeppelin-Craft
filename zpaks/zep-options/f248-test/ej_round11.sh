#!/bin/bash
# ACF-248 round 11: zone art = whole zone map shrunk (header + Zones grid); dungeon art unchanged.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots13; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EI(a) for i,x in ipairs(ZepJournalData.instances) do if x.name==a then return i,x end end end"
$Z type "/run function EJ(a,b,t,d) local i,x=EI(a) if not b then return ZepJournal_Select(i,nil,t,d) end for j,e in ipairs(x.enc) do if ZepJournalData.encounters[e].name==b then ZepJournal_Select(i,j,t,d) end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Thousand Needles')" --pause 3
$Z shot $OUT/120-tn-header.png
$Z type "/run EJ('Westfall','Foe Reaper 4000','abilities')" --pause 3
$Z shot $OUT/121-westfall-header.png
$Z click 355 201
sleep 2
$Z shot $OUT/122-zones-grid.png
$Z type "/run EJ('The Deadmines')" --pause 3
$Z shot $OUT/123-deadmines-header.png
$Z click 355 201
sleep 2
$Z shot $OUT/124-dungeons-grid.png
