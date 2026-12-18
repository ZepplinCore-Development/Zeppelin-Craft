#!/bin/bash
# ACF-248 round 6: Trash entries, optional bosses (rares / named elites) and the Naxxramas 40 Classic raid. Slot = $1.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots8; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
# EJ(instance, entry name[, tab]): select by names (ZepJournal_Select takes indexes)
$Z type "/run function EJ(a,b,t) local D=ZepJournalData for i,x in ipairs(D.instances) do if x.name==a then for j,e in ipairs(x.enc) do if D.encounters[e].name==b then ZepJournal_Select(i,j,t) return end end end end end"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run EJ('Deadmines','Trash')" --pause 2
$Z shot $OUT/70-deadmines-trash.png
$Z type "/run EJ('Deadmines','Miner Johnson')" --pause 3
$Z shot $OUT/71-miner-johnson-optional.png
$Z type "/run EJ('Blackrock Spire','Trash')" --pause 2
$Z shot $OUT/72-brs-trash.png
$Z type "/run EJ('Naxxramas','Patchwerk','loot')" --pause 3
$Z shot $OUT/73-naxx-first-match-patchwerk.png
$Z type "/run for _,c in ipairs({ZepJournalFrame:GetChildren()}) do if c.GetText and c:GetText()=='Home' then c:Click() end end" --pause 2
$Z shot $OUT/74-classic-raids.png
