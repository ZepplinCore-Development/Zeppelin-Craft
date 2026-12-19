#!/bin/bash
# ACF-248 round 10: zone page = one numbered marker per rare + numbered legend in the list; a rare's page = its camps
# and its patrol route; Zones grid + zone header carry the "Explore <zone>" achievement icon.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots12; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EI(a) for i,x in ipairs(ZepJournalData.instances) do if x.name==a then return i,x end end end"
$Z type "/run function EJ(a,b,t,d) local i,x=EI(a) if not b then return ZepJournal_Select(i,nil,t,d) end for j,e in ipairs(x.enc) do if ZepJournalData.encounters[e].name==b then ZepJournal_Select(i,j,t,d) end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Thousand Needles')" --pause 3
$Z shot $OUT/110-tn-markers-legend.png
$Z type "/run EJ('Thousand Needles','Heartrazor','abilities')" --pause 3
$Z shot $OUT/111-heartrazor-path.png
$Z type "/run EJ('The Barrens')" --pause 3
$Z shot $OUT/112-barrens-markers.png
$Z type "/run EJ('The Barrens','Takk the Leaper','abilities')" --pause 3
$Z shot $OUT/113-takk-path.png
$Z type "/run EJ('Blasted Lands')" --pause 3
$Z shot $OUT/114-blasted-markers.png
$Z type "/run EJ('Blasted Lands','Grunter','abilities')" --pause 3
$Z shot $OUT/115-grunter-camps.png
$Z type "/run EJ('Westfall','Foe Reaper 4000','abilities')" --pause 3
$Z shot $OUT/116-foe-reaper-camps.png
$Z type "/run EJ('Elwynn Forest','Mother Fang','abilities')" --pause 3
$Z shot $OUT/117-mother-fang-path.png
