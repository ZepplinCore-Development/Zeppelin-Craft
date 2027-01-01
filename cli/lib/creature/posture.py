"""ACI-458: hunched or upright body per orc male NPC, from the list Justin approved on 2026-12-29.

data/orc_male_posture.tsv holds one line per creature entry (posture = upright / hunched / unchanged). The body
belongs to the display, not to the creature, so:
  - a display worn by hunched NPCs only is pointed at the hunched model row;
  - a display also worn by an NPC that stays upright is copied for the hunched ones (data/orc_male_posture_displays.json
    keeps the ids of the copies, so a new run never renumbers them).
The server swaps half of all spawns to creature_model_info.DisplayID_Other_Gender, which is often a second orc male,
so a pair counts as worn by every NPC that has either half, and a copy keeps its pair among the copies.
"""
import collections
import csv
import json
from pathlib import Path

DATA = Path(__file__).parent / 'data'
LIST = DATA / 'orc_male_posture.tsv'
IDS = DATA / 'orc_male_posture_displays.json'
STOCK_MODEL, HUNCHED_MODEL = 51, 900262
FIRST_COPY, LAST_COPY = 900700, 900789  # 900790-900796 are the Deadmines objects' displays (ACI-569)
SPLIT = {'DisplayID', 'DisplayID_Other_Gender'}


def _in(ids, width=20):
    ids = [str(i) for i in sorted(ids)]
    return ',\n  '.join(', '.join(ids[i:i + width]) for i in range(0, len(ids), width))


def load_list():
    with open(LIST, newline='') as f:
        return {int(r['entry']): (r['posture'], r['name']) for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)}


def read_live(world, dbc):
    """(display -> model, display -> other gender, entry -> [display], entry -> name), copies mapped back to their source."""
    back = {c: int(s) for s, c in json.loads(IDS.read_text()).items()} if IDS.exists() else {}
    model = {int(d): int(m or 0) for d, m in dbc('SELECT id, model_id FROM creaturedisplayinfo')}
    other = {int(d): int(o) for d, o in world('SELECT DisplayID, DisplayID_Other_Gender FROM creature_model_info '
                                              'WHERE DisplayID_Other_Gender <> 0') if int(d) not in back}
    worn, name = collections.defaultdict(list), {}
    for e, d, n in world('SELECT m.CreatureID, m.CreatureDisplayID, t.name FROM creature_template_model m '
                         'JOIN creature_template t ON t.entry = m.CreatureID ORDER BY m.CreatureID, m.Idx'):
        worn[int(e)].append(back.get(int(d), int(d)))
        name[int(e)] = n
    return model, other, worn, name


def plan(world, dbc):
    model, other, worn, name = read_live(world, dbc)
    want = load_list()

    def orc(d):
        return model.get(d) in (STOCK_MODEL, HUNCHED_MODEL)

    use, unlisted = collections.defaultdict(lambda: collections.defaultdict(set)), []
    for e, ds in worn.items():
        looks = {x for d in ds for x in (d, other.get(d, 0)) if orc(x)}
        if looks and e not in want:
            unlisted.append((e, name[e]))
        for x in looks:
            use[x]['hunched' if want.get(e, ('unchanged',))[0] == 'hunched' else 'upright'].add(e)
    whole = {d for d, u in use.items() if set(u) == {'hunched'}}
    mixed = {d for d, u in use.items() if len(u) == 2}
    hunched = [e for e in worn if want.get(e, ('',))[0] == 'hunched']
    # the copied displays: the mixed ones, and any display of a hunched NPC whose other half is mixed
    copy = {d for e in hunched for d in worn[e] if d in mixed or other.get(d) in mixed} | mixed
    ids = {int(s): c for s, c in json.loads(IDS.read_text()).items()} if IDS.exists() else {}
    free = iter(i for i in range(FIRST_COPY, LAST_COPY + 1) if i not in ids.values())
    for d in sorted(copy):
        if d not in ids:
            ids[d] = next(free)
    move = {d: sorted(e for e in hunched if d in worn[e]) for d in sorted(copy)}
    return dict(whole=whole, copy=sorted(copy), ids=ids, move=move, other=other, unlisted=sorted(unlisted),
                missing=sorted(e for e in want if e not in worn), model=model, worn=worn, want=want, name=name)


def check(world, dbc):
    """Every (entry, name, wanted, wrong displays) whose live rows can still show the wrong body."""
    model = {int(d): int(m or 0) for d, m in dbc('SELECT id, model_id FROM creaturedisplayinfo')}
    other = {int(d): int(o) for d, o in world('SELECT DisplayID, DisplayID_Other_Gender FROM creature_model_info')}
    worn = collections.defaultdict(set)
    for e, d in world('SELECT CreatureID, CreatureDisplayID FROM creature_template_model'):
        worn[int(e)] |= {int(d), other.get(int(d), 0)}
    bad, count = [], collections.Counter()
    want = load_list()
    for e, ds in worn.items():
        posture, name = want.get(e, ('unlisted', ''))
        right = HUNCHED_MODEL if posture == 'hunched' else STOCK_MODEL
        looks = [d for d in ds if model.get(d) in (STOCK_MODEL, HUNCHED_MODEL)]
        wrong = [d for d in looks if model[d] != right]
        if looks:
            count[posture] += 1
        if wrong:
            bad.append((e, name, posture, wrong))
    return bad, count


def write(craft, p, world_cols, dbc_cols):
    """Write the three SQL files; returns their paths."""
    IDS.write_text(json.dumps({str(d): p['ids'][d] for d in sorted(p['ids'])}, indent=1) + '\n')
    z = craft / 'zpaks' / 'zep-creatures'
    head = '-- ACI-458: %s\n-- Generated by `zep world creature posture`; change the list or the generator, not this file.\n'
    lo, hi = FIRST_COPY, LAST_COPY
    out = {}
    cols = [c for c in dbc_cols['creaturemodeldata'] if c not in ('id', 'model_path')]
    out[z / 'dbc' / '[I-458]_creaturemodeldata.sql'] = (
        head % 'the hunched orc male body (PATCH-L) as a creature model; every other value is the orc male row 51'
        + f'DELETE FROM creaturemodeldata WHERE id = {HUNCHED_MODEL};\n'
        + f'INSERT INTO creaturemodeldata (id, model_path, {", ".join(cols)})\n'
        + f"SELECT {HUNCHED_MODEL}, 'Character\\\\Orc\\\\Male\\\\OrcMaleHunched.mdx', {', '.join(cols)}\n"
        + f'FROM creaturemodeldata WHERE id = {STOCK_MODEL};\n')
    cols = [c for c in dbc_cols['creaturedisplayinfo'] if c not in ('id', 'model_id')]
    case = '\n'.join(f'    WHEN {d} THEN {p["ids"][d]}' for d in p['copy'])
    out[z / 'dbc' / '[I-458]_creaturedisplayinfo.sql'] = (
        head % 'orc male displays worn by hunched NPCs'
        + f'-- {len(p["whole"])} displays only hunched NPCs wear\n'
        + f'UPDATE creaturedisplayinfo SET model_id = {HUNCHED_MODEL} WHERE model_id = {STOCK_MODEL} AND id IN (\n  {_in(p["whole"])});\n\n'
        + f'-- {len(p["copy"])} displays shared with upright NPCs: a copy for the hunched ones (females are copied as they are)\n'
        + f'DELETE FROM creaturedisplayinfo WHERE id BETWEEN {lo} AND {hi};\n'
        + f'INSERT INTO creaturedisplayinfo (id, model_id, {", ".join(cols)})\n'
        + f'SELECT CASE id\n{case}\n  END, IF(model_id = {STOCK_MODEL}, {HUNCHED_MODEL}, model_id), {", ".join(cols)}\n'
        + f'FROM creaturedisplayinfo WHERE id IN (\n  {_in(p["copy"])});\n')
    cols = [c for c in world_cols if c not in SPLIT]
    pair = '\n'.join(f'    WHEN {d} THEN {p["ids"][d]}' for d in sorted({p['other'].get(d) for d in p['copy']} & set(p['copy'])))
    body = (head % 'hunched NPCs that shared a display with an upright NPC wear their own copy (needs the DBC rows first)'
            + f'DELETE FROM creature_model_info WHERE DisplayID BETWEEN {lo} AND {hi};\n'
            + f'INSERT INTO creature_model_info (DisplayID, DisplayID_Other_Gender, {", ".join(cols)})\n'
            + f'SELECT CASE DisplayID\n{case}\n  END,\n  CASE DisplayID_Other_Gender\n{pair}\n    ELSE DisplayID_Other_Gender\n  END, {", ".join(cols)}\n'
            + f'FROM creature_model_info WHERE DisplayID IN (\n  {_in(p["copy"])});\n')
    for d, es in p['move'].items():
        if es:
            names = ', '.join(sorted({p['name'][e] for e in es}))
            body += (f'\n-- {names}\nUPDATE creature_template_model SET CreatureDisplayID = {p["ids"][d]} '
                     f'WHERE CreatureDisplayID = {d} AND CreatureID IN ({", ".join(map(str, es))});\n')
    out[z / 'sql' / 'zz_[I-458]_orc_npc_posture.sql'] = body
    for f, t in out.items():
        f.write_text(t)
    return list(out)
