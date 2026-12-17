#!/bin/bash
# ACF-248 round 4: loot blocks (Guaranteed / N of these / May also drop). Slot = $1.
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-2}; OUT=zpaks/zep-options/f248-test/shots6; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/ej loot Razorclaw" --pause 3
$Z shot $OUT/50-razorclaw-one-of.png
$Z type "/ej loot VanCleef" --pause 3
$Z shot $OUT/51-vancleef-blocks.png
$Z type "/ej loot Ragnaros" --pause 3
$Z shot $OUT/52-ragnaros-two-pools.png
$Z type "/ej loot Lich King" --pause 3
$Z shot $OUT/53-lichking-two-of.png
