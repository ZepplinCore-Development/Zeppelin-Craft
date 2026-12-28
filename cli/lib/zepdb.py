"""Zeppelin Database (ACF-258): a small, static, wowhead-style site built from our data.

Served by the patch nginx at <site>/db/ (public base PUBLIC_BASE_URL, the same host
as the ACF-185 talent browser at <site>/talents/). It grows one module at a time;
today: **achievement** (here) and **item** (zepdb_items.py).

Layout under <nginx>/db/:

    index.html                 landing page + search; JS fallback for ?<type>=<id>
    static/zepdb.css, zepdb.js shared shell
    icons/<IconName>.png       spell icons (BLP -> PNG, custom zpak icons win)
    achievement/<id>.html      one static page per achievement, with OpenGraph tags
                               so a Discord link unfurls into a card
    achievement/index.html     every achievement, grouped by category
    item/<entry>.html          one static page per item, tooltip as the client draws it
    item/index.html            totals per class and quality
    search.json                [[type, id, name, icon, tag, quality], ...] for the search box
    wowchat/achievements.csv   id,name from our DBC, for the WoWChat bot's name map

WoWChat builds links as ``<item_database>?<type>=<id>`` (type = item, spell, quest,
achievement). nginx answers ``/db/?<type>=N`` by an internal rewrite to
``/db/<type>/N.html`` (Discord needs the OG tags without running JS); a type without
``/db/<type>/index.html`` is redirected to the old twinhead site, so its links keep
working, and a new module goes live by writing that file (no nginx change). index.html repeats that dispatch in JS for any host without the rewrite.

Traps:
  * Statistics (achievement.flags & 0x1, ACHIEVEMENT_FLAG_COUNTER) are not
    achievements anyone earns; they get no page.
  * og:image must be an absolute URL, hence PUBLIC_BASE_URL (env ZEPDB_PUBLIC_URL).
  * Icons are looked up case-insensitively but written with the DBC's casing:
    nginx is case-sensitive.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from .dbc_utils import DBCConfig, DBCConnection
from .talent_export import _default_icon_dirs, _icon_basename, export_icons

# Public address of the patch nginx (the launcher's base URL; talents live at /talents/).
PUBLIC_BASE_URL = os.getenv('ZEPDB_PUBLIC_URL', 'http://159.196.84.172:8111').rstrip('/')
SITE_PATH = '/db/'
SITE_NAME = 'Zeppelin Database'

# WoWChat's WotLK default; nginx sends modules we do not have yet back here.
FALLBACK_SITE = 'http://wotlk-twinhead.twinstar.cz/'

ACH_FLAG_COUNTER = 0x1          # statistic, not an achievement
ACH_FLAG_REALM_FIRST = 0x100 | 0x200
CRIT_TYPE_COMPLETE_ACHIEVEMENT = 8
FACTIONS = {-1: None, 0: 'Horde', 1: 'Alliance'}
DEFAULT_ICON = 'INV_Misc_QuestionMark'


def esc(s: Any) -> str:
    return html.escape('' if s is None else str(s), quote=True)


def _clean_text(s: Optional[str]) -> str:
    """DBC text -> plain text: drop colour codes, keep newlines."""
    if not s:
        return ''
    s = re.sub(r'\|c[0-9a-fA-F]{8}', '', s).replace('|r', '')
    return s.replace('\r\n', '\n').strip()


def _para(s: str) -> str:
    return '<br>'.join(esc(line) for line in s.split('\n'))


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def load_achievements(config: DBCConfig, database: str = 'live') -> Dict[str, Any]:
    """Read achievements, criteria and categories from the DBC database."""
    db_name = getattr(config, database, None) or config.live
    with DBCConnection(config) as dbc:
        conn = dbc.get_connection(db_name)
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT a.id, a.faction, a.map, a.previous, a.name_enus, a.desc_enus,
                   a.category, a.points, a.order_in_category, a.flags,
                   a.reward_enus, a.min_criteria_demand, si.name AS icon_path
            FROM achievement a LEFT JOIN spellicon si ON si.id = a.spell_icon
            ORDER BY a.id""")
        achs = {r['id']: r for r in cur.fetchall()}
        cur.execute("""
            SELECT id, achievement_id, type, req_asset_id, req_asset_count,
                   desc_enus, flags, timer_limit, ui_order
            FROM achievement_criteria ORDER BY achievement_id, ui_order, id""")
        crits: Dict[int, List[dict]] = {}
        for r in cur.fetchall():
            crits.setdefault(r['achievement_id'], []).append(r)
        cur.execute("SELECT id, parent_id, name_enus, ui_order FROM achievement_category")
        cats = {r['id']: r for r in cur.fetchall()}

    for a in achs.values():
        a['icon'] = _icon_basename(a.get('icon_path')) or DEFAULT_ICON
        a['criteria'] = crits.get(a['id'], [])
        a['statistic'] = bool(a['flags'] & ACH_FLAG_COUNTER)
    # Series: next = the achievement whose `previous` points here.
    for a in achs.values():
        prev = a.get('previous') or 0
        if prev in achs:
            achs[prev].setdefault('next', []).append(a['id'])
    # Meta achievements that require this one.
    for a in achs.values():
        for c in a['criteria']:
            if c['type'] == CRIT_TYPE_COMPLETE_ACHIEVEMENT and c['req_asset_id'] in achs:
                achs[c['req_asset_id']].setdefault('part_of', []).append(a['id'])
    return {'achievements': achs, 'categories': cats}


def category_path(cats: Dict[int, dict], cat_id: int) -> List[dict]:
    path, seen = [], set()
    while cat_id in cats and cat_id not in seen:
        seen.add(cat_id)
        path.append(cats[cat_id])
        cat_id = cats[cat_id]['parent_id']
    return list(reversed(path))


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

def _page(title: str, body: str, *, depth: int, og: Optional[Dict[str, str]] = None,
          canonical: Optional[str] = None) -> str:
    """Shared shell. depth = directory levels below /db/ (for relative links)."""
    # Absolute paths: nginx serves /db/?achievement=N as the page itself (internal
    # rewrite), so relative URLs would resolve against /db/, not /db/achievement/.
    up = SITE_PATH
    meta = []
    if og:
        meta.append(f'<meta property="og:site_name" content="{esc(SITE_NAME)}">')
        for k, v in og.items():
            meta.append(f'<meta property="og:{k}" content="{esc(v)}">')
        if og.get('description'):
            meta.append(f'<meta name="description" content="{esc(og["description"])}">')
        meta.append('<meta name="theme-color" content="#d4a017">')
    if canonical:
        meta.append(f'<link rel="canonical" href="{esc(canonical)}">')
    meta_html = '\n'.join(meta)
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} - {esc(SITE_NAME)}</title>
{meta_html}
<link rel="stylesheet" href="{up}static/zepdb.css">
</head><body>
<header class="top"><a class="brand" href="{up}">{esc(SITE_NAME)}</a>
<nav><a href="{up}item/">Items</a><a href="{up}achievement/">Achievements</a><a href="/talents/">Talents</a></nav>
<form class="search" action="{up}" method="get"><input name="q" placeholder="Search..." autocomplete="off"></form>
</header>
<main>
{body}
</main>
<footer>Generated from Zeppelin's own game data. Butt Zeppelin realm.</footer>
<script src="{up}static/zepdb.js"></script>
</body></html>
"""


def _ach_link(a: dict, up: str = '') -> str:
    return (f'<a class="ach" href="{SITE_PATH}achievement/{a["id"]}.html">'
            f'<img class="ico s" src="{SITE_PATH}icons/{esc(a["icon"])}.png" alt="">'
            f'{esc(a["name_enus"])}</a>')


def _criteria_html(a: dict, achs: Dict[int, dict]) -> str:
    items = []
    for c in a['criteria']:
        text = _clean_text(c['desc_enus'])
        if c['type'] == CRIT_TYPE_COMPLETE_ACHIEVEMENT and c['req_asset_id'] in achs:
            items.append(f'<li>{_ach_link(achs[c["req_asset_id"]])}</li>')
            continue
        if not text:
            continue
        count = c['req_asset_count'] or 0
        # flags 0x1 = progress bar: the client shows "0 / N".
        suffix = f' <span class="n">({count:,})</span>' if (c['flags'] & 1 and count > 1) else ''
        items.append(f'<li>{esc(text)}{suffix}</li>')
    if not items:
        return ''
    need = a.get('min_criteria_demand') or 0
    head = f'Criteria <span class="n">(any {need})</span>' if need and need < len(items) else 'Criteria'
    cls = 'crit cols' if len(items) > 6 else 'crit'
    return f'<h2>{head}</h2><ul class="{cls}">' + ''.join(items) + '</ul>'


def achievement_page(a: dict, achs: Dict[int, dict], cats: Dict[int, dict]) -> str:
    name = a['name_enus'] or f'Achievement {a["id"]}'
    desc = _clean_text(a['desc_enus'])
    reward = _clean_text(a['reward_enus'])
    path = category_path(cats, a['category'])
    crumbs = ' / '.join(f'<a href="{SITE_PATH}achievement/index.html#c{c["id"]}">{esc(c["name_enus"])}</a>' for c in path)
    faction = FACTIONS.get(a['faction'])
    tags = []
    if faction:
        tags.append(f'<span class="tag {faction.lower()}">{faction}</span>')
    if a['flags'] & ACH_FLAG_REALM_FIRST:
        tags.append('<span class="tag first">Realm First</span>')
    pts = f'<div class="pts">{a["points"]}</div>' if a['points'] else ''

    side = []
    if a.get('previous') in achs:
        side.append('<h3>Previous</h3>' + _ach_link(achs[a['previous']]))
    for nid in a.get('next', []):
        side.append('<h3>Next</h3>' + _ach_link(achs[nid]))
    if a.get('part_of'):
        side.append('<h3>Part of</h3>' + ''.join(_ach_link(achs[i]) for i in a['part_of']))

    body = f"""<div class="crumbs">{crumbs}</div>
<article class="card">
<div class="head"><img class="ico l" src="{SITE_PATH}icons/{esc(a['icon'])}.png" alt="">
<div><h1>{esc(name)}</h1>{''.join(tags)}<p class="desc">{_para(desc)}</p></div>{pts}</div>
{f'<p class="reward">{_para(reward)}</p>' if reward else ''}
{_criteria_html(a, achs)}
{('<aside>' + ''.join(side) + '</aside>') if side else ''}
<p class="id">Achievement #{a['id']}</p>
</article>"""
    og_desc = desc + (f' ({a["points"]} points)' if a['points'] else '')
    if reward:
        og_desc += f' {reward}'
    url = f'{PUBLIC_BASE_URL}{SITE_PATH}achievement/{a["id"]}.html'
    og = {'type': 'article', 'title': name, 'description': og_desc,
          'url': url, 'image': f'{PUBLIC_BASE_URL}{SITE_PATH}icons/{a["icon"]}.png'}
    return _page(name, body, depth=1, og=og, canonical=url)


def achievement_index(achs: Dict[int, dict], cats: Dict[int, dict]) -> str:
    by_cat: Dict[int, List[dict]] = {}
    for a in achs.values():
        by_cat.setdefault(a['category'], []).append(a)
    children: Dict[int, List[dict]] = {}
    for c in cats.values():
        children.setdefault(c['parent_id'], []).append(c)

    def has_any(cid: int) -> bool:
        return bool(by_cat.get(cid)) or any(has_any(k['id']) for k in children.get(cid, []))

    def render(cid: int, depth: int) -> str:
        out = []
        for c in sorted(children.get(cid, []), key=lambda r: (r['ui_order'], r['id'])):
            if not has_any(c['id']):
                continue
            items = sorted(by_cat.get(c['id'], []), key=lambda r: (r['order_in_category'], r['id']))
            lis = ''.join(f'<li>{_ach_link(a)} <span class="n">{a["points"] or ""}</span></li>'
                          for a in items)
            h = 'h2' if depth == 0 else 'h3'
            out.append(f'<section id="c{c["id"]}"><{h}>{esc(c["name_enus"])}</{h}>'
                       + (f'<ul class="list">{lis}</ul>' if lis else '')
                       + render(c['id'], depth + 1) + '</section>')
        return ''.join(out)

    n = len(achs)
    body = f'<h1>Achievements</h1><p class="desc">{n:,} achievements.</p>' + render(-1, 0)
    return _page('Achievements', body, depth=1,
                 og={'type': 'website', 'title': 'Achievements',
                     'description': f'All {n:,} achievements on Zeppelin.',
                     'url': f'{PUBLIC_BASE_URL}{SITE_PATH}achievement/'})


def landing_page() -> str:
    body = f"""<h1>{esc(SITE_NAME)}</h1>
<p class="desc">Items, achievements, talents and more, generated from Zeppelin's own game data.</p>
<div id="results"></div>
<ul class="modules">
<li><a href="{SITE_PATH}item/">Items</a></li>
<li><a href="{SITE_PATH}achievement/">Achievements</a></li>
<li><a href="/talents/">Talent calculator</a></li>
</ul>
<script>window.ZEPDB_FALLBACK = {json.dumps(FALLBACK_SITE)};</script>"""
    return _page('Home', body, depth=0,
                 og={'type': 'website', 'title': SITE_NAME,
                     'description': 'Zeppelin game data: items, achievements, talents and more.',
                     'url': f'{PUBLIC_BASE_URL}{SITE_PATH}'})


# ---------------------------------------------------------------------------
# Deploy
# ---------------------------------------------------------------------------

def deploy_site(src_dir: Path, dest: Path, config: DBCConfig, database: str = 'live',
                overwrite_icons: bool = False) -> Dict[str, Any]:
    """Write the whole site into dest (normally <nginx>/db). Returns a summary."""
    dest = Path(dest)
    data = load_achievements(config, database)
    achs = {i: a for i, a in data['achievements'].items() if not a['statistic']}
    cats = data['categories']

    (dest / 'static').mkdir(parents=True, exist_ok=True)
    for f in Path(src_dir).iterdir():
        if f.is_file():
            shutil.copy2(f, dest / 'static' / f.name)

    ach_dir = dest / 'achievement'
    ach_dir.mkdir(parents=True, exist_ok=True)
    keep = set()
    for a in achs.values():
        name = f'{a["id"]}.html'
        (ach_dir / name).write_text(achievement_page(a, achs, cats), encoding='utf-8')
        keep.add(name)
    (ach_dir / 'index.html').write_text(achievement_index(achs, cats), encoding='utf-8')
    keep.add('index.html')
    removed = 0
    for f in ach_dir.glob('*.html'):           # achievements deleted from the DBC
        if f.name not in keep:
            f.unlink()
            removed += 1

    (dest / 'index.html').write_text(landing_page(), encoding='utf-8')
    search = [['achievement', a['id'], a['name_enus'], a['icon'], FACTIONS.get(a['faction']) or '']
              for a in sorted(achs.values(), key=lambda r: r['id'])]
    from . import zepdb_items
    items = zepdb_items.deploy(dest)
    search += items.pop('search')
    (dest / 'search.json').write_text(json.dumps(search, separators=(',', ':')), encoding='utf-8')

    # Bot name map: every row incl. statistics, in WoWChat's achievements.csv format.
    (dest / 'wowchat').mkdir(exist_ok=True)
    csv_lines = [f'{i},{(a["name_enus"] or "").replace(chr(10), " ")}'
                 for i, a in sorted(data['achievements'].items())]
    (dest / 'wowchat' / 'achievements.csv').write_text('\n'.join(csv_lines) + '\n', encoding='utf-8')

    # A question mark written for a missing icon must not hide the real icon once its BLP exists.
    qm = dest / 'icons' / f'{DEFAULT_ICON}.png'
    if qm.exists():
        size, data_qm = qm.stat().st_size, qm.read_bytes()
        for f in (dest / 'icons').glob('*.png'):
            if f != qm and f.stat().st_size == size and f.read_bytes() == data_qm:
                f.unlink()
    icons = export_icons(sorted({a['icon'] for a in achs.values()} | items.pop('icons') | {DEFAULT_ICON}),
                         dest / 'icons', dirs=_default_icon_dirs() + zepdb_items.ICON_DIRS, overwrite=overwrite_icons)
    # An icon with no source BLP would be a broken image: give it the question mark.
    if qm.exists():
        for name in icons['missing']:
            shutil.copy2(qm, dest / 'icons' / f'{name}.png')
    return {'achievements': len(achs), 'statistics_skipped': len(data['achievements']) - len(achs),
            'removed_pages': removed, 'icons': icons, 'items': items}
