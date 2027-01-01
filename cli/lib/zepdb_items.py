"""Item pages of the Zeppelin Database (ACF-258): one static page per item_template row.

The tooltip follows the 3.3.5 client line by line (CGTooltip::SetItem in the client source,
WoW/Source/UIUtil/Tooltip.cpp): same order, same wording (GlobalStrings.lua), same colours, as a
level 80 character without the item sees it. On top of the client's lines the page shows the
durability (the client prints it only for an item you own) and the item level of every equippable item.

The tables below the tooltip (where the item comes from, what it is for) are built in zepdb_sources.py.

Sources, all live:
    acore_world.item_template          every value of the item
    the DBC database                   spells, sets, enchants, icons, skills, factions, races, classes
    project/data/dbc/*.dbc             tables that are not in the DBC database (locks, heirloom
                                       scaling, meta gem conditions)
    Zeppelin-Core base item_template   the stock entry list: an item that is not in it is ours ("Custom")

Traps:
  * Pages are rewritten only when their text changed (53,000 files; the mtime then says when an item changed).
  * An empty item_template read raises: it would otherwise delete every page.
  * Heirlooms are shown at level 80, like the client does for a level 80 character.
"""
from __future__ import annotations

import html
import math
import re
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT = Path(__file__).resolve().parents[3]
SERVER_DBC = PROJECT / 'data' / 'dbc'
STOCK_ITEMS_SQL = PROJECT / 'Zeppelin-Core' / 'data' / 'sql' / 'base' / 'db_world' / 'item_template.sql'

# Item icons that only the start-zone zpaks carry (looked up after custom and stock icons)
ICON_DIRS = [PROJECT / 'Zeppelin-Craft' / 'zpaks' / z / 'mpq' / d for z in ('zep-goblin-start', 'zep-gilneas-start')
             for d in ('source-assets/Interface/Icons', 'parsed-assets/INTERFACE/ICONS')]

LEVEL = 80
QUALITY = {0: 'Poor', 1: 'Common', 2: 'Uncommon', 3: 'Rare', 4: 'Epic', 5: 'Legendary', 6: 'Artifact', 7: 'Heirloom'}
SLOT = ['', 'Head', 'Neck', 'Shoulder', 'Shirt', 'Chest', 'Waist', 'Legs', 'Feet', 'Wrist', 'Hands', 'Finger',
        'Trinket', 'One-Hand', 'Off Hand', 'Ranged', 'Back', 'Two-Hand', 'Bag', 'Tabard', 'Chest', 'Main Hand',
        'Off Hand', 'Held In Off-hand', 'Ammo', 'Thrown', 'Ranged', 'Quiver', 'Relic']
BOND = {1: 'Binds when picked up', 2: 'Binds when equipped', 3: 'Binds when used', 4: 'Quest Item', 5: 'Quest Item'}
SCHOOL = ['Physical', 'Holy', 'Fire', 'Nature', 'Frost', 'Shadow', 'Arcane']
STANDING = ['Hated', 'Hostile', 'Unfriendly', 'Neutral', 'Friendly', 'Honored', 'Revered', 'Exalted']
# requiredhonorrank -> PVP_RANK_<n>_0 (Horde) / PVP_RANK_<n>_1 (Alliance)
PVP_RANK = {5: ('Scout', 'Private'), 6: ('Grunt', 'Corporal'), 7: ('Sergeant', 'Sergeant'),
            8: ('Senior Sergeant', 'Master Sergeant'), 9: ('First Sergeant', 'Sergeant Major'),
            10: ('Stone Guard', 'Knight'), 11: ('Blood Guard', 'Knight-Lieutenant'),
            12: ('Legionnaire', 'Knight-Captain'), 13: ('Centurion', 'Knight-Champion'),
            14: ('Champion', 'Lieutenant Commander'), 15: ('Lieutenant General', 'Commander'),
            16: ('General', 'Marshal'), 17: ('Warlord', 'Field Marshal'), 18: ('High Warlord', 'Grand Marshal')}
PVP_MEDAL = {1: 'Protector of Stormwind', 2: 'Overlord of Orgrimmar', 3: 'Thane of Ironforge',
             4: 'High Sentinel of Darnassus', 5: 'Deathlord of the Undercity', 6: 'Chieftain of Thunderbluff',
             7: 'Avenger of Gnomeregan', 8: "Voodoo Boss of Sen'jin"}
ALLIANCE_RACES, HORDE_RACES = 1 | 4 | 8 | 64 | 1024 | 2048, 2 | 16 | 32 | 128 | 256 | 512
STAT_SIGNED = {0: 'Mana', 1: 'Health', 3: 'Agility', 4: 'Strength', 5: 'Intellect', 6: 'Spirit', 7: 'Stamina'}
PRIMARY_ORDER = (4, 3, 7, 5, 6, 1, 0)
STAT_EQUIP = {
    12: 'Increases defense rating by %d.', 13: 'Increases your dodge rating by %d.',
    14: 'Increases your parry rating by %d.', 15: 'Increases your shield block rating by %d.',
    16: 'Improves melee hit rating by %d.', 17: 'Improves ranged hit rating by %d.',
    18: 'Improves spell hit rating by %d.', 19: 'Improves melee critical strike rating by %d.',
    20: 'Improves ranged critical strike rating by %d.', 21: 'Improves spell critical strike rating by %d.',
    22: 'Improves melee hit avoidance rating by %d.', 23: 'Improves ranged hit avoidance rating by %d.',
    24: 'Improves spell hit avoidance rating by %d.', 25: 'Improves melee critical avoidance rating by %d.',
    26: 'Improves ranged critical avoidance rating by %d.', 27: 'Improves spell critical avoidance rating by %d.',
    28: 'Improves melee haste rating by %d.', 29: 'Improves ranged haste rating by %d.',
    30: 'Improves spell haste rating by %d.', 31: 'Improves hit rating by %d.',
    32: 'Improves critical strike rating by %d.', 33: 'Improves hit avoidance rating by %d.',
    34: 'Improves critical avoidance rating by %d.', 35: 'Improves your resilience rating by %d.',
    36: 'Improves haste rating by %d.', 37: 'Increases your expertise rating by %d.',
    38: 'Increases attack power by %d.', 39: 'Increases ranged attack power by %d.',
    41: 'Increases healing done by magical spells and effects by up to %d.',
    42: 'Increases damage done by magical spells and effects by up to %d.', 43: 'Restores %d mana per 5 sec.',
    44: 'Increases your armor penetration rating by %d.', 45: 'Increases spell power by %d.',
    46: 'Restores %d health per 5 sec.', 47: 'Increases spell penetration by %d.',
    48: 'Increases the block value of your shield by %d.'}
SOCKETS = ((1, 'Meta'), (2, 'Red'), (4, 'Yellow'), (8, 'Blue'))
GEM_COLOUR = {1: 'Meta', 2: 'Red', 3: 'Yellow', 4: 'Blue'}
# ScalingStatValues.dbc columns
SSV_BUDGET = {0x1: 2, 0x2: 3, 0x4: 4, 0x8: 17, 0x10: 5, 0x40000: 18}
SSV_ARMOR = {0x20: 6, 0x40: 7, 0x80: 8, 0x100: 9, 0x80000: 19, 0x100000: 20, 0x200000: 21, 0x400000: 22, 0x800000: 23}
SSV_DPS = {0x200: (10, .3), 0x400: (11, .2), 0x800: (12, .3), 0x1000: (13, .2), 0x2000: (14, .3), 0x4000: (15, .3)}
SSV_SPELL_POWER = 16
F_CONJURED, F_OPENABLE, F_HEROIC, F_SIGNABLE = 0x2, 0x4, 0x8, 0x2000
F_PROSPECT, F_UNIQUE_EQUIPPED, F_ACCOUNT, F_MILL = 0x40000, 0x80000, 0x8000000, 0x20000000

# The functions of a ${...} formula, as eval() names
_FUNCS = {'max': max, 'min': min, 'floor': math.floor, 'gt': lambda a, b: a > b, 'lt': lambda a, b: a < b,
          'cond': lambda c, a, b: a if c else b}

Line = Tuple[str, str, str]      # left html, right html, css class


def esc(s: Any) -> str:
    return html.escape('' if s is None else str(s), quote=True)


def rich(s: Optional[str]) -> str:
    """Game text -> html: |cAARRGGBB...|r colours, |n and newlines, |4one:many; plurals."""
    s = (s or '').replace('\r\n', '\n').replace('|n', '\n')
    s = re.sub(r'(\d+)(\s*)\|4([^:;]*):([^;]*);', lambda m: m[1] + m[2] + (m[3] if m[1] == '1' else m[4]), s)
    out, opened = [], 0
    for part in re.split(r'(\|c[0-9a-fA-F]{8}|\|r)', s):
        if re.fullmatch(r'\|c[0-9a-fA-F]{8}', part):
            out.append(f'<span style="color:#{part[4:]}">')
            opened += 1
        elif part == '|r':
            if opened:
                out.append('</span>')
                opened -= 1
        else:
            out.append(esc(part))
    return ''.join(out).strip().replace('\n', '<br>') + '</span>' * opened


def plain(fragment: str) -> str:
    return html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<br>', ' ', fragment))).strip()


def coins(copper: int) -> str:
    parts = ((copper // 10000, 'g'), (copper // 100 % 100, 's'), (copper % 100, 'c'))
    return ' '.join(f'<span class="coin {c}">{v:,}</span>' for v, c in parts if v) or '<span class="coin c">0</span>'


def cooldown(ms: int) -> str:
    """CGTooltip::GetItemDurationString: at most two units."""
    out = []
    for size, one, many in ((86400000, 'Day', 'Days'), (3600000, 'Hr', 'Hr'), (60000, 'Min', 'Min'), (1000, 'Sec', 'Sec')):
        if ms >= size and len(out) < 2:
            n, ms = divmod(ms, size)
            out.append(f'{n} {one if n == 1 else many}')
    return ' '.join(out)


def expires(sec: int) -> str:
    """CGTooltip::GetDurationString with ITEM_DURATION, rounded up."""
    up = lambda size: (sec - 1) // size + 1  # noqa: E731
    if sec >= 86400 or up(3600) == 24:
        n = up(86400)
        return f'{n} day' + ('' if n == 1 else 's')
    if sec >= 3600 or up(60) == 60:
        n = up(3600)
        return f'{n} ' + ('hour' if n == 1 else 'hrs')
    return f'{up(60)} min' if sec >= 60 else f'{sec} sec'


def read_wdbc(name: str) -> Tuple[Dict[int, bytes], bytes]:
    """{id: raw record}, string block."""
    d = (SERVER_DBC / f'{name}.dbc').read_bytes()
    _, n, _, size, _ = struct.unpack_from('<4s4I', d)
    recs = [d[20 + i * size:20 + (i + 1) * size] for i in range(n)]
    return {struct.unpack_from('<i', r)[0]: r for r in recs}, d[20 + n * size:]


def stock_entries() -> set:
    ids = set(map(int, re.findall(r'^\((\d+),', STOCK_ITEMS_SQL.read_text(encoding='utf-8'), re.M)))
    if len(ids) < 40000:
        raise RuntimeError(f'only {len(ids)} stock items read from {STOCK_ITEMS_SQL}')
    return ids


class Items:
    def __init__(self):
        from lib import spell_card as sc, talent_export as te
        self.sc, self.te = sc, te
        self.db = db = sc._db()['db']
        self.items: Dict[int, dict] = {r['entry']: r for r in db.w('SELECT * FROM item_template ORDER BY entry')}
        if len(self.items) < 40000:
            raise RuntimeError(f'only {len(self.items)} items in item_template: pages left as they are')
        stock = stock_entries()
        self.custom = {e for e in self.items if e not in stock}
        named = lambda table, col='name_enus': {r['id']: r['n'] for r in db.d(f'SELECT id, {col} AS n FROM {table}')}  # noqa: E731
        self.icons = {r['id']: re.sub(r'\.(tga|blp)$', '', te._icon_basename(r['icon_1']) or '', flags=re.I) for r in db.d('SELECT id, icon_1 FROM itemdisplayinfo')}
        self.classes = named('itemclass')
        self.subclasses = {(r['class'], r['subclass']): r for r in db.d(
            'SELECT class, subclass, display_flags, display_name_enus AS name, verbose_name_enus AS verbose FROM itemsubclass')}
        self.skills, self.factions = named('skillline'), named('faction')
        self.areas, self.maps, self.holidays = named('areatable'), named('map'), named('holidaynames')
        self.totems = named('totemcategory')
        self.races = {r['id']: r['n'] for r in db.d('SELECT id, name_neutral_enus AS n, flags FROM chrraces ORDER BY id')
                      if not r['flags'] & 1 and r['n']}
        self.player_classes = named('chrclasses')
        self.limits = {r['id']: r for r in db.d('SELECT id, name_enus AS name, quantity, flags FROM itemlimitcategory')}
        self.enchants = {r['id']: r for r in db.d('SELECT id, s_ref_name_enus AS name, item_cache AS src, '
                                                  'spell_item_enchantment_condition AS cond FROM spellitemenchantment')}
        self.gems = {r['id']: r['spell_item_enchantment_ref'] for r in db.d('SELECT * FROM gemproperties')}
        self.glyphs = {r['id']: r['glyph_slot_flags'] for r in db.d('SELECT id, glyph_slot_flags FROM glyphproperties')}
        self.sets = {r['id']: r for r in db.d('SELECT * FROM itemset')}
        self.set_names = {r['entry']: r['name'] for r in db.w('SELECT entry, name FROM item_set_names')}
        self.locks = {i: struct.unpack_from('<24i', r, 4) for i, r in read_wdbc('Lock')[0].items()}
        recs, strings = read_wdbc('LockType')
        self.lock_types = {i: strings[(o := struct.unpack_from('<i', r, 4)[0]):strings.index(b'\0', o)].decode()
                           for i, r in recs.items()}
        self.ssd = {i: struct.unpack('<22i', r) for i, r in read_wdbc('ScalingStatDistribution')[0].items()}
        self.ssv = {v[1]: v for v in (struct.unpack('<24i', r) for r in read_wdbc('ScalingStatValues')[0].values())}
        self.conditions = {i: r for i, r in read_wdbc('SpellItemEnchantmentCondition')[0].items()}
        self._load_spells()
        from lib.zepdb_sources import ItemSources
        self.sources = ItemSources(self)

    def _load_spells(self):
        ids = {r[f'spellid_{k}'] for r in self.items.values() for k in range(1, 6) if r[f'spellid_{k}'] > 0}
        ids |= {r['requiredspell'] for r in self.items.values() if r['requiredspell']}
        ids |= {s[f'effect_spell_id_{k}'] for s in self.sets.values() for k in range(1, 9) if s[f'effect_spell_id_{k}']}
        self.craft: Dict[int, dict] = {}
        want = set(ids)
        for _ in range(2):            # the spells, then the recipes they teach
            if not want:
                break
            cols = ', '.join(f'reagent_{k}, reagent_count_{k}' for k in range(1, 9))
            rows = self.db.d(f'SELECT id, effect_1, effect_2, effect_3, effect_item_type_1, effect_trigger_spell_1, '
                             f'effect_misc_value_a_1, effect_misc_value_a_2, effect_misc_value_a_3, {cols} '
                             f'FROM spell WHERE id IN ({",".join(map(str, sorted(want)))})')
            self.craft.update({r['id']: r for r in rows})
            want = {r['effect_trigger_spell_1'] for r in rows if r['effect_1'] == 36} - set(self.craft) - {0}
        self.spells = self.sc.load_spells(ids)
        refs = {int(i) for r in self.spells.values() for i in re.findall(r'\$(\d+)[qQ]', r['spell_desc_enus'] or '')} - set(self.craft)
        if refs:
            self.craft.update({r['id']: r for r in self.db.d(
                'SELECT id, effect_1, effect_2, effect_3, effect_item_type_1, effect_trigger_spell_1, effect_misc_value_a_1, '
                f'effect_misc_value_a_2, effect_misc_value_a_3 FROM spell WHERE id IN ({",".join(map(str, refs))})')})
        self._text: Dict[int, str] = {}

    # ------------------------------------------------------------------ small lookups

    def spell_text(self, sid: int) -> str:
        """Spell description as html; '' when the spell has none or does not exist (the client skips the line)."""
        if sid not in self._text:
            r = self.spells.get(sid)
            raw = self._spell_tokens((r or {}).get('spell_desc_enus') or '', sid)
            self._text[sid] = rich(self.te.resolve_spell_text(raw, sid, self.sc._db()['ctx']) if raw else '')
        return self._text[sid]

    def _spell_tokens(self, raw: str, sid: int) -> str:
        """The tokens talent_export's resolver leaves alone: $z, $r, $q, a value token without its effect number
        ($18191s = effect 1), $d inside ${...}, and the level functions ($max, $COND...) at level 80."""
        if '$' not in raw:
            return raw
        ctx = self.sc._db()['ctx']
        seconds = lambda i: f'{(ctx.get(i, {}).get("duration") or 0) / 1000:g}'  # noqa: E731
        level = lambda t: re.sub(r'\$(?:pl|PL)\b', str(LEVEL), t)  # noqa: E731

        def formula(m):
            body = re.sub(r'\$(\d*)[dD]\b', lambda d: seconds(int(d[1] or sid)), m[1])
            calc = re.sub(r'\$(max|min|floor|cond|gt|lt)\b', lambda f: f[1].lower(), level(body), flags=re.I)
            names = set(re.findall(r'[A-Za-z_]\w*', calc))
            if names and names <= set(_FUNCS) and re.fullmatch(r'[\w\s().,+*/-]+', calc):
                return f'{eval(calc, {"__builtins__": {}}, _FUNCS):.{int(m[2] or 0)}f}'
            return '${' + body + '}' + (f'.{m[2]}' if m[2] else '')
        raw = re.sub(r'\$\{([^{}]*)\}(?:\.(\d))?', formula, raw)
        raw = re.sub(r'\$(\d*)([sSmMoOtTaA])(?![A-Za-z0-9<])', r'$\1\g<2>1', raw)
        raw = re.sub(r'\$(\d*)[qQ]([123])', lambda m: str(abs(
            (self.craft.get(int(m[1] or sid)) or {}).get(f'effect_misc_value_a_{m[2]}') or 0)), raw)
        raw = re.sub(r'\$[rR](?![A-Za-z0-9])', lambda m: f'{self.sc._range_yd(self.spells[sid]["range_raw"]):g}', raw)
        if not 0 < (ctx.get(sid, {}).get('duration') or 0) <= 100_000_000:
            raw = re.sub(r'\$[dD](?![A-Za-z0-9])', 'until cancelled', raw)
        return re.sub(r'\$[zZ](?![A-Za-z0-9])', 'your home', raw)

    def icon(self, r: dict) -> str:
        return self.icons.get(r['displayid']) or 'INV_Misc_QuestionMark'

    def link(self, entry: int, cls: str = '') -> str:
        r = self.items.get(entry)
        if not r:
            return f'Item #{entry}'
        return f'<a class="{cls or "q%d" % r["Quality"]}" href="/db/item/{entry}.html">{esc(r["name"])}</a>'

    def kind(self, r: dict) -> str:
        """'Armor / Plate' for breadcrumbs, facts and search."""
        sub = self.subclasses.get((r['class'], r['subclass']))
        name = (sub['verbose'] or sub['name']) if sub else ''
        base = self.classes.get(r['class']) or f'Class {r["class"]}'
        return f'{base} / {name}' if name and name != base else base

    def side(self, r: dict) -> str:
        m = r['AllowableRace']
        if r['FlagsExtra'] & 1 or (m > 0 and m & HORDE_RACES and not m & ALLIANCE_RACES):
            return 'Horde'
        if r['FlagsExtra'] & 2 or (m > 0 and m & ALLIANCE_RACES and not m & HORDE_RACES):
            return 'Alliance'
        return ''

    # ------------------------------------------------------------------ tooltip, in the client's order

    def tooltip(self, entry: int, nested: bool = False) -> List[Line]:
        r = self.items[entry]
        out: List[Line] = []
        add = lambda left, cls='', right='': out.append((left, right, cls))  # noqa: E731
        name = self.link(entry) if nested else esc(r['name'])
        add(name, f'q{r["Quality"]} name')
        if r['Flags'] & F_HEROIC:
            add('Heroic', 'green')
        if r['Flags'] & F_SIGNABLE:
            add('&lt;Right Click for Details&gt;', 'green')
        self._bind_lines(r, add)
        self._lock_lines(r, add)
        dist = self.ssd.get(r['ScalingStatDistribution']) if r['ScalingStatValue'] else None
        level = max(min(max(LEVEL, r['RequiredLevel']), dist[21]) if dist else LEVEL, 1)
        values = self.ssv.get(level) if r['ScalingStatValue'] else None
        self._type_lines(r, add)
        self._damage_lines(r, add, values)
        self._stat_lines(r, add, values, dist)
        self._socket_lines(r, add)
        if r['MaxDurability']:
            add(f'Durability {r["MaxDurability"]} / {r["MaxDurability"]}')
        if r['duration']:
            add(f'Duration: {expires(r["duration"])}')
        if r['HolidayId']:
            add(f'Requires {esc(self.holidays.get(r["HolidayId"], "UNKNOWN"))}')
        self._race_class_lines(r, add)
        if dist:
            add(f'Requires level {max(r["RequiredLevel"], 1)} to {dist[21]} ({level})')
        elif r['RequiredLevel'] > 1:
            add(f'Requires Level {r["RequiredLevel"]}')
        if r['class'] in (2, 4, 5, 6):
            add(f'Item Level {r["ItemLevel"]}')
        self._requirement_lines(r, add)
        self._equip_stat_lines(r, add, values, dist)
        recipe = self._spell_lines(r, add, nested)
        self._set_lines(r, add)
        if not recipe and r['description']:
            add(f'"{rich(r["description"])}"', 'yellow wrap')
        if not nested:
            if r['Flags'] & F_OPENABLE:
                add('&lt;Right Click to Open&gt;', 'green')
            elif r['PageText']:
                add('&lt;Right Click to Read&gt;', 'green')
            if r['SellPrice']:
                add(f'Sell Price: {coins(r["SellPrice"])}')
        return out

    def _bind_lines(self, r, add):
        if r['area'] in self.areas:
            add(esc(self.areas[r['area']]))
        if r['Map'] in self.maps and r['Map']:
            add(esc(self.maps[r['Map']]))
        if r['Flags'] & F_CONJURED:
            add('Conjured Item')
        if r['bonding'] and r['class'] != 10:
            text = 'Binds to account' if r['Flags'] & F_ACCOUNT else BOND.get(r['bonding'])
            if text:
                add(text)
        if r['class'] != 10:
            limit = self.limits.get(r['ItemLimitCategory'])
            if r['Flags'] & F_UNIQUE_EQUIPPED:
                add('Unique-Equipped')
            elif r['maxcount'] > 0:
                add('Unique' if r['maxcount'] == 1 else f'Unique ({r["maxcount"]})')
            elif limit:
                add(f'Unique{"-Equipped" if limit["flags"] & 1 else ""}: {esc(limit["name"])} ({limit["quantity"]})')
        if r['startquest']:
            add('This Item Begins a Quest')

    def _lock_lines(self, r, add):
        lock = self.locks.get(r['lockid'])
        if not lock:
            return
        types, index, skill = lock[:8], lock[8:16], lock[16:24]
        add('Encrypted' if 20 in index else 'Locked', 'red')
        for t, i, s in zip(types, index, skill):
            if t == 2:
                add(f'Requires {esc(self.lock_types.get(i, "UNKNOWN"))} ({s})')
                return
            if t == 1:
                add(f'Requires {self.link(i)}')
                return

    def _type_lines(self, r, add):
        inv, sub = r['InventoryType'], self.subclasses.get((r['class'], r['subclass']))
        if inv == 18:
            if sub and sub['name']:
                add(f'{r["ContainerSlots"]} Slot {esc(sub["name"])}')
            return
        if r['class'] == 16:
            for k in range(1, 6):
                s = self.craft.get(r[f'spellid_{k}'])
                for j in (1, 2, 3):
                    if s and s[f'effect_{j}'] == 74 and s[f'effect_misc_value_a_{j}'] in self.glyphs:
                        add('Minor Glyph' if self.glyphs[s[f'effect_misc_value_a_{j}']] else 'Major Glyph', 'glyph')
            return
        kind = esc(sub['name']) if sub and inv != 16 and not sub['display_flags'] & 1 and sub['name'] else ''
        slot = 'Projectile' if r['class'] == 6 else (SLOT[inv] if inv < len(SLOT) else '')
        if slot:
            add(slot, '', kind)
        elif kind:
            add(kind)

    def _damage_lines(self, r, add, values):
        speed = f'Speed {r["delay"] / 1000:.2f}'
        flag = r['ScalingStatValue'] & 0x7E00
        if flag and values:
            col, var = SSV_DPS.get(flag, (None, 0))
            dps = values[col] if col else 0
            lo, hi = (dps * f * (r['delay'] / 1000 if r['delay'] else 1) for f in (1 - var, 1 + var))
            add(f'{int(lo + 1e-4)} - {int(hi + 1e-4)} Damage', '', speed)
            total, first = (lo + hi) / 2, False
        else:
            total, first = 0.0, True
            for k in (1, 2):
                a, b = float(r[f'dmg_min{k}']), float(r[f'dmg_max{k}'])
                lo, hi = int(a - .99995 if a <= 0 else a), int(b + .99995 if b > 0 else b)
                if not lo and not hi:
                    continue
                t = r[f'dmg_type{k}']
                school = f'{SCHOOL[t]} ' if 0 < t < 7 else ''
                if r['class'] == 6:
                    text = f'{"Adds" if first else "+"} {(lo + hi) / 2:g} {school}damage per second'
                else:
                    text = ('' if first else '+' if school else '+ ') + (f'{lo}' if lo == hi else f'{lo} - {hi}') + f' {school}Damage'
                add(text, '', speed if first and r['class'] == 2 else '')
                first = False
                total += (a + b) / 2
        if not first and r['class'] == 2 and r['delay']:
            add(f'({total / (r["delay"] / 1000):.1f} damage per second)')

    def _budget(self, r, values) -> int:
        col = SSV_BUDGET.get(r['ScalingStatValue'] & 0x4001F)
        return values[col] if values and col else 0

    def _stats(self, r, values, dist) -> List[Tuple[int, int]]:
        if not r['ScalingStatValue']:
            return [(r[f'stat_type{k}'], r[f'stat_value{k}']) for k in range(1, 11) if r[f'stat_value{k}']]
        if not dist:
            return []
        budget = self._budget(r, values)
        return [(t, v) for t, b in zip(dist[1:11], dist[11:21]) if b and (v := int(budget * b / 10000))]

    def _stat_lines(self, r, add, values, dist):
        flag = r['ScalingStatValue'] & 0xF801E0
        if flag:
            add(f'{values[SSV_ARMOR[flag]] if values and flag in SSV_ARMOR else 0} Armor')
        elif r['armor']:
            add(f'{r["armor"]} Armor', 'green' if r['ArmorDamageModifier'] > 0 else '')
        if r['block']:
            add(f'{r["block"]} Block')
        stats = self._stats(r, values, dist)
        for want in PRIMARY_ORDER:
            v = next((v for t, v in stats if t == want), 0)
            if v:
                add(f'{v:+d} {STAT_SIGNED[want]}')
        res = [r[c] or 0 for c in ('holy_res', 'fire_res', 'nature_res', 'frost_res', 'shadow_res', 'arcane_res')]
        if len(set(res)) == 1:
            if res[0]:
                add(f'{res[0]:+d} to All Resistances')
        else:
            for school, v in list(zip(SCHOOL[1:], res))[1:]:
                if v:
                    add(f'{v:+d} {school} Resistance')

    def _socket_lines(self, r, add):
        for k in (1, 2, 3):
            for bit, colour in SOCKETS:
                if r[f'socketColor_{k}'] & bit:
                    add(f'<i class="sock {colour.lower()}"></i>{colour} Socket', 'grey')
                    break
        bonus = self.enchants.get(abs(r['socketBonus'])) if r['socketBonus'] else None
        if bonus:
            add(f'Socket Bonus: {rich(bonus["name"])}', 'grey')
        if r['RandomProperty'] or r['RandomSuffix']:
            add('&lt;Random enchantment&gt;', 'green')
        gem = self.enchants.get(abs(self.gems.get(r['GemProperties']) or 0)) if r['GemProperties'] else None
        if gem:
            add(rich(gem['name']))
            for text in self._gem_condition(gem):
                add(text, 'ind')

    def _gem_condition(self, enchant) -> List[str]:
        rec = self.conditions.get(enchant['cond']) if enchant['src'] else None
        if not rec:
            return []
        # packed 64-byte record: id, left colour[5], left count[5] (unused), operator[5], right colour[5], count[5], more[5]
        lt, op, rt, operand, logic = rec[4:9], rec[29:34], rec[34:39], struct.unpack_from('<5i', rec, 39), rec[59:64]
        out = []
        for i in range(5):
            a, b, v, o = GEM_COLOUR.get(lt[i], 'UNKNOWN'), GEM_COLOUR.get(rt[i], 'UNKNOWN'), operand[i], op[i]
            if rt[i]:
                text = {0: f'an equal number of {a} and {b} gems', 1: f'a different number of {a} and {b} gems',
                        2: f'more {b} gems than {a} gems', 3: f'more {a} gems than {b} gems',
                        4: f'at least as many {b} gems as {a} gems', 5: f'at least as many {a} gems as {b} gems'}.get(o)
            else:
                v += o in (3, 4)
                word = {0: 'exactly', 1: 'any number but', 2: 'less than', 3: 'at least', 4: 'less than', 5: 'at least'}.get(o)
                text = f'{word} {v} {a} gem{"" if v == 1 else "s"}' if word else None
            if text:
                out.append(f'Requires {text}')
            if not logic[i]:
                break
        return out

    def _race_class_lines(self, r, add):
        rm, cm = r['AllowableRace'], r['AllowableClass']
        races = [n for i, n in self.races.items() if rm >> (i - 1) & 1]
        classes = [n for i, n in self.player_classes.items() if cm >> (i - 1) & 1]
        if (rm - 1) & rm or (cm - 1) & cm:
            if races and len(races) < len(self.races):
                add(f'Races: {esc(", ".join(races))}')
            if classes and len(classes) < len(self.player_classes):
                add(f'Classes: {esc(", ".join(classes))}')
        elif races or classes:
            add(f'{esc(" ".join(races[:1] + classes[:1]))} Only')

    def _requirement_lines(self, r, add):
        if r['RequiredSkill']:
            skill = esc(self.skills.get(r['RequiredSkill'], 'UNKNOWN'))
            if r['Flags'] & F_PROSPECT:
                add('Prospectable')
            elif r['Flags'] & F_MILL:
                add('Millable')
            else:
                add(f'Requires {skill}' + (f' ({r["RequiredSkillRank"]})' if r['RequiredSkillRank'] else ''))
        if r['requiredspell'] in self.spells:
            add(f'Requires {esc(self.spells[r["requiredspell"]]["spell_name_enus"])}')
        if r['requiredhonorrank']:
            horde, ally = PVP_RANK.get(r['requiredhonorrank'], ('UNKNOWN', 'UNKNOWN'))
            side = self.side(r)
            add('Requires ' + (horde if side == 'Horde' or horde == ally else ally if side == 'Alliance' else f'{ally} / {horde}'))
        if r['RequiredCityRank']:
            add(f'Requires {esc(PVP_MEDAL.get(r["RequiredCityRank"], "UNKNOWN"))}')
        if r['RequiredReputationFaction']:
            rank = r['RequiredReputationRank']
            add(f'Requires {esc(self.factions.get(r["RequiredReputationFaction"], "UNKNOWN"))} - '
                f'{STANDING[rank] if rank < 8 else rank}')

    def _equip_stat_lines(self, r, add, values, dist):
        for t, v in self._stats(r, values, dist):
            if t in STAT_EQUIP:
                add('Equip: ' + STAT_EQUIP[t] % v, 'green')
        if r['ScalingStatValue'] & 0x8000 and values and values[SSV_SPELL_POWER]:
            add('Equip: ' + STAT_EQUIP[45] % values[SSV_SPELL_POWER], 'green')

    def _spell_lines(self, r, add, nested) -> bool:
        """'Use:' / 'Equip:' / 'Chance on hit:' lines, and for a recipe the made item and its reagents."""
        recipe = False
        for k in range(1, 6):
            sid, trig = r[f'spellid_{k}'], r[f'spelltrigger_{k}']
            if sid <= 0 or sid not in self.spells:
                continue
            text = self.spell_text(sid)
            if not text and trig != 6:
                continue
            if trig == 0:
                cd = r[f'spellcooldown_{k}']
                if cd < 0:
                    s = self.spells[sid]
                    cd = 0 if r[f'spellcategorycooldown_{k}'] >= 0 else max(s['recovery_time'] or 0, s['category_recovery_time'] or 0)
                text = f'Use: {text}' + (f' ({cooldown(cd)} Cooldown)' if cd >= 1000 else '')
            elif trig == 6:
                text, recipe = f'Use: {rich(r["description"])}', True
            else:
                text = {1: 'Equip: ', 2: 'Chance on hit: '}.get(trig, '') + text
            spell = self.craft.get(sid)
            made = spell if trig == 6 else self.craft.get(spell['effect_trigger_spell_1']) if spell and spell['effect_1'] == 36 else None
            if made and not (made['effect_1'] in (24, 157, 59) and made['effect_item_type_1'] in self.items):
                made = None
            add(text, 'wrap' + ('' if made else ' green'))
            charges = abs(r[f'spellcharges_{k}'])
            if r[f'spellcharges_{k}'] not in (0, -1):
                add(f'{charges} Charge{"" if charges == 1 else "s"}')
            if made and not nested:
                add('', 'gap')
                for line in self.tooltip(made['effect_item_type_1'], nested=True):
                    out_left, out_right, cls = line
                    add(out_left, cls, out_right)
                need = [self.link(made[f'reagent_{j}'], 'plain')
                        + (f' ({made[f"reagent_count_{j}"]})' if made[f'reagent_count_{j}'] > 1 else '')
                        for j in range(1, 9) if (made[f'reagent_{j}'] or 0) > 0]
                if need:
                    add('', 'gap')
                    add(f'Requires {", ".join(need)}', 'wrap')
        return recipe

    def _set_lines(self, r, add):
        s = self.sets.get(r['itemset'])
        if not s:
            return
        members = [s[f'item_{k}'] for k in range(1, 18) if s[f'item_{k}']]
        add('', 'gap')
        add(f'{esc(s["name_enus"])} (0/{len(members)})', 'yellow')
        if s['req_skill_id']:
            add(f'Requires {esc(self.skills.get(s["req_skill_id"], "UNKNOWN"))}'
                + (f' ({s["req_skill_rank"]})' if s['req_skill_rank'] else ''))
        for e in members:
            if e in self.items:
                add(self.link(e, 'grey'), 'grey ind')
            elif e in self.set_names:
                add(esc(self.set_names[e]), 'grey ind')
        add('', 'gap')
        for count, _, sid in sorted((s[f'effect_item_count_{k}'], k, s[f'effect_spell_id_{k}']) for k in range(1, 9)):
            if sid in self.spells:
                add(f'({count}) Set: {self.spell_text(sid)}', 'grey wrap')

    # ------------------------------------------------------------------ page

    def facts(self, entry: int) -> List[Tuple[str, str]]:
        r = self.items[entry]
        rows = [('Quality', QUALITY.get(r['Quality'], str(r['Quality']))), ('Type', esc(self.kind(r))),
                ('Item level', str(r['ItemLevel']))]
        if (side := self.side(r)):
            rows.append(('Side', f'<span class="tag {side.lower()}">{side}</span>'))
        if (r['stackable'] or 1) > 1:
            rows.append(('Stacks to', f'{r["stackable"]:,}' if r['stackable'] < 2147483647 else 'No limit'))
        if r['BuyPrice'] > 0:
            rows.append(('Buy price', coins(r['BuyPrice']) + (f' for {r["BuyCount"]}' if r['BuyCount'] > 1 else '')))
        rows.append(('Sell price', coins(r['SellPrice']) if r['SellPrice'] else 'Cannot be sold'))
        if r['TotemCategory'] in self.totems:
            rows.append(('Tool', esc(self.totems[r['TotemCategory']])))
        if r['class'] in (2, 4) and r['Quality'] in (2, 3, 4):
            rows.append(('Disenchanting', f'Enchanting ({max(r["RequiredDisenchantSkill"], 1)})'
                         if r['DisenchantID'] and r['RequiredDisenchantSkill'] >= 0 else 'Not possible'))
        rows.append(('Origin', 'Custom, made for Zeppelin' if entry in self.custom else 'Stock 3.3.5a item'))
        return rows

    def tooltip_html(self, entry: int) -> str:
        rows = []
        for left, right, cls in self.tooltip(entry):
            c = f' class="{cls}"' if cls else ''
            rows.append(f'<div{c}>{left}<b>{right}</b></div>' if right else f'<div{c}>{left}</div>')
        return '<div class="tt">' + ''.join(rows) + '</div>'

    def page(self, entry: int) -> str:
        from lib.zepdb import PUBLIC_BASE_URL, SITE_PATH, _page
        r = self.items[entry]
        icon = self.icon(r)
        tag = '<span class="tag custom">Custom</span>' if entry in self.custom else ''
        facts = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in self.facts(entry))
        body = (f'<div class="crumbs"><a href="{SITE_PATH}item/">Items</a> / {esc(self.kind(r))}</div>'
                f'<article class="card"><h1 class="q{r["Quality"]}">{esc(r["name"])}</h1>{tag}'
                f'<div class="item"><img class="ico l" src="{SITE_PATH}icons/{esc(icon)}.png" alt="">'
                f'{self.tooltip_html(entry)}<table class="facts">{facts}</table></div>'
                f'{self.sources.html(entry)}<p class="id">Item #{entry}</p></article>')
        text = [plain(f'{a} {b}') for a, b, cls in self.tooltip(entry)[1:] if a]
        desc = ('Custom item. ' if entry in self.custom else '') + ' · '.join(t for t in text if t)
        url = f'{PUBLIC_BASE_URL}{SITE_PATH}item/{entry}.html'
        return _page(r['name'], body, depth=1, canonical=url, og={
            'type': 'article', 'title': r['name'], 'description': desc if len(desc) < 300 else desc[:297] + '...',
            'url': url, 'image': f'{PUBLIC_BASE_URL}{SITE_PATH}icons/{icon}.png'})

    def index(self) -> str:
        """Totals per class and quality. The browsable lists are a later part (ACF-258, Items part 3)."""
        from lib.zepdb import PUBLIC_BASE_URL, SITE_PATH, _page
        counts: Dict[int, List[int]] = {}
        for r in self.items.values():
            counts.setdefault(r['class'], [0] * 8)[min(r['Quality'], 7)] += 1
        head = ''.join(f'<th class="q{q}">{QUALITY[q]}</th>' for q in range(8))
        rows = ''.join(f'<tr><th>{esc(self.classes.get(c, c))}</th>' + ''.join(f'<td>{n or ""}</td>' for n in counts[c])
                       + f'<td>{sum(counts[c]):,}</td></tr>' for c in sorted(counts))
        body = (f'<h1>Items</h1><p class="desc">{len(self.items):,} items, {len(self.custom):,} of them custom. '
                f'Search by name or number at the top.</p><div class="scroll"><table class="counts"><tr><th></th>{head}'
                f'<th>All</th></tr>{rows}</table></div>')
        return _page('Items', body, depth=1, og={
            'type': 'website', 'title': 'Items', 'description': f'All {len(self.items):,} items on Zeppelin.',
            'url': f'{PUBLIC_BASE_URL}{SITE_PATH}item/'})


def deploy(dest: Path) -> Dict[str, Any]:
    """Write dest/item/*.html. Returns totals, the search rows and the icon names the pages use."""
    data = Items()
    out = Path(dest) / 'item'
    out.mkdir(parents=True, exist_ok=True)
    have = {f.name for f in out.glob('*.html')}
    pages = {'index.html': data.index()}
    pages.update((f'{e}.html', data.page(e)) for e in data.items)
    written = size = 0
    for name, text in pages.items():
        raw = text.encode('utf-8')
        size += len(raw)
        f = out / name
        if name not in have or f.read_bytes() != raw:
            f.write_bytes(raw)
            written += 1
    stale = have - set(pages)
    for name in stale:
        (out / name).unlink()
    search = [['item', e, r['name'], data.icon(r), 'Custom' if e in data.custom else '', r['Quality']]
              for e, r in data.items.items()]
    return {'items': len(data.items), 'custom': len(data.custom), 'written': written, 'removed': len(stale),
            'bytes': size, 'search': search, 'icons': {data.icon(r) for r in data.items.values()}}
