"""ACI-564: creature displays whose LOADED model reads a skin slot the display leaves blank.

A texture record of type 11/12/13 in an M2 is a creature-skin slot: the client draws
<model dir>/<CreatureDisplayInfo.texture_variation_N>.blp there (11 -> _1, 12 -> _2, 13 -> _3).
A blank name, or a name with no BLP next to the model, draws the batch untextured WHITE.

The defect is a pairing that nothing enforces: the M2 ships from one zpak (zep-hd-curated in
PATCH-Q swaps Creature/Ogre02/Ogre02.m2 for an HD mesh with a third, type-13 loincloth slot),
the display row from another (zep-gilneas-start ports the Cata row 30492, whose own stock-shaped
Ogre02 had only slots 11/12, so its texture_variation_3 is legitimately blank in the donor).
memory: reference_hd_model_swap_blank_monster_skins, feedback_m2_texture_type_dbc.

audit() resolves each display the way the client does: the live DBC row, the M2 that wins over
stock (enabled zpaks by patch letter + priority, listed in the served MPQ), and each needed BLP
in the same winners or the stock client.

sibling_fill() is the repair rule used by the gen (goblin_gen/skin_slots.py): fill a blank slot
from the displays on the same model path AS THE OTHER ZPAKS SHIP THEM (shipped_siblings), picking
the sibling whose filled slots match ours (a yellow-skinned ogre takes the yellow ogres' loincloth),
else the most common name tuple.
Trap: pristine stock 3.3.5a is no help - its Ogre02/BatTaxi rows are blank in those slots too, the
stock meshes never read them. The names come from the zpak that swapped the mesh (zep-hd-curated's
own [F-216]_creaturedisplayinfo.sql fills its stock rows: HighOgre_Draenor*2, Taxi1-3).
"""
import json
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from lib import skin_fill as sf

SLOTS = ('texture_variation_1', 'texture_variation_2', 'texture_variation_3')


def names(row: dict) -> Tuple[str, str, str]:
    return tuple(str(row.get(c) or '').strip() for c in SLOTS)


def norm_model(p) -> str:
    p = str(p or '').replace('\\\\', '\\').replace('\\', '/').lower()
    return p.replace('.mdx', '.m2').replace('.mdl', '.m2')


def sibling_fill(ours: Sequence[str], siblings: Iterable[Sequence[str]]) -> Tuple[str, str, str]:
    """Our three names with each blank slot filled from the best-matching sibling (unchanged when none).

    Per blank slot: the siblings that fill it and agree with the most of OUR filled slots
    (case-insensitive); among those the most common whole name tuple wins, so an all-blank row
    takes one sibling's consistent set rather than a per-slot mix."""
    ours = tuple(str(x or '').strip() for x in ours)
    sibs = [tuple(str(x or '').strip() for x in s) for s in siblings]
    out = list(ours)
    for i in range(3):
        if ours[i]:
            continue
        cand = [s for s in sibs if s[i]]
        if not cand:
            continue

        def score(s):
            return sum(1 for j in range(3) if ours[j] and s[j].lower() == ours[j].lower())
        best = max(score(s) for s in cand)
        tup = Counter(s for s in cand if score(s) == best).most_common()
        top = max(n for _, n in tup)
        out[i] = sorted(t for t, n in tup if n == top)[0][i]      # ties: lowest name, deterministic
    return tuple(out)


def shipped_siblings(craft_root: Path, exclude: Iterable[str] = ()) -> Dict[str, List[Tuple[str, str, str]]]:
    """model path (normalised) -> skin name tuples of every non-character display on it: the stock
    DBC with each ENABLED zpak's dbc/ delta applied in priority order (lower first, like
    `zep dbc db rebuild`), except the zpaks in `exclude` (the port asking - its own rows are what
    we are filling)."""
    from lib import model_sources as ms
    cdi, cmd = ms.load_stock_dbc()
    zps = []
    for base in (craft_root / 'zpaks', craft_root / 'external'):
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            mf = d / 'zpak.json'
            if not mf.is_file() or not (d / 'dbc').is_dir():
                continue
            man = json.loads(mf.read_text())
            name = man.get('name', d.name)
            if not man.get('enabled', True) or name in set(exclude):
                continue
            zps.append((int(man.get('priority', 100) or 0), name, d / 'dbc'))
    for _, _, dd in sorted(zps):
        delta = ms.parse_zpak_dbc(dd)
        cmd = ms.apply_delta(cmd, delta.ops['creaturemodeldata'])
        cdi = ms.apply_delta(cdi, delta.ops['creaturedisplayinfo'])
    out: Dict[str, List[Tuple[str, str, str]]] = {}
    for row in cdi.values():
        if int(row.get('extended_display_info_id') or 0):
            continue
        m = cmd.get(int(row.get('model_id') or 0))
        if m:
            out.setdefault(norm_model(m.get('model_path')), []).append(names(row))
    return out


def audit(cdi: Dict[int, dict], cmd: Dict[int, dict], m2_file, has_blp,
          only: Optional[set] = None) -> List[dict]:
    """Rows whose loaded M2 needs a skin slot that is blank or names a BLP nobody ships.

    cdi/cmd: live CreatureDisplayInfo / CreatureModelData rows by id.
    m2_file(path_n) -> Path | None: the M2 the client loads for a normalised path.
    has_blp(path_n) -> bool: a BLP the client can load at that normalised path.
    """
    tables: Dict[str, list] = {}
    out = []
    for did in sorted(cdi):
        if only is not None and did not in only:
            continue
        row = cdi[did]
        if int(row.get('extended_display_info_id') or 0):
            continue                                   # character model: bake, not skin slots
        m = cmd.get(int(row.get('model_id') or 0))
        if not m:
            continue
        path = norm_model(m.get('model_path'))
        if path not in tables:
            f = m2_file(path)
            tables[path] = sf.texture_table(f.read_bytes()) if f else None
        table = tables[path]
        if not table:
            continue
        nm = names(row)
        folder = path.rsplit('/', 1)[0] + '/'
        for i in sf.needed(table):
            if not nm[i]:
                out.append({'display': did, 'model': path, 'slot': i + 1, 'kind': 'BLANK', 'name': ''})
            elif not has_blp(folder + nm[i].lower() + '.blp'):
                out.append({'display': did, 'model': path, 'slot': i + 1, 'kind': 'MISSING', 'name': nm[i]})
    return out
