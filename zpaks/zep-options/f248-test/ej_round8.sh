#!/bin/bash
# ACF-248 round 8: BRD + Utgarde Keep abilities from what our bosses cast (old-style timers, BossAI lambdas, IsHeroic
# events, council headers, spell-as-event helpers), heroic-only filter, spelldifficulty variant on the icon tooltip.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots10; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run function EJ(a,b,t,d) local D=ZepJournalData for i,x in ipairs(D.instances) do if x.name==a then for j,e in ipairs(x.enc) do if D.encounters[e].name==b then ZepJournal_Select(i,j,t,d) return end end end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Blackrock Depths','High Interrogator Gerstahn','abilities',0)" --pause 3
$Z shot $OUT/90-gerstahn.png
$Z type "/run EJ('Blackrock Depths','The Seven','abilities',0)" --pause 3
$Z shot $OUT/91-the-seven.png
$Z type "/run EJ('Blackrock Depths','Princess Moira Bronzebeard','abilities',0)" --pause 3
$Z shot $OUT/92-moira.png
$Z type "/run EJ('Blackrock Depths','Golem Lord Argelmach','abilities',0)" --pause 3
$Z shot $OUT/93-argelmach-normal.png
$Z type "/run EJ('Blackrock Depths','Golem Lord Argelmach','abilities',1)" --pause 3
$Z shot $OUT/94-argelmach-heroic-empty.png
$Z type "/run EJ('Utgarde Keep','Skarvold & Dalronn','abilities',0)" --pause 3
$Z shot $OUT/95-skarvald-normal.png
$Z type "/run EJ('Utgarde Keep','Skarvold & Dalronn','abilities',1)" --pause 3
$Z shot $OUT/96-skarvald-heroic.png
$Z type "/run EJ('Utgarde Keep','Ingvar the Plunderer','abilities',1)" --pause 3
$Z shot $OUT/97-ingvar-heroic.png
