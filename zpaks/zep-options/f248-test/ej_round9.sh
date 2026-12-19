#!/bin/bash
# ACF-248 round 9: Zones - home grid, zone map with spawn pins, rare page (own pins, abilities, model), loot,
# world boss pin, pin tooltip, J outside an instance opens the current zone.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots11; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EI(a) for i,x in ipairs(ZepJournalData.instances) do if x.name==a then return i,x end end end"
$Z type "/run function EJ(a,b,t,d) local i,x=EI(a) if not b then return ZepJournal_Select(i,nil,t,d) end for j,e in ipairs(x.enc) do if ZepJournalData.encounters[e].name==b then ZepJournal_Select(i,j,t,d) end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Thousand Needles')" --pause 3
$Z shot $OUT/100-tn-zone-page.png
$Z type "/run EJ('Thousand Needles','Grakhoof the Bloodmane','abilities')" --pause 3
$Z shot $OUT/101-grakhoof-abilities.png
$Z type "/run EJ('Thousand Needles','Grakhoof the Bloodmane','loot')" --pause 3
$Z shot $OUT/102-grakhoof-loot.png
$Z type "/run EJ('Blasted Lands')" --pause 3
$Z shot $OUT/103-blasted-lands-kazzak.png
$Z type "/run EJ('Nagrand')" --pause 3
$Z shot $OUT/104-nagrand.png
# crowded map: small dots; hover a list name -> its pins numbered, the rest faded
$Z type "/run EJ('Blasted Lands')" --pause 3
$Z shot $OUT/105-blasted-crowded.png
$Z click 410 388 --move
sleep 1
$Z shot $OUT/106-blasted-hover-grunter.png
# a pin tooltip on Thousand Needles
$Z type "/run EJ('Thousand Needles')" --pause 3
$Z click 645 342 --move
sleep 1
$Z shot $OUT/107-tn-pin-tooltip.png
