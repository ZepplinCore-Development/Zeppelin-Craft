#!/bin/bash
# ACF-248 round 3: J key (Shift-J moved to J), dungeon page map, sibling-moved boss text. Slot = $1 (default 2).
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-2}; OUT=zpaks/zep-options/f248-test/shots5; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run local a,b=GetBindingKey('CLICK ZepJournalToggleButton:LeftButton') DEFAULT_CHAT_FRAME:AddMessage('EJKEY '..tostring(a)..' '..tostring(b)..' SJ='..tostring(GetBindingAction('SHIFT-J')))" --pause 2
$Z key j; sleep 3
$Z shot $OUT/40-j-dungeon-map.png
$Z type "/ej Razorclaw" --pause 3
$Z shot $OUT/41-razorclaw-abilities.png
$Z type "/ej Silverlaine" --pause 3
$Z shot $OUT/42-silverlaine-abilities.png
$Z type "/ej loot Razorclaw" --pause 3
$Z shot $OUT/43-razorclaw-loot-nofilters.png
$Z type "/ej Blackrock Depths" --pause 3
$Z shot $OUT/44-brd-map.png
