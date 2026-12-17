#!/bin/bash
# ACF-248 round 2: model on a cached creature, icons, lore layout, home grid.
set -e
cd /workspace/project/Zeppelin-Craft
OUT=${1:-zpaks/zep-options/f248-test/shots2}
mkdir -p "$OUT"
Z="python3 -m cli.zep client --host local --slot 0"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type ".npc add temp 644" --pause 3
$Z type "/ej" --pause 3
$Z shot "$OUT/20-lore-layout.png"
$Z type "/ej Rhahk" --pause 4
$Z shot "$OUT/21-rhahkzor-cached-model.png"
$Z type "/ej VanCleef" --pause 4
$Z shot "$OUT/22-vancleef-icons-uncached-model.png"
$Z click 354 201
sleep 2
$Z shot "$OUT/23-home-grid.png"
