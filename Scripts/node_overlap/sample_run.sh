#!/bin/bash
# sample_run.sh samples.tsv outdir : per row (map x y z entry dx dy class dist kind guid name model)
# .go to the node, spawn a temp copy, stand 6 yd out on the far side from the doodad (player scaled 0.1,
# third-person camera ~12 yd back), shot.
cd "$(dirname "$0")"
S=$1; OUT=$2; mkdir -p "$OUT"; cur=""
./wk.sh "/run for _,f in pairs({ElvUIInstallFrame,TutorialFrame,AchievementFrame}) do if f and f:IsShown() then f:Hide() end end" ".gm on" "/run TutorialFrame_HideAllAlerts=TutorialFrame_HideAllAlerts or function() end; SetCVar('showTutorials',0); SetCVar('cameraDistanceMax',20); SetCVar('cameraDistanceMaxFactor',1)"
while IFS=$'\t' read -r m x y z e dx dy cls dist kind guid name model; do
  ./wk.sh ".go xyz $x $y $(python3 -c "print($z+1)") $m"
  if [ "$m" != "$cur" ]; then sleep ${MAPWAIT:-90}; cur=$m; else sleep 15; fi
  # tiny player + third-person camera ~12 yd back looking down past it at the node
  ./wk.sh ".revive" ".gm on" ".modify scale 0.1" "/run SetView(2) CameraZoomOut(12)"
  ./wk.sh ".gobject add temp $e"; sleep 2
  ./wk.sh "$(python3 view.py $x $y $z $dx $dy ${VIEWD:-6} $m)"; sleep 5
  (cd /workspace/project/Zeppelin-Craft && python3 -m cli.zep client --slot 1 shot "$OUT/${guid}_${cls}_${dist}.png" >/dev/null 2>&1)
  echo "$guid $name $cls $dist $model"
done < <(sort -t$'\t' -k1,1n "$S")
