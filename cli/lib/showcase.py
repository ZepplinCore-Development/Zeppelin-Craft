"""Showcase posts (ACF-247): a release video + Discord card for a new quest hub or a new place.

One JSON spec per showcase in cli/data/showcases/<key>.json - the template every future hub or
place reuses. The video is `zep model scene` (lib.scene_offline, offline, no restart); the card is
a Discord embed built from the spec plus the live world DB (quest givers, quests, levels, side).

Spec fields:
  key        file name and queue id (showcase-<key>); footer text 'Showcase <key>' (WoWChat matches on it)
  type       'hub' (quest hub: quest givers + quests listed) or 'place' (a new location: features listed)
  name       embed title                       zone / where   'Thousand Needles' / 'Windbreak Canyon'
  side       'Alliance' | 'Horde' | ''         blurb          2-3 sentences, players' view, no spoilers
  npcs       quest giver entries (hub)         quests         ids; [] = every quest the npcs start
  features   ['line', ...] (place: what is there to see or use)
  issue      tracker of the content (ACI-/ACF-); the post rule: queue only content tested in ACF-219
  camera     {map, at:[x,y,z], facing, distance, pitch, turn, slide, seconds, time, width, height}
"""
from __future__ import annotations

import json
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
SPEC_DIR = CRAFT / 'cli' / 'data' / 'showcases'
OUT_DIR = CRAFT.parent / 'quest-renders' / 'showcases'
COLOUR = {'Alliance': 0x1E5AA8, 'Horde': 0xB30000, '': 0xFFD100}
CAMERA = dict(map=1, facing=0.0, distance=18, pitch=16, turn=40, slide=6, seconds=4, time='12:00',
              width=1280, height=720)


def spec_path(key: str) -> Path:
    return SPEC_DIR / f'{key}.json'


def load(key: str) -> dict:
    p = spec_path(key)
    if not p.exists():
        have = sorted(x.stem for x in SPEC_DIR.glob('*.json'))
        raise ValueError(f'no showcase {key!r} ({p}); have: {have}')
    s = json.loads(p.read_text())
    s['camera'] = {**CAMERA, **s.get('camera', {})}
    return s


def save(s: dict):
    SPEC_DIR.mkdir(parents=True, exist_ok=True)
    spec_path(s['key']).write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')


def _q(sql):
    from lib import quest_render as qr
    return qr._dicts(sql)


def npc_spawn_centre(entries) -> tuple[int, list[float]]:
    rows = _q(f"SELECT map, position_x x, position_y y, position_z z FROM creature WHERE id IN "
              f"({','.join(str(int(e)) for e in entries)})")
    if not rows:
        raise ValueError(f'no spawns for {list(entries)}')
    n = len(rows)
    return int(rows[0]['map']), [round(sum(float(r[k]) for r in rows) / n, 1) for k in 'xyz']


def init(key: str, kind: str, name: str, npcs=(), at=None, map_id=None, **kw) -> dict:
    """A new spec: camera at the givers' spawns unless `at` is given; zone and side from their quests."""
    from lib import quest_render as qr
    s = dict(key=key, type=kind, name=name, zone='', where='', side='', blurb='', npcs=list(npcs), quests=[],
             features=[], issue='', camera=dict(CAMERA))
    s.update({k: v for k, v in kw.items() if v})
    if npcs and not at:
        map_id, at = npc_spawn_centre(npcs)
    if at:
        s['camera'].update(map=int(map_id if map_id is not None else 1), at=list(at))
    qs = quests(s)
    if qs:
        d = qr.quest_data(qs[0]['id'])
        s['zone'] = s['zone'] or d['zone']
        s['side'] = s['side'] or d['side']
    save(s)
    return s


def quests(s: dict) -> list[dict]:
    """[{id, title, level, min, giver}] in level order: the spec's ids, else every quest its npcs start."""
    if s.get('quests'):
        where = f"q.ID IN ({','.join(str(int(i)) for i in s['quests'])})"
    elif s.get('npcs'):
        where = f"q.ID IN (SELECT quest FROM creature_queststarter WHERE id IN ({','.join(str(int(n)) for n in s['npcs'])}))"
    else:
        return []
    rows = _q(f"SELECT q.ID, q.LogTitle, q.QuestLevel, q.MinLevel, "
              f"(SELECT t.name FROM creature_queststarter c JOIN creature_template t ON t.entry = c.id "
              f" WHERE c.quest = q.ID LIMIT 1) giver FROM quest_template q WHERE {where}")
    from lib.quest_render import _unescape
    out = [dict(id=int(r['ID']), title=_unescape(r['LogTitle']), level=int(r['QuestLevel']), min=int(r['MinLevel']),
                giver=r['giver'] or '') for r in rows]
    return sorted(out, key=lambda r: (r['level'], r['id']))


def givers(s: dict) -> list[str]:
    if not s.get('npcs'):
        return []
    rows = _q(f"SELECT entry, name, subname FROM creature_template WHERE entry IN "
              f"({','.join(str(int(n)) for n in s['npcs'])})")
    by = {int(r['entry']): r for r in rows}
    return [by[n]['name'] for n in s['npcs'] if n in by]


def video_path(s: dict) -> Path:
    return OUT_DIR / f"{s['key']}.webm"


def render(key: str, log=print, **override) -> Path:
    """The spec's camera move to OUT_DIR/<key>.webm (lib.scene_offline, ~2 min on the iGPU)."""
    from lib import scene_offline as so
    s = load(key)
    c = {**s['camera'], **{k: v for k, v in override.items() if v is not None}}
    if 'at' not in c:
        raise ValueError(f'{key}: camera.at is not set')
    out = video_path(s)
    rep = so.render(int(c['map']), tuple(c['at']), out, facing=c['facing'], distance=c['distance'],
                    pitch_deg=c['pitch'], turn_deg=c['turn'], slide=c['slide'], seconds=c['seconds'], fps=24,
                    bounce=False, light_time=c['time'], width=c['width'], height=c['height'], log=log)
    ld = rep['load']
    log(f"{out}: {ld['frames']} frames, loaded {ld['load_s']:.0f} s, drawn {ld['render_s']:.0f} s, "
        f"{out.stat().st_size / 1e6:.1f} MB")
    return out


def payload(key: str) -> tuple[dict, Path]:
    """Discord message for the showcase: heading + embed (text) + the WebM as an attachment.
    The video is NOT referenced from the embed (Discord shows no video in an embed image); unreferenced, it plays
    inline above the card."""
    s = load(key)
    vid = video_path(s)
    if not vid.exists():
        raise ValueError(f'{key}: no video yet - zep world showcase render {key}')
    zone = s.get('zone') or ''
    where = ', '.join(x for x in (s.get('where'), zone) if x)
    if s['type'] == 'hub':
        heading = f'**New quest hub in {zone}**' if zone else '**New quest hub**'
    else:
        heading = f'**Now open in {zone}: {s["name"]}**' if zone else f'**Now open: {s["name"]}**'
    qs = quests(s)
    meta = [where] if where else []
    if s.get('side'):
        meta.append(s['side'])
    if qs:
        lo, hi = min(q['min'] or q['level'] for q in qs), max(q['level'] for q in qs)
        meta.append(f'levels {lo}-{hi}' if lo != hi else f'level {hi}')
    desc = ' · '.join(meta)
    if s.get('blurb'):
        desc = f"{desc}\n\n{s['blurb']}" if desc else s['blurb']
    fields = []
    g = givers(s)
    if g:
        fields.append({'name': 'Quest givers' if len(g) > 1 else 'Quest giver', 'value': '\n'.join(g), 'inline': True})
    if qs:
        fields.append({'name': f'Quests ({len(qs)})', 'inline': True,
                       'value': '\n'.join(f"[{q['level']}] {q['title']}" for q in qs)[:1024]})
    if s.get('features'):
        fields.append({'name': "What's there", 'value': '\n'.join(f'• {f}' for f in s['features'])[:1024],
                       'inline': False})
    embed = {'title': s['name'], 'description': desc[:4096], 'color': COLOUR.get(s.get('side', ''), 0xFFD100),
             'fields': fields, 'footer': {'text': f"Showcase {s['key']}"}}
    return {'content': heading, 'embeds': [embed]}, vid


def text_preview(key: str) -> str:
    """The card as plain text, roughly as Discord lays it out."""
    p, vid = payload(key)
    e = p['embeds'][0]
    lines = [p['content'], f'[video: {vid.name}, {vid.stat().st_size / 1e6:.1f} MB]', f"| {e['title']}"]
    lines += [f'| {ln}' for ln in e['description'].splitlines()]
    for f in e['fields']:
        lines += ['|', f"| {f['name']}"] + [f'|   {ln}' for ln in f['value'].splitlines()]
    lines.append(f"| -- {e['footer']['text']}")
    return '\n'.join(lines)
