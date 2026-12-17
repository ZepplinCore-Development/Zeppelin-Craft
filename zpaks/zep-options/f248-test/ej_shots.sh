#!/bin/bash
# ACF-248 in-world journal check on F-219 local slot 0 (run after `zep client drive ... --overlay PATCH-ZZ-F248.MPQ`).
set -e
cd /workspace/project/Zeppelin-Craft
OUT=${1:-zpaks/zep-options/f248-test/shots}
mkdir -p "$OUT"
Z="python3 -m cli.zep client --host local --slot 0"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/ej" --pause 3
$Z shot "$OUT/10-ej-open-in-deadmines.png"
$Z type "/ej VanCleef" --pause 3
$Z shot "$OUT/11-vancleef-abilities.png"
$Z type "/ej loot VanCleef" --pause 3
$Z shot "$OUT/12-vancleef-loot.png"
$Z type "/ej Thaurissan" --pause 3
$Z shot "$OUT/13-thaurissan-abilities.png"
$Z type "/ej loot Lich King" --pause 4
$Z shot "$OUT/14-lichking-loot.png"
