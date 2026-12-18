#!/bin/bash
# ACF-248 round 7: Deadmines abilities from what our bosses cast (boss_spells: SmartAI + C++ + auras), timing lines,
# spell tooltips on the icons, Miner Johnson only on Heroic/Mythic, per-difficulty ability filter, Black Temple icons.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots9; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EJ(a,b,t,d) local D=ZepJournalData for i,x in ipairs(D.instances) do if x.name==a then for j,e in ipairs(x.enc) do if D.encounters[e].name==b then ZepJournal_Select(i,j,t,d) return end end end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Deadmines','Mr. Smite','abilities',0)" --pause 3
$Z shot $OUT/80-smite-abilities.png
$Z type "/run EJ('Deadmines','Edwin VanCleef','abilities',0)" --pause 3
$Z shot $OUT/81-vancleef-abilities.png
$Z type "/run EJ('Deadmines','Captain Greenskin','abilities',0)" --pause 3
$Z shot $OUT/82-greenskin-normal-johnson-dim.png
$Z type "/run EJ('Deadmines','Miner Johnson','abilities',1)" --pause 3
$Z shot $OUT/83-johnson-heroic.png
# per-difficulty filter: mark Cookie's Acid Splash as heroic-only in memory, compare Normal and Heroic
$Z type "/run for _,e in ipairs(ZepJournalData.encounters) do if e.name=='Cookie' then for _,s in ipairs(e.sections) do if s[3]=='Acid Splash' then s[8]={1} end end end end"
$Z type "/run EJ('Deadmines','Cookie','abilities',0)" --pause 2
$Z shot $OUT/84-cookie-normal-no-acid.png
$Z type "/run EJ('Deadmines','Cookie','abilities',1)" --pause 2
$Z shot $OUT/85-cookie-heroic-acid.png
$Z type "/run EJ('Black Temple','Illidan Stormrage','abilities')" --pause 3
$Z shot $OUT/86-bt-icons.png
