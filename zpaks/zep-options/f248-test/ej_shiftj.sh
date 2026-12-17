#!/bin/bash
# ACF-248: Shift-J opens and closes the journal (slot given as $1, default 1).
set -e
cd /workspace/project/Zeppelin-Craft
SLOT=${1:-1}; OUT=zpaks/zep-options/f248-test/shots3; mkdir -p $OUT
Z="python3 -m cli.zep client --host local --slot $SLOT"
$Z type "/run for _,n in ipairs({'ElvUIInstallFrame','TutorialFrame','DetailsQuickWizardWindow','DetailsWelcomeWindow'}) do local f=_G[n] if f then f:Hide() end end"
$Z type "/run DEFAULT_CHAT_FRAME:AddMessage('EJKEY '..tostring(GetBindingKey('CLICK ZepJournalToggleButton:LeftButton'))..' set='..tostring(GetCurrentBindingSet()))" --pause 2
$Z shot $OUT/30-binding-reported.png
$Z key shift+j; sleep 3
$Z shot $OUT/31-after-shift-j.png
$Z key shift+j; sleep 3
$Z shot $OUT/32-after-second-shift-j.png
