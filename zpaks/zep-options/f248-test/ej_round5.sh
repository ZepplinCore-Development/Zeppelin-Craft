#!/bin/bash
# ACF-248 round 5 (test exe with the SetCreature query): uncached boss model loads; a creature the server does not
# know folds the model column away; loot full width in two columns. Slot = $1.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots7; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/ej Edwin VanCleef" --pause 3
$Z shot $OUT/60-vancleef-model-uncached.png
$Z type "/ej Thaurissan" --pause 3
$Z shot $OUT/61-thaurissan-model-uncached.png
$Z type "/run for _,e in ipairs(ZepJournalData.encounters) do if e.name=='Sneed' then e.creature=9999990 end end" --pause 1
$Z type "/ej Sneed" --pause 1
$Z shot $OUT/62-sneed-loading.png
sleep 4
$Z shot $OUT/63-sneed-no-model-collapsed.png
$Z type "/ej loot VanCleef" --pause 3
$Z shot $OUT/64-vancleef-loot-2col.png
$Z type "/ej loot Lich King" --pause 3
$Z shot $OUT/65-lichking-loot-2col.png
