#!/bin/bash
# ACF-248: pack the zep-options FrameXML (source-assets) into a local F-219 overlay PATCH-ZZ-F248.MPQ.
set -e
cd /workspace/project/Zeppelin-Craft
R=zpaks/zep-options/f248-test; S=zpaks/zep-options/mpq/source-assets/Interface/FrameXML
rm -rf $R/stage $R/PATCH-ZZ-F248.MPQ; mkdir -p $R/stage/INTERFACE/FRAMEXML
for f in $S/*; do cp "$f" "$R/stage/INTERFACE/FRAMEXML/$(basename "$f" | tr a-z A-Z)"; done
cd cli && python3 -c "
from lib.patch_builder import _pack_mpq
from pathlib import Path
R=Path('../$R'); print(_pack_mpq(R/'stage', R/'PATCH-ZZ-F248.MPQ'))"
