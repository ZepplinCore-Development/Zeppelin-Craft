#!/bin/bash
# usage: wk.sh "/chat line" ...   (F-219 slot display, default :78). First call may need chat already open: use -o
export DISPLAY=${WK_DISPLAY:-:78} LD_LIBRARY_PATH=~/.local/xvfb/usr/lib/x86_64-linux-gnu
X=~/.local/xvfb/usr/bin/xdotool
W=$($X search --name "World of Warcraft" | head -1)
$X windowfocus $W
for line in "$@"; do
  $X key --window $W Return; sleep 0.7
  $X type --window $W --delay 40 "$line"; sleep 0.3
  $X key --window $W Return; sleep 1.5
done
