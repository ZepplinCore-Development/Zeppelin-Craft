"""Known harmless entries of the curate report (ACT-216): zpaks/zep-hd-curated/curate_known.json.

`zep model curate` lists three kinds of leftovers: textures a shipped model names and nothing ships, character displays
whose bake it could not choose, and file recipes that did not fit the file. Each one is sorted once by what it does to
the look. One that changes nothing goes into the known list with a one-line reason and leaves the report; one that shows
is fixed. Whatever is still listed is unsorted: look at it.

An entry only holds for what it was judged on, so it lapses by itself and is listed again when that changes:

  textures  model file (.m2 + 00.skin) -> texture -> why. "slots": the display skin slots that may name it (no visible
            batch reads them). "displays": {display: creature_geoset_data} where only the geoset choice hides the batch.
  bakes     display -> the bake its row names (and that bake must ship)
  fixes     file path -> sha1 of the file the recipe does not fit
"""
import hashlib
import json
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

FILE = 'curate_known.json'


def sha(*files: Optional[Path]) -> str:
    h = hashlib.sha1()
    for f in files:
        if f is not None and Path(f).is_file():
            h.update(Path(f).read_bytes())
    return h.hexdigest()[:16]


def load(zpak_dir: Path) -> dict:
    f = Path(zpak_dir) / FILE
    return json.loads(f.read_text()) if f.is_file() else {}


def texture_known(known: dict, model: str, tex: str, model_sha: Callable[[], str], uses: List[Tuple[int, int, int]]) -> bool:
    """uses = (display, slot 1-3, creature_geoset_data) of every display on the model that names this texture;
    empty when the model itself names it."""
    m = (known.get('textures') or {}).get(model)
    e = (m or {}).get('textures', {}).get(tex)
    if e is None or m['sha'] != model_sha():
        return False
    slots, disp = e.get('slots') or [], e.get('displays') or {}
    return all(s in slots or disp.get(str(d)) == g for d, s, g in uses)


def bake_known(known: dict, did: int, bake: str, ships: Callable[[str], bool]) -> bool:
    e = (known.get('bakes') or {}).get(str(did))
    return e is not None and bool(bake) and e['bake'].lower() == bake.lower() and ships(bake)


def fix_known(known: dict, path: str, file_sha: str) -> bool:
    e = (known.get('fixes') or {}).get(path)
    return e is not None and e['sha'] == file_sha
