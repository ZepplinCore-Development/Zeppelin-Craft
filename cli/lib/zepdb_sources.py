"""Where an item comes from and what it is for: the tables under the tooltip on the item pages (ACF-258C).

`ItemSources(items).html(entry)` returns the sections of one page. Spawn places, working quests, vendor prices and
learnable recipes come from the Collections source tracer (lib/collections_data.Sources); the loot maths is here.

Loot chance = the chance that one kill / opening gives the item at least once, as LootTemplate::Process rolls it:
  * a row without a group rolls on its own; a group gives one row: the explicit chances in table order, and what they
    leave over is shared by its Chance-0 rows;
  * a reference rolls its whole table MaxCount times.
  The rows are followed backwards from the item (a world drop table hangs on thousands of creatures, so expanding every
  creature forwards is far too big); items with the same rows share one result.
Left out of the chance: rows that need an aura (the bonus rolls of the profession tools). An item that only such a
row gives shows that row's chance with the note "with a bonus effect".

Traps:
  * Loot belongs to creature_template.lootid / pickpocketloot / skinloot, not to the creature's entry.
  * Rows the core skips at load (Chance 0 without a group, MinCount 0, Max < Min) never drop and are skipped here too.
  * LootMode bits other than 1 are hard modes that a boss script switches on; 32768 is the junk catch of fishing.
  * Dungeon versions of a creature (difficulty_entry_N) are shown under the normal creature, with the mode.
  * A quest that is disabled or that nobody gives is not a source; a creature without a spawn is listed last.
"""
from __future__ import annotations

import html
import math
from collections import defaultdict
from typing import Any, Dict, List, Tuple

MAX_ROWS = 100                          # rows per table; the heading always has the full number
TABLES = {'creature': 1, 'disenchant': 2, 'fishing': 3, 'gameobject': 4, 'item': 5, 'mail': 6, 'milling': 7,
          'pickpocketing': 8, 'prospecting': 9, 'reference': 10, 'skinning': 11, 'spell': 12}   # -> condition type
LOOT_COLUMN = {'creature': 'lootid', 'pickpocketing': 'pickpocketloot', 'skinning': 'skinloot'}
JUNK_MODE = 32768
DUNGEON_MODES = ('Normal', 'Heroic', 'Mythic', 'Mode 4')
RAID_MODES = ('10 Player', '25 Player', '10 Player Heroic', '25 Player Heroic')
SIDE = {'A': 'Alliance', 'H': 'Horde'}
STANDING = ['Hated', 'Hostile', 'Unfriendly', 'Neutral', 'Friendly', 'Honored', 'Revered', 'Exalted']
C_AURA, C_ITEM, C_REP, C_TEAM, C_SKILL, C_QUEST_DONE, C_QUEST, C_EVENT = 1, 2, 5, 6, 7, 8, 9, 12
C_CLASS, C_RACE, C_DIFFICULTY = 15, 16, 49

Hit = Tuple[float, int, int, tuple]     # chance 0-1, least, most, notes


def esc(s: Any) -> str:
    return html.escape('' if s is None else str(s), quote=True)


def percent(p: float) -> str:
    """0.1234 -> '12.3%'; two digits below 1%."""
    v = p * 100
    if v >= 99.95:
        return '100%'
    if v >= 1:
        return f'{v:.1f}'.replace('.0', '') + '%'
    return f'{v:.{1 - math.floor(math.log10(v))}f}'.rstrip('0').rstrip('.') + '%' if v > 0 else '0%'


def amount(lo: int, hi: int) -> str:
    return f'{lo}' if lo >= hi else f'{lo}-{hi}'


class ItemSources:
    def __init__(self, items):
        from lib.collections_data import Sources
        self.it = items                                     # zepdb_items.Items
        self.src = Sources(items.db)
        self._conditions()
        self._loot()
        self._recipes()
        self._trade()
        self._places: Dict[tuple, Any] = {}
        self._bases: Dict[int, Tuple[int, str]] = {}
        self._quests: Dict[int, Any] = {}
        self._tops: Dict[tuple, dict] = {}
        self._ref_items: Dict[int, dict] = {}
        self._drop_html: Dict[tuple, List[str]] = {}

    # ------------------------------------------------------------------ loading

    def _conditions(self):
        """(type, group, entry) -> (needs an aura, notes)."""
        rows = defaultdict(lambda: defaultdict(list))
        types = ','.join(str(t) for t in (*TABLES.values(), 23))
        for r in self.it.db.w('SELECT SourceTypeOrReferenceId t, SourceGroup g, SourceEntry i, ElseGroup e, '
                              'ConditionTypeOrReference c, ConditionValue1 v, ConditionValue2 v2, ConditionValue3 v3, '
                              f'NegativeCondition n FROM conditions WHERE SourceTypeOrReferenceId IN ({types})'):
            rows[(r['t'], r['g'], r['i'])][r['e']].append(r)
        self.cond: Dict[tuple, Tuple[bool, tuple]] = {}
        for key, groups in rows.items():
            aura = all(any(r['c'] == C_AURA and not r['n'] for r in g) for g in groups.values())
            texts = [self._group_texts(g) for g in groups.values()]
            if all(texts):                                  # a group without a text = a way in we cannot put in words
                notes = tuple(dict.fromkeys(' and '.join(t) for t in texts))
                self.cond[key] = (aura, (' or '.join(notes),))
            else:
                self.cond[key] = (aura, ())

    def _group_texts(self, rows) -> List[str]:
        """Notes of the conditions that must hold together; the progression stages among them become one span."""
        stages, rest = [], []
        for r in rows:
            (stages if r['c'] == C_QUEST_DONE and 66000 < r['v'] <= 66018 else rest).append(r)
        out = [t for r in rest if (t := self._cond_text(r))]
        first = max((r['v'] - 66000 for r in stages if not r['n']), default=0)      # stage N is reached: quest 66000 + N done
        end = min((r['v'] - 66000 for r in stages if r['n']), default=0)            # ... and over once that quest is done
        if first and end:
            out.insert(0, f'progression stage {first}' + (f' to {end - 1}' if end - 1 > first else ''))
        elif first:
            out.insert(0, f'from progression stage {first}')
        elif end:
            out.insert(0, f'before progression stage {end}')
        return out

    def _cond_text(self, r) -> str:
        c, v, no = r['c'], r['v'], r['n']
        s = self.src
        if c == C_TEAM:
            side = {469: 'Alliance', 67: 'Horde'}.get(v)
            if side and no:
                side = 'Horde' if side == 'Alliance' else 'Alliance'
            return f'{side} only' if side else ''
        if c == C_DIFFICULTY:
            return f'{"not " if no else ""}@mode{v}'
        if no:                                              # an aura, spell or map that must be absent is not named
            if c == C_QUEST_DONE:
                return f'before the quest {s.quest[v]["LogTitle"]} is done' if v in s.quest else ''
            if c == C_QUEST:
                return f'not while on the quest {s.quest[v]["LogTitle"]}' if v in s.quest else ''
            if c == C_EVENT:
                return f'not during {s.event[v]}' if v in s.event else ''
            if c == C_ITEM:
                name = (s.items.get(v) or {}).get('name')
                return f'without {name}' if name else ''
            if c == C_RACE:
                names = [n for i, n in self.it.races.items() if v >> (i - 1) & 1]
                return f'not for {", ".join(names)}' if names else ''
            return ''
        if c == C_REP and v in s.faction:
            rank = next((n for n in range(8) if r['v2'] >> n & 1), 0)
            return f'{s.faction[v]} {STANDING[rank]}'
        if c == C_SKILL:
            return s.skill_name.get(v, 'skill') + (f' {r["v2"]}' if r['v2'] > 1 else '')
        if c == C_QUEST_DONE:
            return f'after the quest {s.quest[v]["LogTitle"]}' if v in s.quest else 'after a quest'
        if c == C_QUEST:
            return f'on the quest {s.quest[v]["LogTitle"]}' if v in s.quest else 'on a quest'
        if c == C_EVENT:
            return f'during {s.event[v]}' if v in s.event else ''
        if c == C_CLASS:
            names = [n for i, n in self.it.player_classes.items() if v >> (i - 1) & 1]
            return ', '.join(names) if names else ''
        if c == C_RACE:
            names = [n for i, n in self.it.races.items() if v >> (i - 1) & 1]
            return ', '.join(names) if 0 < len(names) < len(self.it.races) else ''
        if c == C_ITEM:
            name = (s.items.get(v) or {}).get('name')
            return f'with {name}' if name else ''
        return ''

    def _loot(self):
        """Every loot row with its own chance: self.rows[(table, entry)] = [(item, reference, p, rolls, group, lo, hi, notes, aura)]"""
        self.rows: Dict[Tuple[str, int], List[tuple]] = defaultdict(list)
        self.direct, self.parents = defaultdict(list), defaultdict(list)      # item / reference -> [(key, row)]
        known = self.it.items
        for table, code in TABLES.items():
            tables = defaultdict(list)
            for r in self.it.db.w('SELECT Entry, Item, Reference, Chance, QuestRequired q, LootMode m, GroupId g, MinCount lo, '
                                  f'MaxCount hi FROM {table}_loot_template ORDER BY Entry, Item, Reference, GroupId'):
                if r['lo'] and (r['Reference'] or (r['Item'] in known and r['hi'] >= r['lo'])) and (r['Chance'] or r['g']):
                    tables[r['Entry']].append(r)
            for entry, rows in tables.items():
                # a row of a hard mode only is worked out under its own lowest mode
                by_mode = defaultdict(list)
                for r in rows:
                    by_mode[1 if r['m'] & 1 or not r['m'] else r['m'] & -r['m']].append(r)
                for mode, own in by_mode.items():
                    live = rows if len(by_mode) == 1 else [r for r in rows if (r['m'] or 1) & mode]
                    chance = self._chances(live)
                    for r in own:
                        aura, notes = self.cond.get((code, entry, r['Item'])) or (False, ())
                        if r['q'] and not r['Reference'] and not any(n.startswith('on the quest') for n in notes):
                            notes = ('on a quest that needs it',) + notes
                        if mode != 1:
                            notes += ('junk catch' if mode == JUNK_MODE else 'hard mode',)
                        ref = abs(r['Reference'])
                        row = (r['Item'], ref, chance[id(r)], r['hi'] if ref else 1, r['g'], r['lo'], r['hi'], notes, aura)
                        if row[2] <= 0 or not row[3]:
                            continue
                        self.rows[(table, entry)].append(row)
                        (self.parents[ref] if ref else self.direct[r['Item']]).append(((table, entry), row))

    @staticmethod
    def _chances(rows: List[dict]) -> Dict[int, float]:
        out, groups = {}, defaultdict(list)
        for r in rows:
            if r['g']:
                groups[r['g']].append(r)
            else:
                out[id(r)] = min(float(r['Chance']), 100.0) / 100
        for rs in groups.values():
            left = 100.0
            for r in rs:
                if r['Chance']:
                    got = left if r['Chance'] >= 100 else min(float(r['Chance']), left)
                    out[id(r)] = got / 100
                    left -= got
            equal = [r for r in rs if not r['Chance']]
            for r in equal:
                out[id(r)] = max(left, 0.0) / len(equal) / 100
        return out

    def _recipes(self):
        """Spells that make items or use reagents."""
        eff = ', '.join(f'effect_{n}, effect_item_type_{n}, effect_base_points_{n}, effect_die_sides_{n}' for n in (1, 2, 3))
        rea = ', '.join(f'reagent_{n}, reagent_count_{n}' for n in range(1, 9))
        self.recipe: Dict[int, dict] = {}
        self.makers, self.reagent_for = defaultdict(list), defaultdict(list)
        for r in self.it.db.d(f'SELECT id, spell_name_enus name, spell_subtext_enus sub, {eff}, {rea} FROM spell WHERE '
                              + ' OR '.join([f'effect_{n} IN (24, 66, 157)' for n in (1, 2, 3)]
                                            + [f'reagent_{n} > 0' for n in range(1, 9)])):
            made = {}
            for n in (1, 2, 3):
                if r[f'effect_{n}'] in (24, 66, 157) and r[f'effect_item_type_{n}'] in self.it.items:
                    base, die = r[f'effect_base_points_{n}'] or 0, r[f'effect_die_sides_{n}'] or 0
                    made[r[f'effect_item_type_{n}']] = (max(base + min(die, 1), 1), max(base + die, 1))
            need = [(r[f'reagent_{n}'], r[f'reagent_count_{n}']) for n in range(1, 9)
                    if (r[f'reagent_{n}'] or 0) > 0 and r[f'reagent_count_{n}']]
            line = next((ln for ln in self.src.lines.get(r['id'], ()) if ln['skill_line'] in self.src.profs),
                        next(iter(self.src.lines.get(r['id'], ())), None))
            self.recipe[r['id']] = {'id': r['id'], 'name': r['name'], 'sub': r['sub'], 'made': made, 'need': need, 'line': line}
            for i in made:
                self.makers[i].append(r['id'])
            for i, n in need:
                self.reagent_for[i].append((r['id'], n))

    def _trade(self):
        """Vendor rows with stock; what an item buys; quests that ask for an item."""
        w, s = self.it.db.w, self.src
        lists, self.sold = defaultdict(list), defaultdict(list)
        for r in w('SELECT entry, item, maxcount, ExtendedCost x FROM npc_vendor ORDER BY entry, slot'):
            lists[r['entry']].append(r)
        for npc, rows in lists.items():
            for r in rows:
                for q in (lists.get(-r['item'], ()) if r['item'] < 0 else (r,)):       # a negative item = that vendor's list
                    if q['item'] > 0:
                        self.sold[q['item']].append((npc, q['x'], q['maxcount'], None))
        for r in w('SELECT eventEntry e, guid, item, maxcount, ExtendedCost x FROM game_event_npc_vendor'):
            if r['e'] not in s.dead_event and r['guid'] in s.vendor_guid:
                self.sold[r['item']].append((s.vendor_guid[r['guid']], r['x'], r['maxcount'], s.event[r['e']]))
        self.buys = defaultdict(dict)                       # currency item -> {(item, its amount): first price}
        for item, rows in self.sold.items():
            if item in s.items:
                for x in {r[1] for r in rows if r[1]}:
                    price = s._price(item, x)
                    for cur, n, _ in price.get('cur', ()):
                        self.buys[cur][(item, n)] = price
        self.wanted = defaultdict(list)
        cols = ', '.join(f'RequiredItemId{n} i{n}, RequiredItemCount{n} c{n}' for n in range(1, 7))
        self.quest_level = {}
        for r in w(f'SELECT ID, QuestLevel, MinLevel, {cols} FROM quest_template'):
            self.quest_level[r['ID']] = r['QuestLevel'] if r['QuestLevel'] > 0 else r['MinLevel']
            for n in range(1, 7):
                if r[f'i{n}'] and r['ID'] in s.quest:
                    self.wanted[r[f'i{n}']].append((r['ID'], r[f'c{n}']))

    # ------------------------------------------------------------------ loot maths

    def tops(self, item: int) -> Dict[Tuple[str, int], Hit]:
        """{(table, entry): chance and amount} of every loot table, references followed, that gives the item."""
        rows = self.direct.get(item)
        if not rows:
            return {}
        sig = tuple((key, *row[1:]) for key, row in rows)
        if sig not in self._tops:
            out = self._climb([x for x in rows if not x[1][8]])
            for key, hit in self._climb(rows, True).items() if any(x[1][8] for x in rows) else ():
                if key not in out:
                    out[key] = (hit[0], hit[1], hit[2], hit[3] + ('with a bonus effect',))
            self._tops[sig] = out
        return self._tops[sig]

    def _climb(self, rows, aura: bool = False) -> Dict[Tuple[str, int], Hit]:
        refs, todo = set(), [key for key, _ in rows if key[0] == 'reference']        # reference tables involved
        while todo:
            key = todo.pop()
            if key not in refs:
                refs.add(key)
                todo += [k for k, row in self.parents.get(key[1], ()) if k[0] == 'reference' and (aura or not row[8])]
        parts = defaultdict(list)                           # table -> [(group, chance of this row giving it, lo, hi, notes)]
        for key, row in rows:
            parts[key].append((row[4], row[2], row[5], row[6], row[7]))
        waiting = {k: 0 for k in refs}
        for k in refs:
            for up, row in self.parents.get(k[1], ()):
                if up in waiting and (aura or not row[8]):
                    waiting[up] += 1
        ready = [k for k, n in waiting.items() if not n]
        while ready:
            key = ready.pop()
            p, lo, hi, notes = self._combine(parts.pop(key))
            for up, row in self.parents.get(key[1], ()):
                if row[8] and not aura:
                    continue
                parts[up].append((row[4], row[2] * (1 - (1 - p) ** row[3]), lo, hi, tuple(dict.fromkeys(row[7] + notes))))
                if up in waiting:
                    waiting[up] -= 1
                    if not waiting[up]:
                        ready.append(up)
        return {k: self._combine(v) for k, v in parts.items() if k[0] != 'reference'}

    @staticmethod
    def _combine(parts) -> Hit:
        """One table's rows for one item: rows of a group exclude each other, the rest are independent rolls."""
        if len(parts) == 1:
            return parts[0][1:]
        groups, miss = defaultdict(float), 1.0
        for g, p, *_ in parts:
            if g:
                groups[g] += p
            else:
                miss *= 1 - p
        for p in groups.values():
            miss *= 1 - min(p, 1.0)
        best = max(parts, key=lambda x: x[1])
        notes = best[4] if all(x[4] for x in parts) else ()             # one free way in: no condition to name
        return 1 - miss, min(x[2] for x in parts), max(x[3] for x in parts), notes

    def contents(self, key: Tuple[str, int], seen=()) -> Dict[int, Hit]:
        """{item: chance and amount} of one loot table, references followed (the forward direction)."""
        ref = key[1] if key[0] == 'reference' else None
        if ref is not None and ref in self._ref_items:
            return self._ref_items[ref]
        if key in seen:
            return {}
        parts = defaultdict(list)
        for item, r, p, rolls, g, lo, hi, notes, aura in self.rows.get(key, ()):
            if aura:
                continue
            if r:
                for i, (q, a, b, more) in self.contents(('reference', r), (*seen, key)).items():
                    parts[i].append((g, p * (1 - (1 - q) ** rolls), a, b, tuple(dict.fromkeys(notes + more))))
            else:
                parts[item].append((g, p, lo, hi, notes))
        out = {i: self._combine(v) for i, v in parts.items()}
        if ref is not None:
            self._ref_items[ref] = out
        return out

    # ------------------------------------------------------------------ cells

    def place(self, kind: str, entry: int):
        key = (kind, entry)
        if key not in self._places:
            self._places[key] = self.src.place(kind, entry)
        return self._places[key]

    @staticmethod
    def zones(place) -> str:
        if not place:
            return '<span class="n">Not in the world</span>'
        z = place['zones']
        text = (esc(', '.join(z[:3])) + (f' <span class="n">and {len(z) - 3} more</span>' if len(z) > 3 else '')
                if z else '<span class="n">No fixed place</span>')
        return text + (f' <span class="n">({esc(place["event"])})</span>' if place.get('event') else '')

    def _base(self, entry: int) -> Tuple[int, str]:
        """(normal creature, mode name) of a creature entry."""
        if entry not in self._bases:
            self._bases[entry] = self._find_base(entry)
        return self._bases[entry]

    def _find_base(self, entry: int) -> Tuple[int, str]:
        s = self.src
        base = s.base.get(entry, entry)
        b = s.creature[base]
        if not any(b[f'difficulty_entry_{k}'] for k in (1, 2, 3)):
            return base, ''
        n = next((k for k in (1, 2, 3) if entry != base and b[f'difficulty_entry_{k}'] == entry), 0)
        return base, self._modes(('creature', base))[n]

    def _modes(self, key) -> tuple:
        """Mode names of the map something stands on."""
        spawns = self.src.spawn[key[0]].get(key[1])
        m = self.src.maps.get(spawns[0]['map'] if spawns else self.src.credit_map.get(key[1], -1))
        if m:
            return RAID_MODES if m[1] == 2 else DUNGEON_MODES
        zones = (self.place(*key) or {}).get('zones') or []
        return RAID_MODES if any(n in zones[:1] and k == 2 for n, k in self.src.maps.values()) else DUNGEON_MODES

    def note(self, notes, names=DUNGEON_MODES) -> str:
        text = ', '.join(n for n in notes if n)
        for k, name in enumerate(names):
            text = text.replace(f'@mode{k}', name)
        return f'<span class="n">{esc(text)}</span>' if text else ''

    def name(self, entry: int, text: str) -> str:
        """A creature, object, quest or spell: plain text until those pages exist (ACF-258, later jobs)."""
        return f'{esc(text)} <span class="n">#{entry}</span>'

    def item(self, entry: int) -> str:
        r = self.it.items.get(entry)
        icon = f'<img class="ico s" src="/db/icons/{esc(self.it.icon(r))}.png" alt="" loading="lazy">' if r else ''
        return icon + self.it.link(entry)

    @staticmethod
    def side(s) -> str:
        return f'<span class="tag {SIDE[s].lower()}">{SIDE[s]}</span>' if s in SIDE else ''

    def price(self, item: int, x: int) -> str:
        from lib.zepdb_items import coins
        p, r = self.src._price(item, x), self.it.items[item]
        out = [coins(p['money'])] if p.get('money') else []
        out += [f'{p[k]:,} {word}' for k, word in (('honor', 'honor'), ('arena', 'arena points')) if p.get(k)]
        out += [f'{n:,} x {self.item(i)}' for i, n, _ in p.get('cur', ())]
        text = ' + '.join(out) or 'Free'
        if p.get('rating'):
            text += f' <span class="n">(arena rating {p["rating"]:,})</span>'
        return text + (f' <span class="n">for {r["BuyCount"]}</span>' if r['BuyCount'] > 1 else '')

    @staticmethod
    def table(anchor: str, title: str, head: List[str], rows: List[List[str]], total: int = 0) -> Tuple[str, str, str]:
        """(anchor, 'Title (n)', html); columns without any content are left out."""
        total = total or len(rows)
        keep = [i for i in range(len(head)) if any(r[i] for r in rows)]
        body = ''.join('<tr>' + ''.join(f'<td>{r[i]}</td>' for i in keep) + '</tr>' for r in rows)
        more = f'<p class="n">The first {len(rows):,} of {total:,} are shown.</p>' if total > len(rows) else ''
        return anchor, f'{title} ({total:,})', (
            f'<h2 id="{anchor}">{title} <span class="n">({total:,})</span></h2><div class="src"><table><tr>'
            + ''.join(f'<th>{head[i]}</th>' for i in keep) + f'</tr>{body}</table></div>{more}')

    # ------------------------------------------------------------------ sections

    def sections(self, entry: int) -> List[Tuple[str, str, str]]:
        out = self._loot_sections(entry)
        drops = [s for s in out if s[0] != 'disenchanted-from']
        rest = [s for s in out if s[0] == 'disenchanted-from']
        found = (drops + [self._vendors(entry)] + self._quest_sections(entry) + [self._crafted(entry), self._achievements(entry),
                                                                  self._start_kit(entry)]
                 + rest + [self._reagent(entry), self._currency(entry)] + self._content_sections(entry))
        return [s for s in found if s]

    def html(self, entry: int) -> str:
        parts = self.sections(entry)
        if not parts:
            return '<p class="n">No source or use found in the game data.</p>'
        jump = ''.join(f'<a href="#{a}">{t}</a>' for a, t, _ in parts) if len(parts) > 1 else ''
        return (f'<div class="jump">{jump}</div>' if jump else '') + ''.join(h for _, _, h in parts)

    def _loot_sections(self, item: int):
        tops = self.tops(item)
        if not tops:
            return []
        key = tuple((key, *row[1:]) for key, row in self.direct[item])
        if key in self._drop_html:
            return self._drop_html[key]
        by = defaultdict(list)
        for (table, e), hit in tops.items():
            by[table].append((e, hit))
        out = []
        for table, anchor, title in (('creature', 'dropped-by', 'Dropped by'), ('pickpocketing', 'pickpocketed-from', 'Pickpocketed from'),
                                     ('skinning', 'skinned-from', 'Gathered from')):
            if table in by:
                out.append(self._creatures(table, anchor, title, by[table]))
        if 'gameobject' in by:
            out.append(self._objects(by['gameobject']))
        if 'fishing' in by:
            rows = []
            for e, (p, lo, hi, notes) in sorted(by['fishing'], key=lambda x: (-x[1][0], x[0])):
                zone, name = self.src.area.get(e, (0, f'Zone #{e}'))
                parent = self.src.area.get(zone, (0, ''))[1] if zone and zone != e else ''
                rows.append([esc(name) + (f' <span class="n">{esc(parent)}</span>' if parent else ''), percent(p), amount(lo, hi), self.note(notes)])
            out.append(self.table('fished-in', 'Fished in', ['Water', 'Chance', 'Amount', 'Only'], rows[:MAX_ROWS], len(rows)))
        for table, anchor, title in (('item', 'contained-in', 'Contained in'), ('prospecting', 'prospected-from', 'Prospected from'),
                                     ('milling', 'milled-from', 'Milled from'), ('disenchant', 'disenchanted-from', 'Disenchanted from')):
            if table not in by:
                continue
            rows = []
            for e, hit in by[table]:
                for i in (self._disenchant_items(e) if table == 'disenchant' else (e,)):
                    if i in self.it.items:
                        rows.append((-hit[0], self.it.items[i]['name'], i, hit))
            rows.sort(key=lambda r: r[:3])
            if rows:
                out.append(self.table(anchor, title, ['Item', 'Level', 'Chance', 'Amount', 'Only'], [
                    [self.item(i), str(self.it.items[i]['ItemLevel']), percent(h[0]), amount(h[1], h[2]), self.note(h[3])]
                    for _, _, i, h in rows[:MAX_ROWS]], len(rows)))
        if 'spell' in by:
            rows = [[self.name(e, (self.src.spells.get(e) or {}).get('name') or 'Spell'), percent(h[0]), amount(h[1], h[2]), self.note(h[3])]
                    for e, h in sorted(by['spell'], key=lambda x: (-x[1][0], x[0]))]
            out.append(self.table('made-by-chance', 'Random result of', ['Spell', 'Chance', 'Amount', 'Only'], rows[:MAX_ROWS], len(rows)))
        self._drop_html[key] = out = [s for s in out if s]
        return out

    def _disenchant_items(self, loot: int) -> List[int]:
        if not hasattr(self, '_de'):
            self._de = defaultdict(list)
            for e, r in self.it.items.items():
                if r['DisenchantID'] and r['RequiredDisenchantSkill'] >= 0 and r['class'] in (2, 4) and r['Quality'] in (2, 3, 4):
                    self._de[r['DisenchantID']].append(e)
        return self._de.get(loot, [])

    def _creatures(self, table: str, anchor: str, title: str, found):
        merged: Dict[tuple, List[str]] = {}
        for loot, hit in found:
            for npc in self.src.lootid[LOOT_COLUMN[table]].get(loot, ()):
                base, mode = self._base(npc)
                merged.setdefault((base, hit), []).append(mode)
        rows = sorted(merged.items(), key=lambda x: (not self.place('creature', x[0][0]), -x[0][1][0],
                                                     self.src.creature[x[0][0]]['name'], x[0][0], x[1]))
        if not rows:
            return None
        order = {m: k for k, m in enumerate(DUNGEON_MODES + RAID_MODES)}
        cells = []
        for (base, (p, lo, hi, notes)), modes in rows[:MAX_ROWS]:
            c = self.src.creature[base]
            lv, how = self._creature_info(base), ''
            if table == 'skinning':
                how = 'Herbalism' if lv[1] & 0x100 else 'Mining' if lv[1] & 0x200 else 'Engineering' if lv[1] & 0x8000 else 'Skinning'
            names = self._modes(('creature', base)) if any('@mode' in n for n in notes) else DUNGEON_MODES
            cells.append([self.name(base, c['name']), lv[0], self.zones(self.place('creature', base)),
                          ', '.join(sorted({m for m in modes if m}, key=order.get)), how, percent(p), amount(lo, hi), self.note(notes, names)])
        return self.table(anchor, title, ['Creature', 'Level', 'Place', 'Mode', 'With', 'Chance', 'Amount', 'Only'], cells, len(rows))

    def _creature_info(self, entry: int) -> Tuple[str, int]:
        if not hasattr(self, '_levels'):
            self._levels = {r['entry']: (amount(r['a'], r['b']), r['f']) for r in self.it.db.w(
                'SELECT entry, minlevel a, maxlevel b, type_flags f FROM creature_template')}
        return self._levels[entry]

    def _objects(self, found):
        rows = []
        for loot, hit in found:
            for go in self.src.go_loot.get(loot, ()):
                rows.append((not self.place('gameobject', go), -hit[0], self.src.go[go]['name'], go, hit))
        rows.sort(key=lambda r: r[:4])
        if not rows:
            return None
        cells = []
        for _, _, name, go, (p, lo, hi, notes) in rows[:MAX_ROWS]:
            names = self._modes(('gameobject', go)) if any('@mode' in n for n in notes) else DUNGEON_MODES
            cells.append([self.name(go, name), self.zones(self.place('gameobject', go)), self._object_kind(go), percent(p),
                          amount(lo, hi), self.note(notes, names)])
        return self.table('found-in', 'Found in', ['Object', 'Place', 'With', 'Chance', 'Amount', 'Only'], cells, len(rows))

    def _object_kind(self, go: int) -> str:
        if not hasattr(self, '_go_lock'):
            self._go_lock = {r['entry']: r['Data0'] for r in self.it.db.w('SELECT entry, Data0 FROM gameobject_template WHERE type = 3')}
        if self.src.go[go]['type'] == 25:
            return 'Fishing'
        lock = self.it.locks.get(self._go_lock.get(go, 0))
        kinds = {2: 'Herbalism', 3: 'Mining', 1: 'Lockpicking'}
        return next((kinds[i] for t, i in zip(lock[:8], lock[8:16]) if t == 2 and i in kinds), '') if lock else ''

    def _vendors(self, item: int):
        rows = {}
        for npc, x, stock, event in self.sold.get(item, ()):
            c = self.src.creature.get(npc)
            if c:
                place = self.place('creature', npc)
                if event and place:
                    place = {**place, 'event': event}
                notes = (self.cond.get((23, npc, item)) or (0, ()))[1]
                rows[(not place, c['name'], npc, x)] = [
                    self.name(npc, c['name']), self.zones(place), self.side(self.src.npc_side(npc)), self.price(item, x),
                    f'{stock}' if stock else '', self.note(notes)]
        cells = [rows[k] for k in sorted(rows)]
        return self.table('sold-by', 'Sold by', ['Vendor', 'Place', 'Side', 'Price', 'Stock', 'Only'], cells[:MAX_ROWS], len(cells)) if cells else None

    def quest(self, q: int):
        if q not in self._quests:
            self._quests[q] = self.src.quest_source(q)
        return self._quests[q]

    def _quest_row(self, q: int, *cells):
        s = self.quest(q)
        if not s:
            return None
        by = esc(s['by']) + (f' <span class="n">{esc(", ".join(s["zones"][:2]))}</span>' if s['zones'] else '')
        name = self.name(q, s['name']) + (f' <span class="n">({esc(s["event"])})</span>' if s['event'] else '')
        return [name, str(self.quest_level.get(q, '')), self.side(s['side']), by, *cells]

    def _quest_sections(self, item: int):
        reward = self._reward_rows(item)
        needed = [r for q, n in sorted(self.wanted.get(item, ())) if (r := self._quest_row(q, str(n)))]
        begins = self.it.items[item]['startquest']
        starts = self.src.quest.get(begins)
        out = []
        if reward:
            out.append(self.table('reward-from', 'Quest reward', ['Quest', 'Level', 'Side', 'From', 'How', 'Amount'], reward[:MAX_ROWS], len(reward)))
        if starts:
            out.append(self.table('starts', 'Starts the quest', ['Quest', 'Level'], [
                [self.name(begins, starts['LogTitle']), str(self.quest_level.get(begins, ''))]]))
        if needed:
            out.append(self.table('needed-for', 'Needed for quests', ['Quest', 'Level', 'Side', 'From', 'Amount'], needed[:MAX_ROWS], len(needed)))
        return out

    def _reward_rows(self, item: int):
        if not hasattr(self, '_rewards'):
            self._rewards = defaultdict(list)
            cols = ', '.join([f'RewardItem{n} r{n}, RewardAmount{n} a{n}' for n in range(1, 5)]
                             + [f'RewardChoiceItemID{n} k{n}, RewardChoiceItemQuantity{n} b{n}' for n in range(1, 7)])
            for r in self.it.db.w(f'SELECT ID, StartItem, {cols} FROM quest_template ORDER BY ID'):
                if r['ID'] not in self.src.quest:
                    continue
                for how, a, b, top in (('Always', 'r', 'a', 5), ('One of a choice', 'k', 'b', 7)):
                    for n in range(1, top):
                        if r[f'{a}{n}']:
                            self._rewards[r[f'{a}{n}']].append((r['ID'], how, r[f'{b}{n}']))
                if r['StartItem']:
                    self._rewards[r['StartItem']].append((r['ID'], 'Given at the start', 1))
        found = list(self._rewards.get(item, ()))
        for (table, e), (p, lo, hi, _) in self.tops(item).items():
            if table == 'mail':
                how = 'By mail' + ('' if p > .999 else f' ({percent(p)})')
                found += [(q, how, amount(lo, hi)) for q in sorted(self.src.quest_mail.get(e, ()))]
        for sid in self.makers.get(item, ()):
            lo, hi = self.recipe[sid]['made'][item]
            found += [(q, 'By a spell at the end', amount(lo, hi)) for q in sorted(self.src.quest_spell.get(sid, ()))]
        return [r for q, how, n in found if (r := self._quest_row(q, how, str(n)))]

    def _achievements(self, item: int):
        found = [(a, 'By mail') for a in self.src.ach_item.get(item, ())]
        found += [(a, 'By mail') for (table, e) in self.tops(item) if table == 'mail' for a in self.src.ach_mail.get(e, ())]
        rows = []
        for a, how in dict.fromkeys(found):
            r = self.src.ach[a]
            rows.append([f'<a href="/db/achievement/{a}.html">{esc(r["name"])}</a>', self.side({1: 'A', 0: 'H'}.get(r['faction']))])
        return self.table('achievement', 'Achievement reward', ['Achievement', 'Side'], rows) if rows else None

    def _start_kit(self, item: int):
        """Classes (and their races) that are created with the item; race or class 0 = every one."""
        if not hasattr(self, '_kit'):
            self._kit = defaultdict(lambda: defaultdict(set))
            for r in self.it.db.d('SELECT * FROM charstartoutfit'):
                for n in range(1, 25):
                    if r[f'item_{n}'] > 0:
                        self._kit[r[f'item_{n}']][r['class']].add(r['race'])
            for r in self.it.db.w('SELECT raceMask, classMask, itemid FROM playercreateinfo_item WHERE amount > 0'):
                races = [i for i in self.it.races if r['raceMask'] >> (i - 1) & 1] if r['raceMask'] else [0]
                classes = [i for i in self.it.player_classes if r['classMask'] >> (i - 1) & 1] if r['classMask'] else [0]
                for c in classes:
                    self._kit[r['itemid']][c].update(races)
        rows = []
        for c, races in sorted(self._kit[item].items() if item in self._kit else ()):
            names = [self.it.races[i] for i in sorted(races) if i in self.it.races]
            if names or 0 in races:
                rows.append([esc(self.it.player_classes.get(c, 'Every class')), 'Every race' if 0 in races else esc(', '.join(names))])
        return self.table('start-kit', 'New characters start with it', ['Class', 'Race'], rows) if rows else None

    def _skill(self, sid: int) -> Tuple[str, str]:
        """('Alchemy (150)', who teaches it) of a recipe."""
        s, line = self.src, self.recipe[sid]['line']
        books = [i for i in dict.fromkeys(sorted(s.taught_by.get(sid, ()))) if i in self.it.items]
        trainers = [t for t in s.trainers.get(sid, ()) if t['c'] in s.spawn['creature']]
        ranks = [self.it.items[i]['RequiredSkillRank'] for i in books] + [t['rk'] for t in trainers]
        rank = max(line['min_skill_value'] if line and line['min_skill_value'] > 1 else 0, min(ranks, default=0))
        text = ''
        if line:
            text = esc(s.skill_name.get(line['skill_line'], '')) + (f' <span class="n">({rank})</span>' if rank > 1 else '')
        learn = ['Trainer'] if trainers else []
        learn += [self.item(i) for i in books[:3]] + ([f'<span class="n">and {len(books) - 3} more</span>'] if len(books) > 3 else [])
        if s.quest_teach.get(sid) and not learn:
            learn = ['Quest']
        if not learn and line and line['acquire_method'] in (1, 2):
            learn = ['With the skill']
        return text, ', '.join(learn)

    def _crafted(self, item: int):
        rows = []
        for sid in sorted(self.makers.get(item, ())):
            r, users = self.recipe[sid], [i for i in self.src.used_by.get(sid, ()) if i in self.it.items and i != item]
            if r['line']:
                skill, learn = self._skill(sid)
                need = ', '.join(f'{n} x {self.item(i)}' for i, n in r['need'])
                rows.append([self.name(sid, r['name'] + (f' ({r["sub"]})' if r['sub'] else '')), skill, need, learn, amount(*r['made'][item])])
            for i in users:
                need = ', '.join(f'{n} x {self.item(j)}' for j, n in r['need'] if j != i)
                rows.append([f'Use {self.item(i)}', '', need, '', amount(*r['made'][item])])
        from lib.collections_data import SCRIPT_ITEMS
        if SCRIPT_ITEMS.get(item) in self.it.items:
            rows.append([f'Use {self.item(SCRIPT_ITEMS[item])}', '', '', '', '1'])
        return self.table('created-by', 'Created by', ['Recipe', 'Skill', 'Reagents', 'Learned from', 'Amount'], rows[:MAX_ROWS], len(rows)) if rows else None

    def _reagent(self, item: int):
        rows = []
        for sid, n in self.reagent_for.get(item, ()):
            r = self.recipe[sid]
            if not r['line']:
                continue
            skill, learn = self._skill(sid)
            made = ', '.join(self.item(i) for i in r['made'])
            rows.append((skill, r['name'] or '', sid, [made or self.name(sid, r['name']), skill, str(n), learn]))
        rows.sort(key=lambda r: r[:3])
        return self.table('reagent-for', 'Reagent for', ['Makes', 'Skill', 'Amount', 'Learned from'], [r[3] for r in rows[:MAX_ROWS]], len(rows)) if rows else None

    def _currency(self, item: int):
        found = sorted(self.buys.get(item, {}), key=lambda k: (k[1], self.it.items[k[0]]['name'], k[0]))
        rows = [[self.item(i), str(self.it.items[i]['ItemLevel']), f'{n:,}'] for i, n in found[:MAX_ROWS]]
        return self.table('currency-for', 'Currency for', ['Item', 'Level', 'Amount'], rows, len(found)) if rows else None

    def _content_sections(self, item: int):
        r, out = self.it.items[item], []
        for table, e, anchor, title in (
                ('item', item, 'contains', 'Contains'), ('prospecting', item, 'prospects-into', 'Prospecting gives'),
                ('milling', item, 'mills-into', 'Milling gives'),
                ('disenchant', r['DisenchantID'] if item in self._disenchant_items(r['DisenchantID']) else 0, 'disenchants-into', 'Disenchanting gives')):
            if not e or (table, e) not in self.rows:
                continue
            found = sorted(self.contents((table, e)).items(), key=lambda x: (-x[1][0], self.it.items[x[0]]['name'], x[0]))
            if found:
                out.append(self.table(anchor, title, ['Item', 'Chance', 'Amount', 'Only'], [
                    [self.item(i), percent(p), amount(lo, hi), self.note(notes)] for i, (p, lo, hi, notes) in found[:MAX_ROWS]], len(found)))
        return out
