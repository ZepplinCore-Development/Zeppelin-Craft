"""ACF-248 Encounter Journal: generate ZepJournalData.lua for the native journal (ZepJournal.lua, zep-options).

Data model (all from live data, nothing hand-listed except the chest registry):
  instance   = one (map, LFGDungeons expansion) pair, so Naxxramas 40 (expansion 0) and Naxxramas 10/25 (expansion 2)
               are two journal instances. Name, level range and background art come from LFGDungeons; maps with no
               LFG row fall back to Map.dbc.
  encounter  = DungeonEncounter rows of that instance grouped by name across difficulties, ordered by the
               lowest difficulty's OrderIndex.
  creature   = per difficulty: difficulty 0 = the base boss (instance_encounters credit, else a creature of that
               name spawned on the map); difficulty d > 0 = base difficulty_entry_d, else a same-named creature
               spawned on the map with spawnMask bit d (custom Naxx40 351xxx bosses), else the encounter's own
               instance_encounters credit.
  loot       = creature_template.lootid (NOT entry: 935 creatures differ), direct rows + references, with the
               ACF-007 notability filter (section_mappings.json thresholds / white- and blacklist). Encounters whose
               reward is a chest take it from cli/lib/loot/data/encounter_chests.json (+ data/journal_chests.json).
  desc       = the story: retail's journal text, else data/journal_stories.txt (ours). Every boss and rare has one.
  places     = where a boss stands on the dungeon map (cli/lib/journal_places.py; bosses a script summons:
               data/journal_boss_places.json). --report lists a boss without a story or a place.
  extra      = instances with no DungeonEncounter rows (Naxxramas 40 = map 533 difficulty 2, Classic tier) are listed
               in data/journal_extra_instances.json: boss order, names and forced creatures.
  optional   = after the bosses, every other creature spawned on the map (game_event spawns left out: holiday bosses
               and vendors) that is rare / rare elite, or an elite whose own armour or weapon (dropped by no other
               creature there) is a blue+ at 10%+, gets its own entry (optional = true): Miner Johnson, Skul, the
               Violet Hold portal bosses.
  trash      = the remaining creatures' drops in one 'Trash' entry (trash = true) per instance, with a looser filter
               (_trash_notable: blue+ from 0.5%, recipes from 1%, no quest items or greens); boss loot left out.

  caches     = what is inside the cache items a boss drops, per class (cli/lib/journal_caches.py, ACF-007).

  text       = the retail Encounter Journal (wago.tools DB2 csv, cached in Zeppelin-Tools/wago-retail-cache/journal):
               instance lore, boss descriptions and ability sections, matched by map + boss name. Ability sections
               that name a spell take that spell's name, icon and description from OUR DBC (the retail client fills
               them from its own Spell table); sections whose spell we do not have are dropped.

Traps:
  * retail can hold two journal entries for one boss on one map (BRD 228 = original, 1301 = the 11.x revamp whose
    46xxxx spells we lack); the entry whose spells exist in our DBC wins.
  * retail Deadmines / Shadowfang Keep are the Cataclysm versions: only bosses that kept their name match.
  * Classic/TBC/WotLK raids have names but almost no text in retail (Ulduar and Black Temple are the exceptions).
  * instance_encounters ids above the stock range can collide with custom DungeonEncounter ids (entry 1001 credits
    Naxx40 Anub'Rekhan 351009, DungeonEncounter 1001 is SFK heroic Wolf Master Nandos). A credit is only trusted when
    the creature is named like the encounter or is spawned on the encounter's map.
  * Item names, quality and icons are baked into the data so the journal draws without item queries; tooltips still
    use the server (GameTooltip:SetHyperlink).
"""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymysql

from lib.atlasloot.loot_query import LootDatabase, ITEM_BLACKLIST, ITEM_WHITELIST, THRESHOLDS
from lib import boss_spells
from lib.dbc_utils import DBCConfig

CLI_DIR = Path(__file__).resolve().parent.parent
CHESTS_FILE = CLI_DIR / 'lib' / 'loot' / 'data' / 'encounter_chests.json'
EXTRA_CHESTS_FILE = CLI_DIR / 'data' / 'journal_chests.json'
STORIES_FILE = CLI_DIR / 'data' / 'journal_stories.txt'
EXTRA_INSTANCES_FILE = CLI_DIR / 'data' / 'journal_extra_instances.json'
DATA_REL = Path('Interface') / 'FrameXML' / 'ZepJournalData.lua'
RETAIL_DIR = Path('/workspace/project/Zeppelin-Tools/wago-retail-cache/journal')
RETAIL_TABLES = ('JournalInstance', 'JournalEncounter', 'JournalEncounterSection')
EXPANSIONS = ['Classic', 'Burning Crusade', 'Wrath of the Lich King']
HEROIC_AS_NORMAL = {631, 724}    # Icecrown Citadel, The Ruby Sanctum: no DungeonEncounter rows for 10/25 Player Heroic, no HEROIC in MapDifficulty
MAX_DIFF = 3
MAX_PLACES = 12                  # markers of one dungeon boss on its map


def _norm(name: str) -> str:
    return re.sub(r'[^a-z0-9]', '', (name or '').lower())


def _lua_str(s: str) -> str:
    return '"' + (s or '').replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


class _Db:
    def __init__(self):
        p = LootDatabase().connection_params
        self.world = pymysql.connect(**p)
        cfg = DBCConfig.from_env(CLI_DIR / '.env')
        self.dbc = pymysql.connect(host=cfg.host, port=int(cfg.port), user=cfg.user, passwd=cfg.password,
                                   db=cfg.live)
        self.original_db = cfg.original

    def q(self, conn, sql, args=None):
        cur = conn.cursor(pymysql.cursors.DictCursor)
        cur.execute(sql, args)
        rows = list(cur.fetchall())
        cur.close()
        return rows

    def w(self, sql, args=None):
        return self.q(self.world, sql, args)

    def d(self, sql, args=None):
        return self.q(self.dbc, sql, args)


def _notable(item: dict, chance: float) -> bool:
    """ACF-007 filter: what a loot browser shows (same thresholds as AtlasLoot)."""
    iid, q, cls, sub = item['entry'], item['Quality'], item['class'], item['subclass']
    if iid in ITEM_BLACKLIST:
        return False
    if iid in ITEM_WHITELIST or iid >= THRESHOLDS['custom_item_min_id']:
        return True
    if cls == 12:
        return chance >= THRESHOLDS['quest_item_min_chance'] or chance >= 100
    if cls == 15 and sub == 5:
        return True
    if cls == 9:
        return chance >= THRESHOLDS['recipe_min_chance']
    if q >= 4:
        return chance >= THRESHOLDS['epic_min_chance']
    if q == 3:
        return chance >= THRESHOLDS['rare_min_chance']
    if q == 2:
        return chance >= THRESHOLDS['uncommon_min_chance']
    return False


def _trash_notable(item: dict, chance: float) -> bool:
    """Trash drops are rarer than boss drops: blue or better from 0.5%, recipes from 1%, custom items always;
    no quest items or greens (those are kill-quest and filler drops)."""
    iid, q, cls = item['entry'], item['Quality'], item['class']
    if iid in ITEM_BLACKLIST:
        return False
    if iid in ITEM_WHITELIST or iid >= THRESHOLDS['custom_item_min_id']:
        return True
    if cls == 12:
        return False
    if cls == 9:
        return chance >= 1.0
    return q >= 3 and chance >= 0.5


class _Loot:
    """Loot table resolver over preloaded creature/gameobject/reference loot rows."""

    def __init__(self, db: _Db):
        self.db = db
        self.ref: Dict[int, List[dict]] = defaultdict(list)
        for r in db.w("SELECT Entry, Item, Reference, Chance, GroupId, MinCount, MaxCount "
                      "FROM reference_loot_template"):
            self.ref[r['Entry']].append(r)
        self.items: Dict[int, dict] = {}
        # item -> "one of these" pool of the last creature()/gameobject() call: (table, entry, GroupId)
        self.pool_of: Dict[int, tuple] = {}
        # Items shown on some difficulties only (CONDITION_DIFFICULTY_ID 49): (table kind, Entry, Item) -> difficulties
        self.gates: Dict[tuple, set] = defaultdict(set)
        kinds = {1: 'c', 4: 'g', 10: 'ref'}
        for r in db.w("SELECT SourceTypeOrReferenceId t, SourceGroup g, SourceEntry i, ConditionValue1 d FROM conditions "
                      "WHERE SourceTypeOrReferenceId IN (1, 4, 10) AND ConditionTypeOrReference = 49 "
                      "AND NegativeCondition = 0"):
            self.gates[(kinds[r['t']], r['g'], r['i'])].add(r['d'])

    @staticmethod
    def _group_chances(rows: List[dict]) -> List[Tuple[dict, float]]:
        """AzerothCore group maths: GroupId 0 rolls each row (Chance 0 = 100%); a group drops one row, its
        Chance-0 rows share what the explicit chances leave."""
        out = []
        groups = defaultdict(list)
        for r in rows:
            groups[r['GroupId']].append(r)
        for gid, rs in groups.items():
            if gid == 0:
                out += [(r, float(r['Chance']) or 100.0) for r in rs]
                continue
            explicit = sum(float(r['Chance']) for r in rs if r['Chance'] > 0)
            zero = [r for r in rs if r['Chance'] == 0]
            share = max(0.0, 100.0 - explicit) / len(zero) if zero else 0.0
            out += [(r, float(r['Chance']) if r['Chance'] > 0 else share) for r in rs]
        return out

    def resolve(self, rows: List[dict], scale: float = 1.0, depth: int = 0, table: tuple = (),
                picks: int = 1, difficulty: Optional[int] = None) -> Dict[int, float]:
        """item id -> drop chance (percent) from loot rows; references followed when they always roll
        (Chance >= 100, or Chance 0 outside a group: the ACF-007 rule that skips world-drop tables).
        Records in pool_of the items of a "one of these" pool: a group of 2+ item rows whose chances total
        90-110% (the ACF-007 AtlasLoot rule) in a table that always rolls; picks = how many times it rolls
        (a reference with MaxCount 2 = "two of these"), 0 when it may not roll at all.
        difficulty: leave out the items a difficulty condition hides there (chances stay as rolled)."""
        res: Dict[int, float] = {}
        if depth > 4:
            return res
        chances = self._group_chances(rows)
        totals, sizes = defaultdict(float), defaultdict(int)
        for r, ch in chances:
            if r['GroupId'] and r['Item'] > 0 and not r['Reference']:
                totals[r['GroupId']] += ch
                sizes[r['GroupId']] += 1
        for r, ch in chances:
            if r['Reference']:
                if not (r['Chance'] >= 100 or (r['Chance'] == 0 and r['GroupId'] == 0)):
                    continue
                rolls = max(1, r['MaxCount'] or 1)
                sub = self.resolve(self.ref.get(r['Reference'], []), 1.0, depth + 1, ('ref', r['Reference']),
                                   picks * rolls if ch >= 100 and (r['MinCount'] or 1) == rolls else 0, difficulty)
                for iid, c in sub.items():
                    p = min(100.0, c * rolls) * scale * min(ch, 100.0) / 100.0
                    res[iid] = max(res.get(iid, 0.0), p)
            elif r['Item'] > 0:
                gate = self.gates.get(table[:2] + (r['Item'],))
                if gate and difficulty is not None and difficulty not in gate:
                    continue
                p = min(100.0, ch) * scale
                res[r['Item']] = max(res.get(r['Item'], 0.0), p)
                g = r['GroupId']
                if g and picks and sizes[g] > picks and 90 <= totals[g] <= 110:
                    self.pool_of.setdefault(r['Item'], (table + (g,), picks))
        return res

    def creature(self, lootid: int) -> Dict[int, float]:
        self.pool_of = {}
        if not lootid:
            return {}
        return self.resolve(self.db.w("SELECT Item, Reference, Chance, GroupId, MinCount, MaxCount "
                                      "FROM creature_loot_template WHERE Entry=%s", (lootid,)), table=('c', lootid))

    def gameobject(self, go_entry: int, difficulty: Optional[int] = None) -> Dict[int, float]:
        self.pool_of = {}
        row = self.db.w("SELECT type, data1 FROM gameobject_template WHERE entry=%s", (go_entry,))
        if not row or row[0]['type'] != 3 or not row[0]['data1']:
            return {}
        return self.resolve(self.db.w("SELECT Item, Reference, Chance, GroupId, MinCount, MaxCount "
                                      "FROM gameobject_loot_template WHERE Entry=%s", (row[0]['data1'],)),
                            table=('g', row[0]['data1']), difficulty=difficulty)


def _load_chests() -> List[dict]:
    chests = []
    for f in (CHESTS_FILE, EXTRA_CHESTS_FILE):
        if f.exists():
            chests += [c for c in json.loads(f.read_text()).get('chests', []) if isinstance(c, dict)]
    return chests



def _retail_tables(refresh: bool = False) -> Dict[str, List[dict]]:
    """Retail journal tables, fetched once from wago.tools and cached as csv."""
    import csv
    RETAIL_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for t in RETAIL_TABLES:
        f = RETAIL_DIR / f'{t}.csv'
        if refresh or not f.exists():
            from lib import retail
            rows = list(retail._csv(t))
            with open(f, 'w', newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
        with open(f, newline='') as fh:
            out[t] = list(csv.DictReader(fh))
    return out


_SPELL_REF = re.compile(r'\$(?:/\d+;)?(\d+)[a-zA-Z]|\|Hspell:(\d+)|\$@spell(?:desc|tooltip)(\d+)')
_LINK = re.compile(r'\|H[^|]*\|h\[?([^\]|]*)\]?\|h')


_ABBREV = re.compile(r'(?:\b(?:Mr|Mrs|Ms|Dr|St|Lt|Sgt|Capt|Gen|Col|Jr|Sr|vs|No)|\b[A-Z])\.$')


def stories() -> Dict[str, str]:
    """journal_stories.txt: '<creature entry>' (rares) or '<map id>/<normalised boss name>' -> the story on its Overview page."""
    out = {}
    for n, line in enumerate(STORIES_FILE.read_text().splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        key, bar, txt = line.partition('|')
        m, slash, boss = key.strip().partition('/')
        key = f'{m}/{_norm(boss)}' if slash else m
        if not bar or not txt.strip() or key in out:
            raise ValueError(f'{STORIES_FILE.name}:{n}: no text, or a second one for {key}')
        out[key] = txt.strip()
    return out


def _sentences(txt: str) -> List[str]:
    """Split text into sentences; "Mr. Smite" / "Dr. Theolen" / "J. D." do not end one."""
    out = []
    for piece in re.split(r'(?<=[.!])\s+', txt):
        if out and _ABBREV.search(out[-1]):
            out[-1] += ' ' + piece
        else:
            out.append(piece)
    return out


# spells a boss casts that are plumbing, not mechanics
IGNORE_ABILITIES = {'Dual Wield', 'Attack', 'Auto Shot', 'Shoot', 'Throw', 'Kill Credit', 'Root Self', 'Stun Self',
                    'Stealth Detection', 'Despawn', 'Cosmetic', 'Dummy', 'Bonus Loot',
                    'Suicide', 'Full Heal', 'Greater Invisibility'}      # a script's exit or reset
PLUMBING_SPELL = re.compile(r'\bVisual\b|[(\[]DND[)\]]|\bCosmetic\b|\bSpawn Effect\b')
PLUMBING_NPC = re.compile(r'\b(dummy|trigger|bunny|invisible|stalker|target)\b', re.I)
# (effect, aura) pairs that say nothing about what a spell does: dummies, scripts, triggers, summons
EMPTY_SHAPES = {(3, 0), (77, 0), (64, 0), (32, 0), (28, 0), (56, 0), (140, 0), (6, 4), (6, 23), (6, 42), (6, 56)}
PLAYER_WORDS = re.compile(r'\b(?:you|your|Paladin|Mage|Warrior|Rogue|Priest|Druid|Shaman|Warlock|Hunter)\b')
SCHOOLS = {1: 'Physical', 2: 'Holy', 4: 'Fire', 8: 'Nature', 16: 'Frost', 32: 'Shadow', 64: 'Arcane'}


def _no_threshold(txt: str) -> str:
    """Retail text without the health it names: ours is in the timing line."""
    return re.sub(r'\b(?:When [^.,]*? reaches|At) [\d%, and]*% (?:remaining health|health remaining|health), (\w)',
                  lambda m: m.group(1).upper(), txt)


def _loose(name: str) -> str:
    """An ability name without what retail and we spell differently: "Summon Noxxion's Spawns" = "Summon Noxxion Spawn",
    "Summon Nether Charge" = "Nether Charges"."""
    words = re.sub(r"'s\b", '', (name or '').lower()).split()
    if len(words) > 1 and words[0] in ('summon', 'summons'):
        words = words[1:]
    return _norm(' '.join(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in words))


BOSS_SPELLS_FILE = CLI_DIR / 'data' / 'journal_boss_spells.json'


class _Text:
    """Retail journal text rendered against our DBC spells."""

    def __init__(self, db: _Db, refresh: bool = False):
        from lib import talent_export as te
        self.te = te
        t = _retail_tables(refresh)
        self.ji = {r['ID']: r for r in t['JournalInstance']}
        self.je_by_map = defaultdict(list)
        for e in t['JournalEncounter']:
            inst = self.ji.get(e['JournalInstanceID'])
            if inst:
                self.je_by_map[int(inst['MapID'])].append(e)
        self.sec = {r['ID']: r for r in t['JournalEncounterSection']}
        self.sec_by_enc = defaultdict(list)
        for r in t['JournalEncounterSection']:
            self.sec_by_enc[r['JournalEncounterID']].append(r)
        ids = set()
        for r in t['JournalEncounterSection']:
            if r['SpellID'] and r['SpellID'] != '0':
                ids.add(int(r['SpellID']))
            for a, b, c in _SPELL_REF.findall(r['BodyText_lang']):
                ids.add(int(a or b or c))
        self.spells = {}
        cur = db.dbc.cursor(pymysql.cursors.DictCursor)
        for chunk in _chunks(sorted(ids), 2000):
            cur.execute(f"SELECT id, spell_name_enus, spell_desc_enus, spell_tooltip_enus, spell_icon_id, range_index, "
                        f"{te._NUMERIC_COLS} FROM spell WHERE id IN ({','.join(map(str, chunk))})")
            for r in cur.fetchall():
                self.spells[r['id']] = r
        ranges = {r['id']: r['max_range_hostile'] for r in db.d("SELECT id, max_range_hostile FROM spellrange")}
        self.range_of = {sid: ranges.get(r['range_index']) or 0 for sid, r in self.spells.items()}
        icons = {r['id']: r['name'] for r in db.d("SELECT id, name FROM spellicon")}
        # SpellIcon names are full paths; the UI adds Interface\Icons\ itself
        self.icon_of = {sid: (icons.get(r['spell_icon_id']) or '').replace('/', '\\').split('\\')[-1]
                        for sid, r in self.spells.items()}
        self.ctx = te.build_spell_ctx(_DictCur(cur), self.spells)
        cur.close()
        self._db, self._te, self._icons = db, te, icons
        self.known_icons = {(v or '').lower().split('\\')[-1] for v in icons.values()}
        self.unresolved = 0
        self._stale = False
        self.dropped = 0
        self.partial = 0
        self.emptied = 0
        self.unresolved_samples = []
        self._by_id = None
        self.helper_casts: Dict[int, List[int]] = {}
        self.same_name: Dict[str, List[int]] = defaultdict(list)
        self.client_lacks: set = set()

    def render(self, raw: str, sid: int = 0) -> str:
        if not raw:
            return ''
        txt = raw.replace('$bullet;', '\u2022 ').replace('\r', '')
        # retail difficulty blocks "$[!2,4 In Heroic Difficulty ...$]": the text says which difficulty it is for
        txt = re.sub(r'\$\[!?[\d,]*', ' ', txt).replace('$]', ' ')
        txt = re.sub(r'\$@spell(?:desc|tooltip)(\d+)',
                     lambda m: self.spell_desc(int(m.group(1))), txt)
        txt = _LINK.sub(lambda m: m.group(1), txt)          # |Hspell:..|h[Name]|h -> Name (keeps the |c colour)
        txt = self.te.resolve_spell_text(txt, sid, self.ctx) or ''
        txt = re.sub(r'\$(\d*)([rRuUtT])(\d?)', lambda m: self._extra(m, sid), txt)
        if re.search(r'\$[\w/@<{]', txt):
            self.unresolved += 1
            if len(self.unresolved_samples) < 40:
                self.unresolved_samples.append(txt[:160])
            # drop the sentences we cannot fill; strip the token if that would leave nothing
            kept = [x for x in _sentences(txt) if not re.search(r'\$[\w/@<{]', x)]
            txt = ' '.join(kept) if kept else re.sub(r'\$\{[^}]*\}|\$[/\w@<>;]+', '', txt)
        # a token that resolved to nothing leaves "for ." / "by %": drop that sentence
        parts = _sentences(txt)
        kept = [x for x in parts if not re.search(r'\b(?:for|by|of|within|every|to|than|up to|deals|inflicting)\s*[.,;:%]', x)]
        if len(kept) != len(parts):
            self.emptied += 1
        txt = ' '.join(kept)
        # an amount that resolved to 0 or nothing: "inflicting 0 Physical damage", "to up to targets"
        txt = re.sub(r'\b(inflicting|dealing|deals|absorbing|heals? for)\s+0\s+', r'\1 ', txt)
        txt = re.sub(r'\bup to\s+(targets|enemies|players|allies)\b', r'\1', txt)
        return re.sub(r'[ \t]{2,}', ' ', txt).strip()

    def _known_sentences(self, raw: str) -> Optional[str]:
        """Body text without the sentences that reference spells we lack (retail-only mechanics);
        None when there was text and none of it survives."""
        if not raw:
            return raw
        parts = _sentences(raw)
        kept = [x for x in parts
                if all(int(a or b or c) in self.spells for a, b, c in _SPELL_REF.findall(x))]
        if len(kept) != len(parts):
            self.partial += 1
        return ' '.join(kept) if kept else None

    def _extra(self, m, self_id: int) -> str:
        """Tokens the talent resolver leaves: $r range, $U/$u max stacks, $t with no index or an index whose
        effect has no period (retail moved periods between effects)."""
        sid = int(m.group(1)) if m.group(1) else self_id
        ctx = self.ctx.get(sid)
        if not ctx:
            return m.group(0)
        k = m.group(2).lower()
        if k == 'r' and self.range_of.get(sid):
            return self.te._fmt_num(self.range_of[sid])
        if k == 'u' and ctx.get('stacks'):
            return str(ctx['stacks'])
        if k == 't':
            amps = ctx.get('amp') or {}
            ms = amps.get(int(m.group(3))) if m.group(3) else None
            ms = ms or next((v for v in amps.values() if v), None)
            if ms:
                return self.te._fmt_num(ms / 1000.0)
        return m.group(0)

    def retail_icon(self, fdid: str) -> str:
        """A retail icon FileDataID -> our icon name when the client ships an icon of that name, else ''."""
        if not fdid or fdid == '0':
            return ''
        if self._by_id is None:
            from lib import retail
            self._by_id = retail.listfile()[1]
        path = self._by_id.get(int(fdid), '')
        name = path.replace('/', '\\').split('\\')[-1].rsplit('.', 1)[0]
        return name if path.lower().startswith('interface/icons/') and name.lower() in self.known_icons else ''

    def prepare(self, ids) -> Dict[int, str]:
        """Load what the pages of these casts need: the spells and what they trigger, the creatures they summon
        (returned: entry -> name), what a summoned dummy casts, and the spells that share a textless one's name."""
        ids, want = {i for i in ids if i}, set()
        cnames: Dict[int, str] = {}
        summoned = lambda i: {self.spells[i][f'effect_misc_value_a_{k}'] for k in (1, 2, 3)
                              if self.spells[i][f'effect_{k}'] in (28, 56)} - {0}

        def load(more):
            for _ in range(4):                       # a trigger can trigger another (Swarm -> summon -> summon)
                more = {i for i in more if i} - want
                want.update(more)
                self.add_spells(more, ctx=False)
                more = {self.spells[i][f'effect_trigger_spell_{k}'] for i in more if i in self.spells for k in (1, 2, 3)}
        told = [boss_spells.told(i) for i in ids]
        told += [v for t in told for v in t.get('by', {}).values()]
        load(ids | {int(x) for t in told for x in re.findall(r'\$(\d+)', t.get('text', ''))} |
             {t[k] for t in told for k in ('like', 'icon') if t.get(k)})
        npcs = {n for i in want if i in self.spells for n in summoned(i)}
        if npcs:
            cnames = {r['entry']: r['name'] for r in self._db.w(
                f"SELECT entry, name FROM creature_template WHERE entry IN ({','.join(map(str, npcs))})")}
        helpers = {n for i in want if i in self.spells and not self.spells[i]['spell_desc_enus'] for n in summoned(i)
                   if n not in self.helper_casts and (i in self.client_lacks or PLUMBING_NPC.search(cnames.get(n, '')))}
        if helpers:
            casts = boss_spells.boss_abilities(self._db, helpers)
            self.helper_casts.update({n: [a.spell for a in casts.get(n, [])] for n in helpers})
            load({s for n in helpers for s in self.helper_casts[n]})
        names = {self.spells[i]['spell_name_enus'] for i in want if i in self.spells and not self.spells[i]['spell_desc_enus']}
        names = {n for n in names if n and n not in self.same_name and not PLUMBING_SPELL.search(n)}
        if names:
            quoted = ','.join("'" + n.replace('\\', '').replace("'", "''") + "'" for n in sorted(names))
            for r in self._db.d(f"SELECT id, spell_name_enus n FROM spell WHERE spell_name_enus IN ({quoted}) "
                                "AND spell_desc_enus <> '' ORDER BY id"):
                self.same_name[r['n']].append(r['id'])
            load({i for n in names for i in self.same_name[n]})
        self.add_spells((), ctx=True)
        return cnames

    def _server_only(self, ids) -> None:
        """Spells the client does not have (world table spell_dbc: Capacitus' Nether Charge summons)."""
        blank = dict.fromkeys(next(iter(self.spells.values())), 0)
        for r in self._db.w(f"SELECT * FROM spell_dbc WHERE ID IN ({','.join(map(str, sorted(ids)))})"):
            row = dict(blank, id=r['ID'], spell_name_enus=r['Name_Lang_enUS'] or '', spell_desc_enus='',
                       spell_tooltip_enus='', school_mask=r['SchoolMask'], duration_index=r['DurationIndex'])
            for k in (1, 2, 3):
                row.update({f'effect_{k}': r[f'Effect_{k}'], f'effect_apply_aura_name_{k}': r[f'EffectAura_{k}'],
                            f'effect_misc_value_a_{k}': r[f'EffectMiscValue_{k}'],
                            f'effect_trigger_spell_{k}': r[f'EffectTriggerSpell_{k}'],
                            f'effect_base_points_{k}': r[f'EffectBasePoints_{k}'],
                            f'effect_die_sides_{k}': r[f'EffectDieSides_{k}']})
            self.spells[r['ID']] = row
            self.icon_of[r['ID']] = ''
            self.client_lacks.add(r['ID'])

    def add_spells(self, ids, ctx: bool = True) -> None:
        """Load more of our spells (the bosses' own casts) into the text renderer. ctx=False: more follow, the token
        context is made by the last call."""
        ids = {i for i in ids if i and 'school_mask' not in self.spells.get(i, {})}
        if not ids:
            if ctx and self._stale:
                self.ctx = self._te.build_spell_ctx(_DictCur(self._db.dbc.cursor(pymysql.cursors.DictCursor)), self.spells)
                self._stale = False
            return
        cur = self._db.dbc.cursor(pymysql.cursors.DictCursor)
        for chunk in _chunks(sorted(ids), 2000):
            cur.execute(f"SELECT id, spell_name_enus, spell_desc_enus, spell_tooltip_enus, spell_icon_id, range_index, "
                        f"proc_chance, effect_apply_aura_name_1, effect_trigger_spell_1, effect_1, effect_2, effect_3, "
                        f"effect_trigger_spell_2, effect_trigger_spell_3, school_mask, "
                        f"effect_misc_value_a_1, effect_misc_value_a_2, effect_misc_value_a_3, "
                        f"{self._te._NUMERIC_COLS} FROM spell WHERE id IN ({','.join(map(str, chunk))})")
            for r in cur.fetchall():
                self.spells[r['id']] = r
                self.icon_of[r['id']] = (self._icons.get(r['spell_icon_id']) or '').replace('/', '\\').split('\\')[-1]
        missing = {i for i in ids if i not in self.spells}
        if missing:
            self._server_only(missing)
        self._stale = not ctx
        if ctx:
            self.ctx = self._te.build_spell_ctx(_DictCur(cur), self.spells)
        cur.close()

    def _described(self, ids, depth: int = 0) -> int:
        """The first of these spells, or of those they trigger, that has a text and an icon in the client (0 = none)."""
        for s in ids:
            r = self.spells.get(s)
            if not r or s in self.client_lacks:
                continue
            if self.icon_of.get(s) and r['spell_desc_enus']:
                return s
            sub = depth < 3 and self._described([r[f'effect_trigger_spell_{k}'] for k in (1, 2, 3)], depth + 1)
            if sub:
                return sub
        return 0

    def _shape(self, sid: int) -> set:
        r = self.spells[sid]
        return {(r[f'effect_{k}'], r[f'effect_apply_aura_name_{k}'] if r[f'effect_{k}'] in (6, 27) else 0)
                for k in (1, 2, 3) if r[f'effect_{k}']} - EMPTY_SHAPES

    def cast_text(self, sid: int, creature_names: Dict[int, str], retail: str = '', depth: int = 0) -> str:
        """What a cast without a description does, '' = nothing to say (plumbing). In order: retail's words for it, the
        creatures it summons, what a summoned dummy casts (Flame Strike), a spell of the same name that does the same
        (with OUR numbers), the spell it triggers (Warlord's Rage), its plain damage or healing, its own name when that
        is "Summon X"."""
        own = self.spell_desc(sid)
        if own or retail:
            return own or retail
        r = self.spells.get(sid)
        if not r or depth > 3:
            return ''
        if r['duration_index'] == 21:                # lasts until removed: "for $d" has no value (Warlord's Rage)
            own = self.render(re.sub(r'\s+for \$d\b', '', r['spell_desc_enus'] or ''), sid)
            if own:
                return own
        name = r['spell_name_enus'] or ''
        npcs = [r[f'effect_misc_value_a_{k}'] for k in (1, 2, 3) if r[f'effect_{k}'] in (28, 56)]
        shown = sorted({creature_names[n] for n in npcs if creature_names.get(n)})
        if shown and not all(PLUMBING_NPC.search(x) for x in shown):
            return 'Summons ' + ', '.join(shown) + '.'
        for n in npcs:
            for s in self.helper_casts.get(n, []):
                txt = self.cast_text(s, creature_names, depth=depth + 1)
                if txt:
                    return txt
        shape, best = self._shape(sid), []
        for o in self.same_name.get(name, []):
            common = shape & self._shape(o) if o != sid else set()
            summons = name.startswith('Summon ') and self.spells[o]['spell_desc_enus'].startswith('Summons')
            if common or (summons and o != sid):
                raw = self.spells[o]['spell_desc_enus']
                best.append((bool(PLAYER_WORDS.search(raw)), -len(common), len(self._shape(o) ^ shape), o, raw))
        for _, _, _, o, raw in sorted(best):
            parts = _sentences(self.render(raw, o if name.startswith('Summon ') else sid))
            txt = ' '.join([x for x in parts if not PLAYER_WORDS.search(x)] or parts)
            if txt:
                return txt
        said = []
        school = SCHOOLS.get(r.get('school_mask'), '')
        for k in (1, 2, 3):
            eff, aura = r[f'effect_{k}'], r[f'effect_apply_aura_name_{k}']
            amount = (r[f'effect_base_points_{k}'] or 0) + (r[f'effect_die_sides_{k}'] or 0)
            if eff == 67 and 'Resurrection' in name:
                said.append('Raises the target from the dead at full health.')
            elif amount <= 1:
                continue
            elif eff == 2:
                said.append(f'Inflicts $s{k} {school} damage.')
            elif eff in (6, 27) and aura == 3:
                said.append(f'Inflicts $s{k} {school} damage every $t{k} sec. for $d.')
            elif eff == 10:
                said.append(f'Heals for $s{k}.')
        said = [self.render(x, sid) for x in said]
        for k in (1, 2, 3):
            t = r[f'effect_trigger_spell_{k}']
            if t and t != sid and t in self.spells:
                txt, tname = self.cast_text(t, creature_names, depth=depth + 1), self.spells[t]['spell_name_enus'] or ''
                if txt and not depth and not (txt.startswith('Summons ') or _norm(tname) == _norm(name)):
                    txt = f'Triggers {tname}: {txt}'
                if txt and txt not in said:
                    said.append(txt)
        if said:
            return ' '.join(said)
        return f'Summons {name[7:]}.' if name.startswith('Summon ') else ''

    def our_sections(self, retail: List[tuple], abilities, creature_names: Dict[int, str], groups=None,
                     variants=None, diffs=None, owner: str = '') -> Tuple[List[tuple], List[str], List[str]]:
        """The journal entry from what our boss casts (boss_spells.Ability list): retail ability rows survive only
        when our boss casts a spell of that name (text from OUR spell, retail text as fallback); retail headers
        survive when a row under them does; our casts retail does not list are added after, under a header per
        creature when the encounter has several (groups = [(name, abilities)]: councils, Ring of Law).
        Spells with no description that summon nothing (transforms, resurrection plumbing) are left out.
        Row = (depth, kind, title, body, icon, spellId, when, difficulties or None, {difficulty: variant spellId}).
        Returns (rows, retail abilities dropped, our spells hidden as plumbing)."""
        variants = variants or {}
        hidden = []
        n = len(retail)
        # retail rows under another creature's header (Angerforge's Anvilrage Reservist) describe THAT creature
        mine = {_norm(owner)} | {_norm(g) for g, _ in groups or []}
        foreign, stack = [False] * n, []
        for i, sec in enumerate(retail):
            while stack and stack[-1][0] >= sec[0]:
                stack.pop()
            foreign[i] = any(k == 1 and t not in mine for _, k, t in stack)
            stack.append((sec[0], sec[1], _norm(sec[2])))
        # retail's own words, for a cast of ours whose spell has no description in our DBC
        retail_text = {}
        for i, sec in enumerate(retail):
            if sec[1] == 2 and sec[3] and not foreign[i]:
                retail_text.setdefault(_loose(sec[2]), _no_threshold(sec[3]))

        def entries(abils):
            ours: Dict[str, dict] = {}
            for a in abils:
                sp = self.spells.get(a.spell)
                if not sp:
                    continue
                show, when, ds = a.spell, list(a.when), a.diffs
                told = boss_spells.told(a.spell)         # our own words for it (journal_boss_spells.json, `texts`)
                if told.get('hide'):
                    hidden.append(sp['spell_name_enus'] or str(a.spell))
                    continue
                if told.get('text'):
                    when = [told['when']] if told.get('when') else when
                    like = told.get('like', 0 if a.spell in self.client_lacks else a.spell)
                    name = told.get('name') or sp['spell_name_enus']
                    # {"by": {"1": {"text", "like"}}}: other words (and tooltip spell) on that difficulty (Onyxia on 25 Player)
                    by = {int(d): v for d, v in told.get('by', {}).items() if not diffs or int(d) in diffs}
                    ds = set(told['only']) if told.get('only') else ds       # {"only": [1]}: 25 Player only (Noth's Cripple)
                    o = ours.setdefault(_norm(name), {
                        'name': name, 'sid': like, 'icon': self.icon_of.get(told.get('icon') or like, ''), 'when': [],
                        'body': self.render(told['text'], like), 'own': True, 'diffs': set(ds) if ds else None,
                        'var': {d: v['like'] for d, v in by.items() if v.get('like')},
                        'vbody': {d: self.render(v['text'], v.get('like', like)) for d, v in by.items()}})
                    o['when'] += [w for w in when if w not in o['when']]
                    o['diffs'] = None if o['diffs'] is None or ds is None else o['diffs'] | set(ds)   # 10 and 25 Player each with a spell of it
                    continue
                # a passive proc aura on the template (apply aura 42 + trigger): describe the spell it triggers.
                # A proc buff the boss CASTS (Seal of Reckoning below 20%) keeps its own name and timing.
                if a.source == 'aura' and sp['effect_apply_aura_name_1'] == 42 and \
                        sp['effect_trigger_spell_1'] in self.spells and sp['effect_trigger_spell_1'] not in self.client_lacks:
                    show = sp['effect_trigger_spell_1']
                    ch = sp.get('proc_chance') or 0
                    when = [f"passive, {ch}% chance on hit" if ch and ch < 100 else 'passive']
                elif re.search(r' Proc$', sp['spell_name_enus'] or '') and sp['effect_trigger_spell_1'] in self.spells:
                    show = sp['effect_trigger_spell_1']          # Poison Proc -> Poison
                when = [told['when']] if told.get('when') else when
                ssp = self.spells[show]
                # Blade Dance Targeting, Summon Nether Charge NE
                name = re.sub(r' (?:Targeting|NE|NW|SE|SW)$', '', (ssp['spell_name_enus'] or '').strip())
                if not name or name in IGNORE_ABILITIES:
                    continue
                if PLUMBING_SPELL.search(name):
                    hidden.append(name)
                    continue
                own = self.spell_desc(show)
                body = own or self.cast_text(show, creature_names, retail_text.get(_loose(name), ''))
                if not body:
                    hidden.append(name)              # no text, no summon: plumbing (transform, resurrection)
                    continue
                var = {d: v for d, v in enumerate(variants.get(show, [])) if v and v != show and (not diffs or d in diffs)}
                vbody = {d: t for d, t in ((d, self.spell_desc(v)) for d, v in var.items()) if t and t != body}
                key = _norm(name)
                o = ours.get(key)
                if o:
                    o['when'] += [w for w in when if w not in o['when']]
                    if own and not o['own']:         # an earlier spell of that name only had borrowed text
                        o.update(body=body, own=True, sid=show, icon=self.icon_of.get(show, '') or o['icon'])
                    if o['diffs'] and ds and not o['diffs'] & ds:   # a spell of its own there (SPELL_X_H / SPELL_X_M): its numbers
                        var.update({d: show for d in ds if d not in var})
                        vbody.update({d: body for d in ds if d not in vbody and body != o['body']})
                    o['diffs'] = None if o['diffs'] is None or ds is None else o['diffs'] | ds
                    o['var'].update(var)
                    o['vbody'].update(vbody)
                elif show in self.client_lacks:          # no tooltip or icon in the client: those of what it leads to
                    npc = [ssp[f'effect_misc_value_a_{k}'] for k in (1, 2, 3) if ssp[f'effect_{k}'] in (28, 56)]
                    alt = self._described(s for n in npc for s in self.helper_casts.get(n, []))
                    ours[key] = {'name': name, 'sid': alt, 'icon': self.icon_of.get(alt, ''), 'body': body, 'own': False,
                                 'when': when, 'diffs': set(ds) if ds else None, 'var': {}, 'vbody': {}}
                else:
                    ours[key] = {'name': name, 'sid': show, 'icon': self.icon_of.get(show, ''), 'body': body, 'own': bool(own),
                                 'when': when, 'diffs': set(ds) if ds else None, 'var': var, 'vbody': vbody}
            for o in ours.values():                  # Normal and Heroic each with a spell of their own: everywhere
                if o['diffs'] and diffs and o['diffs'] >= set(diffs):
                    o['diffs'] = None
            return ours

        def row(depth, o):
            return (depth, 2, o['name'], o['body'], o['icon'], o['sid'], ', '.join(o['when']), o['diffs'], o['var'],
                    o['vbody'])

        ours = entries(abilities)
        by_loose = {_loose(o['name']): k for k, o in reversed(list(ours.items()))}
        listed_as = lambda title: _norm(title) if _norm(title) in ours else by_loose.get(_loose(title), '')
        out, dropped, used = [], [], set()
        keep = [False] * n
        for i, sec in enumerate(retail):
            depth, kind, title = sec[0], sec[1], sec[2]
            leaf = i + 1 >= n or retail[i + 1][0] <= depth
            if leaf and kind == 2:
                if listed_as(title) and not foreign[i]:
                    keep[i] = True
                elif (sec[4] or sec[5]) and not foreign[i]:
                    dropped.append(title)
        for i in range(n - 1, -1, -1):           # headers: kept when a kept row sits under them
            if keep[i]:
                continue
            d = retail[i][0]
            j = i + 1
            while j < n and retail[j][0] > d:
                if keep[j]:
                    keep[i] = True
                    break
                j += 1
        listed, heads = set(), []
        for i, sec in enumerate(retail):
            if not keep[i]:
                continue
            depth, kind, title, body, icon, sid = sec[:6]
            key = listed_as(title)
            o = None if foreign[i] else ours.get(key)
            if o and kind == 2:
                used.add(key)
                # retail lists a Normal and a Heroic version side by side: ours is one row per header
                up = next((j for j in range(i - 1, -1, -1) if retail[j][0] < depth), -1)
                if (up, key) in listed:
                    continue
                listed.add((up, key))
                out.append(row(depth, dict(o, body=o['body'] or body, icon=o['icon'] or icon)))
            else:
                out.append((depth, kind, title, body, icon, sid, '', None, {}))
                heads.append(len(out) - 1)
        for h in heads:                          # its own abilities say when: not retail's health as well
            under = next((j for j in range(h + 1, len(out)) if out[j][0] <= out[h][0]), len(out))
            if any('% health' in x[6] for x in out[h + 1:under]):
                out[h] = out[h][:3] + (_no_threshold(out[h][3]),) + out[h][4:]
        if groups:
            for gname, gab in groups:
                rows = [row(1, o) for k, o in entries(gab).items() if k not in used]
                if not rows:
                    continue
                at = next((i for i, x in enumerate(out) if x[0] == 0 and x[1] == 1 and _norm(x[2]) == _norm(gname)), None)
                if at is None:
                    only = None if any(not x[7] for x in rows) else set().union(*(x[7] for x in rows))    # no empty header
                    out.append((0, 1, gname, '', '', 0, '', only, {}))
                    out += rows
                else:                                # after that header's own rows
                    end = at + 1
                    while end < len(out) and out[end][0] > 0:
                        end += 1
                    out[end:end] = rows
        else:
            out += [row(0, o) for k, o in ours.items() if k not in used]
        return out, dropped, sorted(set(hidden))

    def spell_desc(self, sid: int) -> str:
        r = self.spells.get(sid)
        return self.render(r['spell_desc_enus'], sid) if r and r['spell_desc_enus'] else ''

    def _score(self, enc: dict) -> int:
        score = 0
        for r in self.sec_by_enc.get(enc['ID'], []):
            refs = [int(a or b or c) for a, b, c in _SPELL_REF.findall(r['BodyText_lang'])]
            if r['SpellID'] not in ('', '0'):
                refs.append(int(r['SpellID']))
            score += sum(1 if x in self.spells else -1 for x in refs) + (1 if r['BodyText_lang'] else 0)
        return score + (2 if enc['Description_lang'] else 0)

    def match(self, m: int, name: str) -> Optional[dict]:
        import difflib
        key = _norm(name)
        cands = [e for e in self.je_by_map.get(m, []) if _norm(e['Name_lang']) == key]
        if not cands:
            cands = [e for e in self.je_by_map.get(m, [])
                     if difflib.SequenceMatcher(None, _norm(e['Name_lang']), key).ratio() >= 0.85]
        if not cands:
            return None
        return max(cands, key=lambda e: (self._score(e), -int(e['ID'])))

    def instance_lore(self, m: int, matched: List[dict]) -> str:
        votes = defaultdict(int)
        for e in matched:
            votes[e['JournalInstanceID']] += 1
        insts = [i for i in self.ji.values() if int(i['MapID']) == m]
        insts.sort(key=lambda i: (-votes.get(i['ID'], 0), not i['Description_lang'], int(i['ID'])))
        return self.render(insts[0]['Description_lang']) if insts else ''

    def find_section(self, enc: dict, name: str) -> Optional[dict]:
        """The header section in enc's retail tree titled like name (no spell): retail files a boss that we
        run as its own encounter under another one (Cata SFK puts Odo, Razorclaw, Rethilgore and Nandos inside
        Baron Silverlaine as summoned Worgen Spirits)."""
        key = _norm(name)
        for r in self.sec_by_enc.get(enc['ID'], []):
            if r['SpellID'] in ('', '0') and _norm(r['Title_lang']) == key:
                return r
        return None

    def sections(self, enc: dict, root: str = '0', skip: frozenset = frozenset()) -> List[tuple]:
        """Depth-first (depth, kind, title, body, icon, spellId); kind 1 creature, 2 ability, 3 overview.
        root: start below this section; skip: section ids whose subtree moved to another encounter."""
        out = []
        rows = self.sec_by_enc.get(enc['ID'], [])
        children = defaultdict(list)
        for r in rows:
            children[r['ParentSectionID']].append(r)
        for v in children.values():
            v.sort(key=lambda r: (int(r['OrderIndex'] or 0), int(r['ID'])))

        def walk(parent: str, depth: int):
            for r in children.get(parent, []):
                if r['ID'] in skip:
                    continue
                kind = int(r['Type'] or 0)
                sid = int(r['SpellID'] or 0)
                raw = self._known_sentences(r['BodyText_lang'])
                if raw is None:
                    self.dropped += 1                   # only describes retail-only mechanics our boss lacks
                    walk(r['ID'], depth)
                    continue
                title, body, icon = r['Title_lang'], self.render(raw), self.retail_icon(r['IconFileDataID'])
                if sid:
                    sp = self.spells.get(sid)
                    if not sp:
                        walk(r['ID'], depth)            # spell we lack: drop the row, keep its children
                        continue
                    title = sp['spell_name_enus'] or title
                    body = body or self.spell_desc(sid)
                    icon = self.icon_of.get(sid, '')
                if not title and not body:
                    continue
                out.append((depth, kind, title, body, icon, sid))
                walk(r['ID'], depth + 1)
        walk(root, 0)
        return out


class _DictCur:
    """Adapts a pymysql DictCursor to the mysql.connector dictionary-cursor calls build_spell_ctx makes."""

    def __init__(self, cur):
        self.cur = cur

    def execute(self, sql, args=None):
        self.cur.execute(sql, args)

    def fetchall(self):
        return list(self.cur.fetchall())


def build(report: Optional[list] = None, refresh_retail: bool = False,
          collect: Optional[dict] = None) -> Tuple[str, dict]:
    """Return (lua text, stats). report, if given, collects human-readable gap lines; collect, if given, receives
    the instances and encounters as built (journal_gaps reads them)."""
    db = _Db()
    report = report if report is not None else []
    loot = _Loot(db)
    text = _Text(db, refresh_retail)

    enc_rows = db.d("SELECT id, map_id, difficulty, order_index, name_enus FROM dungeonencounter")
    maps = {r['id']: r for r in db.d("SELECT id, name_enus, instance_type, expansion, max_players FROM map")}
    mapdiff = {(r['map_id'], r['difficulty']): r for r in
               db.d("SELECT map_id, difficulty, max_players, difficulty_string FROM mapdifficulty")}
    lfg = {}  # group 11 = holiday bosses (Headless Horseman, Ahune, Coren Direbrew, Crown Chemical: 78-82)
    for r in db.d("SELECT id, name_enus, min_level, max_level, map_id, difficulty, type_id, expansion, texture "
                  "FROM lfgdungeons WHERE map_id > 0 AND type_id IN (1, 2, 5) AND group_id <> 11 ORDER BY id"):
        k = (r['map_id'], r['difficulty'])
        if k not in lfg:
            lfg[k] = dict(r, names={r['name_enus']})
        else:  # several wings on one map (BRD, Dire Maul, Stratholme): one instance, the widest level range
            lfg[k]['names'].add(r['name_enus'])
            lfg[k]['min_level'] = min(lfg[k]['min_level'], r['min_level'])
            lfg[k]['max_level'] = max(lfg[k]['max_level'], r['max_level'])
    icons = {r['id']: r['icon_1'] for r in db.d("SELECT id, icon_1 FROM itemdisplayinfo")}
    # instances without DungeonEncounter rows (Naxxramas 40): rows built from journal_extra_instances.json
    extra = json.loads(EXTRA_INSTANCES_FILE.read_text()).get('instances', []) if EXTRA_INSTANCES_FILE.exists() else []
    for x in extra:
        m, d = x['map'], x['difficulty']
        enc_rows = list(enc_rows) + [{'id': None, 'map_id': m, 'difficulty': d, 'order_index': i,
                                      'name_enus': b['name'], 'creature': b['creature'], 'also': b.get('also', [])}
                                     for i, b in enumerate(x['bosses'])]
        lfg[(m, d)] = {'name_enus': x['name'], 'names': {x['name']}, 'min_level': x['min_level'],
                       'max_level': x['max_level'], 'map_id': m, 'difficulty': d, 'expansion': x['expansion'],
                       'texture': x.get('texture', ''), 'type_id': 2}

    stock_enc = {(r['id'], r['map_id']) for r in
                 db.d(f"SELECT id, map_id FROM `{db.original_db}`.dungeonencounter")}
    credit = {r['entry']: r['creditEntry'] for r in
              db.w("SELECT entry, creditEntry FROM instance_encounters WHERE creditType = 0")}
    enc_maps = sorted({r['map_id'] for r in enc_rows})
    fmt = ','.join(str(m) for m in enc_maps)
    spawns = defaultdict(int)          # (map, entry) -> OR of spawnMask
    event_guids = {r['guid'] for r in db.w("SELECT guid FROM game_event_creature")}
    plain_spawns = defaultdict(int)    # the same, without spawns a game event brings (holiday bosses and vendors)
    for r in db.w(f"SELECT guid, map, id, spawnMask FROM creature WHERE map IN ({fmt})"):
        spawns[(r['map'], r['id'])] |= r['spawnMask']
        if r['guid'] not in event_guids:
            plain_spawns[(r['map'], r['id'])] |= r['spawnMask']
    spawned_entries = {e for (_, e) in spawns}
    ct = {}
    chests = _load_chests()
    need = set(credit.values()) | spawned_entries | {c['creature'] for c in chests if c.get('creature')} |\
        {e for c in chests for e in c.get('creatures', [])}
    for chunk in _chunks(sorted(need), 2000):
        for r in db.w("SELECT entry, name, lootid, `rank`, difficulty_entry_1, difficulty_entry_2, difficulty_entry_3 "
                      f"FROM creature_template WHERE entry IN ({','.join(map(str, chunk))})"):
            ct[r['entry']] = r
    clones = {r[k] for r in ct.values() for k in ('difficulty_entry_1', 'difficulty_entry_2', 'difficulty_entry_3')
              if r[k] and r[k] not in ct}
    for chunk in _chunks(sorted(clones), 2000):
        for r in db.w("SELECT entry, name, lootid, `rank`, difficulty_entry_1, difficulty_entry_2, difficulty_entry_3 "
                      f"FROM creature_template WHERE entry IN ({','.join(map(str, chunk))})"):
            ct[r['entry']] = r
    by_name_on_map = defaultdict(list)  # (map, norm name) -> [(entry, mask)]
    for (m, e), mask in spawns.items():
        if e in ct:
            by_name_on_map[(m, _norm(ct[e]['name']))].append((e, mask))

    def trusted_credit(de_id: int, m: int, name: str) -> Optional[int]:
        c = credit.get(de_id)
        if not c or c not in ct:
            return None
        if (de_id, m) in stock_enc or _norm(ct[c]['name']) == _norm(name) or (m, c) in spawns:
            return c
        report.append(f"  ignored instance_encounters {de_id} -> {c} {ct[c]['name']!r} (encounter {name!r}, map {m})")
        return None

    def spawned_named(m: int, name: str, bit: Optional[int] = None) -> Optional[int]:
        cands = by_name_on_map.get((m, _norm(name)), [])
        if bit is not None:
            cands = [c for c in cands if c[1] & (1 << bit)]
        return min(cands)[0] if cands else None

    # Group encounter rows: instance key (map, expansion) -> encounter name -> {difficulty: row}
    inst: Dict[Tuple[int, int], Dict[str, Dict[int, dict]]] = defaultdict(lambda: defaultdict(dict))
    for r in enc_rows:
        m, d = r['map_id'], r['difficulty']
        lf = lfg.get((m, d)) or lfg.get((m, 0))
        exp = lf['expansion'] if lf else maps.get(m, {}).get('expansion', 0)
        inst[(m, exp)][_norm(r['name_enus'])][d] = r
        if m in HEROIC_AS_NORMAL:           # its encounter rows stop at 25 Player, the Heroic sizes share them
            inst[(m, exp)][_norm(r['name_enus'])].setdefault(d + 2, r)

    out_inst, out_enc, used_items = [], [], set()
    map_floors, zone_tiles = _world_map_tiles()[:2]
    wma = defaultdict(list)
    for r in db.d("SELECT map_id, area_name FROM worldmaparea WHERE area_id <> 0 ORDER BY id"):
        wma[r['map_id']].append(r['area_name'])

    def dungeon_map(m: int):
        """(folder, floors) for the instance's dungeon map art, floors = those with all 12 tiles."""
        for area in wma.get(m, []):
            fl = map_floors.get((area or '').lower())
            full = sorted(f for f, n in (fl or {}).items() if n >= 12)
            if full:
                return area, full
        for area in wma.get(m, []):                    # all terrain (Zul'Gurub, Hyjal): the picture without a floor number
            if zone_tiles.get((area or '').lower(), 0) >= 12:
                return area, [0]
        return None

    from lib import journal_places
    places, placed, also = journal_places.Places(db), journal_places.load(), journal_places.load_also()
    story, story_used = stories(), set()

    def boss_places(m: int, e: dict, dmap) -> List[tuple]:
        """[(floor, x, y)] of the encounter on the instance's map, all on one floor (the one with most of its spawns)."""
        floors = list(dmap[1])
        if 0 not in floors and zone_tiles.get(dmap[0].lower(), 0) >= 12:
            floors.insert(0, 0)
        fix = placed.pop((m, e['name']), None) or used_places.get((m, e['name']))
        if fix:
            used_places[m, e['name']] = fix
            if 'pos' in fix:
                return [tuple(fix['pos'])]
            p = places.on_floor(m, fix['floor'], *fix['at'][:2]) if 'floor' in fix else places.place(m, floors, *fix['at'])
            return [p] if p else []
        for ids in ({e['creature'], *(e.get('cres') or {}).values()}, set(e.get('group') or [])):
            ids = [i for i in ids if i]
            got = []
            for r in db.w(f"SELECT position_x x, position_y y, position_z z FROM creature WHERE map = %s AND id IN "
                          f"({','.join(map(str, ids))}) ORDER BY guid", (m,)) if ids else []:
                p = places.place(m, floors, r['x'], r['y'], r['z'])
                if p and not any(p[0] == q[0] and abs(p[1] - q[1]) + abs(p[2] - q[2]) < 0.03 for q in got):
                    got.append(p)
            if got:
                on = [p[0] for p in got]
                best = max(on, key=on.count)
                return [p for p in got if p[0] == best][:MAX_PLACES]
        return []
    from lib import journal_skulls
    skulls = journal_skulls.load()

    def boss_marks(m: int, here: List[dict], dmap) -> None:
        """e['mark'] = (x, y), the boss's one marker on the instance page: on the skull painted there for him (his place moves
        onto it too), else at his place, clear of the others."""
        w, h = journal_skulls.W, journal_skulls.H
        dots = [(r['Name_lang'], float(r['Map_0'] or 0) * w, float(r['Map_1'] or 0) * h) for r in text.je_by_map.get(m, [])]
        rebuilt = maps.get(m, {}).get('expansion', 0) == 0 and maps.get(m, {}).get('instance_type') != 2
        on = defaultdict(list)
        for e in here:
            if e.get('places'):
                on[e['places'][0][0]].append(e)
        again = defaultdict(list)                      # floor -> pixels of the markers on further pictures
        for e in here:
            e['also'] = also.pop((m, e['name']), None)
            for floor, x, y in e['also'] or []:
                again[floor].append((x * w, y * h))
        for floor in sorted({*on, *again}):
            es = on.get(floor, [])
            painted = skulls.get(f'{dmap[0].lower()}/{floor}', [])
            at = [[(x * w, y * h) for _, x, y in e['places']] for e in es]
            his = journal_skulls.assign([{'name': e['name'], 'optional': e.get('optional'), 'at': a} for e, a in zip(es, at)],
                                        painted, dots, rebuilt)
            for e, a, k in zip(es, at, his):
                if k is not None:                      # the nearest of his places is the painted one, and comes first
                    x, y = painted[k]
                    n = min(range(len(a)), key=lambda i: math.hypot(a[i][0] - x, a[i][1] - y))
                    a.insert(0, (a.pop(n), (x, y))[1])
                    e['places'] = [(floor, round(px / w, 3), round(py / h, 3)) for px, py in a]
            for e, (x, y) in zip(es, journal_skulls.spread([a[0] for a in at], [k is not None for k in his])):
                e['mark'] = (round(x / w, 3), round(y / h, 3))
            stats['skulls_painted'] += len(painted)
            covered = {k for k in his if k is not None}
            covered |= {k for k, (x, y) in enumerate(painted) for ax, ay in again[floor] if math.hypot(ax - x, ay - y) < 3}
            stats['skulls_covered'] += len(covered)
            for k in sorted(set(range(len(painted))) - covered):
                x, y = painted[k]
                who = [n for n, dx, dy in dots if math.hypot(dx - x, dy - y) < 16]
                report.append(f"  painted skull with no boss of ours: {dmap[0]} floor {floor} at {x}, {y}"
                              + (f" (retail: {', '.join(who)})" if who else ''))
    used_places: Dict[tuple, dict] = {}

    stats = defaultdict(int)
    for (m, exp), encs in sorted(inst.items(), key=lambda kv: (kv[0][1], _inst_sort(kv[0], lfg), kv[0][0])):
        mp = maps.get(m, {})
        diffs = sorted({d for rows in encs.values() for d in rows})
        lf0 = lfg.get((m, diffs[0])) or {}
        raid = mp.get('instance_type') == 2
        lfg_name = lf0.get('name_enus') if len(lf0.get('names', ())) == 1 else None
        name = re.sub(r'\s*\((Heroic|Mythic)\)$', '', lfg_name or mp.get('name_enus') or f'Map {m}')
        dlist = []
        for d in diffs:
            lf = lfg.get((m, d)) or (lfg.get((m, d - 2)) if m in HEROIC_AS_NORMAL else None) or {}
            md = mapdiff.get((m, d)) or {}
            if raid:
                label = f"{md.get('max_players') or mp.get('max_players') or ''} Player"
                if ('HEROIC' in (md.get('difficulty_string') or '') or (m in HEROIC_AS_NORMAL and d > 1)) and (md.get('max_players') or 0) < 40:
                    label += ' Heroic'
            else:
                label = ['Normal', 'Heroic', 'Mythic', 'Mythic+'][min(d, 3)]
            lv = (f"{lf['min_level']}-{lf['max_level']}" if lf['min_level'] != lf['max_level'] else str(lf['min_level'])) if lf else ''
            dlist.append((d, label, lv))
        enc_ids, matched = [], []
        boss_ents, boss_items = set(), defaultdict(set)
        for key, rows in sorted(encs.items(), key=lambda kv: min(r['order_index'] for r in kv[1].values())
                                if diffs[0] not in kv[1] else kv[1][diffs[0]]['order_index']):
            first = rows[min(rows)]
            ename = first['name_enus'].strip()
            base = None
            for d in sorted(rows):
                base = rows[d].get('creature') or trusted_credit(rows[d]['id'], m, ename)
                if base:
                    # a credit on a higher difficulty may be that difficulty's own creature: walk to its base
                    for e, row in ct.items():
                        if base in (row['difficulty_entry_1'], row['difficulty_entry_2'], row['difficulty_entry_3']):
                            base = e
                            break
                    break
            base = base or spawned_named(m, ename)
            chest_list = [c for c in chests if c.get('map', m) == m and (
                _norm(c.get('encounter_label', '')) == key or (base and base in (c.get('encounter_bosses') or [])))]
            for c in chest_list:
                if not base and c.get('creature') in ct:
                    base = c['creature']
            loot_by_d, pools_by_d, cres = {}, {}, {}
            used_gos = defaultdict(list)               # difficulty -> chests this page shows (journal_chests.py)
            creature_for_model = base
            for d in sorted(rows):
                cre = rows[d].get('creature')
                if base and not cre:
                    cre = base if d == 0 else (ct[base].get(f'difficulty_entry_{d}') if d <= MAX_DIFF else None)
                if not cre:
                    cre = spawned_named(m, ename, d) or trusted_credit(rows[d]['id'], m, ename)
                    if not cre and base and d == min(rows):
                        cre = base
                creature_for_model = creature_for_model or cre
                cres[d] = cre
                boss_ents.update(x for x in [cre, base] + list(rows[d].get('also') or []) if x)
                items: Dict[int, float] = {}
                pools: Dict[int, tuple] = {}
                if cre and cre in ct:
                    items.update(loot.creature(ct[cre]['lootid']))
                    pools.update(loot.pool_of)
                for c in chest_list:
                    for e in c.get('creatures', []):
                        e = e if d == 0 else (ct.get(e, {}).get(f'difficulty_entry_{d}') if d <= MAX_DIFF else None)
                        if e in ct:
                            for iid, p in loot.creature(ct[e]['lootid']).items():
                                items[iid] = max(items.get(iid, 0.0), p)
                            for iid, k in loot.pool_of.items():
                                pools.setdefault(iid, k)
                            creature_for_model = creature_for_model or e
                            boss_ents.add(e)
                    gos = (c.get('gameobject_by_difficulty') or {}).get(str(d), c.get('gameobject_id'))
                    for goid in (gos if isinstance(gos, list) else [gos] if gos else []):
                        used_gos[d].append(goid)
                        for iid, p in loot.gameobject(goid, d).items():
                            items[iid] = max(items.get(iid, 0.0), p)
                        for iid, k in loot.pool_of.items():
                            pools.setdefault(iid, k)
                loot_by_d[d] = items
                pools_by_d[d] = pools
                boss_items[d].update(items)
                if not cre and not chest_list:
                    report.append(f"  no creature: {name} [{d}] {ename}")
            # item details + notability filter
            all_ids = {i for it in loot_by_d.values() for i in it}
            _load_items(db, loot.items, all_ids - set(loot.items))
            enc_loot, enc_picks = {}, {}
            for d, items in loot_by_d.items():
                keep = [(i, p) for i, p in items.items() if i in loot.items and _notable(loot.items[i], p)]
                keep.sort(key=lambda ip: (-loot.items[ip[0]]['Quality'], loot.items[ip[0]]['InventoryType'] or 99,
                                          loot.items[ip[0]]['name']))
                # pool numbers (1..n in order of first item) for pools with 2+ items left after the filter
                pk = pools_by_d.get(d, {})
                shown = defaultdict(int)
                for i, _ in keep:
                    if i in pk:
                        shown[pk[i]] += 1
                num, picks = {}, []
                for i, _ in keep:
                    k = pk.get(i)
                    if k and shown[k] > k[1] and k not in num:
                        num[k] = len(num) + 1
                        picks.append(k[1])
                keep = [(i, p, num.get(pk.get(i), 0)) for i, p in keep]
                stats['loot_pools'] += len(num)
                enc_loot[d] = keep
                enc_picks[d] = picks
                used_items.update(i for i, _, _ in keep)
                stats['loot_rows'] += len(keep)
                if not keep and (m, d) in lfg:
                    stats['empty'] += 1
                    report.append(f"  empty loot: {name} [{d}] {ename}")
            je = text.match(m, ename)
            if je:
                matched.append(je)
                stats['text_matched'] += 1
            out_enc.append({'name': ename, 'creature': creature_for_model or 0, 'loot': enc_loot, 'picks': enc_picks,
                            'cres': cres, 'diffs': sorted(rows), 'chest': bool(chest_list), 'gos': dict(used_gos),
                            'group': [x for c in chest_list for x in c.get('creatures', [])], '_je': je, 'desc': '', 'sections': []})
            enc_ids.append(len(out_enc))
            stats['encounters'] += 1
        # the rest of the instance's creatures (holiday spawns left out): a rare, or an elite whose own blue drop is
        # 10%+, is an optional boss with its own entry (Miner Johnson, Skul, Lord Blackwood); the others are Trash
        for b in list(boss_ents):
            boss_ents.update(ct[b][f'difficulty_entry_{k}'] for k in (1, 2, 3) if b in ct and ct[b][f'difficulty_entry_{k}'])
        boss_names = {_norm(ct[b]['name']) for b in boss_ents if b in ct}
        optional = {}                     # norm name -> {'creature', 'loot': {d: {item: chance}}, 'pools': {d: {...}}}
        trash_items = defaultdict(dict)
        for d, _, _ in dlist:
            drops = []                    # (entry, norm name, {item: chance}, pools)
            droppers = defaultdict(set)   # item -> names that drop it
            for (sm, e), mask in sorted(plain_spawns.items()):
                if sm != m or not mask & (1 << d) or e not in ct or e in boss_ents or _norm(ct[e]['name']) in boss_names:
                    continue
                t = ct[e].get(f'difficulty_entry_{d}') if 1 <= d <= MAX_DIFF else None
                t = t if t in ct else e
                if not ct[t]['lootid']:
                    continue
                got = {i: p for i, p in loot.creature(ct[t]['lootid']).items() if i not in boss_items[d]}
                drops.append((e, _norm(ct[e]['name']), got, dict(loot.pool_of)))
                for i in got:
                    droppers[i].add(_norm(ct[e]['name']))
                _load_items(db, loot.items, set(got) - set(loot.items))
            for e, key, got, pk in drops:
                # its own armour or weapon (no other creature here drops it) at 10%+
                strong = any(loot.items[i]['Quality'] >= 3 and p >= 10 and loot.items[i]['class'] in (2, 4)
                             and droppers[i] == {key} for i, p in got.items() if i in loot.items)
                if key in optional or ct[e]['rank'] in (2, 4) or (ct[e]['rank'] == 1 and strong):
                    o = optional.setdefault(key, {'name': ct[e]['name'], 'creature': e, 'loot': {}, 'pools': {}})
                    for i, p in got.items():
                        o['loot'].setdefault(d, {})[i] = max(o['loot'].get(d, {}).get(i, 0.0), p)
                    o['pools'].setdefault(d, {}).update(pk)
                else:
                    for i, p in got.items():
                        trash_items[d][i] = max(trash_items[d].get(i, 0.0), p)

        def number_pools(keep, pk):
            shown = defaultdict(int)
            for i, _ in keep:
                if i in pk:
                    shown[pk[i]] += 1
            num, picks = {}, []
            for i, _ in keep:
                k = pk.get(i)
                if k and shown[k] > k[1] and k not in num:
                    num[k] = len(num) + 1
                    picks.append(k[1])
            return [(i, p, num.get(pk.get(i), 0)) for i, p in keep], picks

        def sort_key(ip):
            it = loot.items[ip[0]]
            return (-it['Quality'], it['InventoryType'] or 99, it['name'])

        opt_items = defaultdict(set)
        for key, o in sorted(optional.items(), key=lambda kv: kv[1]['name']):
            o_loot, o_picks = {}, {}
            for d, items in o['loot'].items():
                keep = sorted([(i, p) for i, p in items.items() if i in loot.items and
                               (_notable(loot.items[i], p) or _trash_notable(loot.items[i], p))], key=sort_key)
                if keep:
                    o_loot[d], o_picks[d] = number_pools(keep, o['pools'].get(d, {}))
                    opt_items[d].update(i for i, _ in keep)
                    used_items.update(i for i, _ in keep)
            if not o_loot:
                continue
            je = text.match(m, o['name'])
            if je:
                matched.append(je)
            out_enc.append({'name': o['name'], 'creature': o['creature'], 'loot': o_loot, 'picks': o_picks,
                            'optional': True, 'cres': {d: o['creature'] for d in o_loot}, '_je': je, 'desc': '', 'sections': []})
            enc_ids.append(len(out_enc))
            stats['optional_bosses'] += 1
        trash_loot = {}
        for d, items in trash_items.items():
            keep = [(i, p) for i, p in items.items()
                    if i not in opt_items[d] and i in loot.items and _trash_notable(loot.items[i], p)]
            keep.sort(key=lambda ip: (-loot.items[ip[0]]['Quality'], -ip[1], loot.items[ip[0]]['name']))
            if keep:
                trash_loot[d] = [(i, p, 0) for i, p in keep]
                used_items.update(i for i, _ in keep)
                stats['trash_rows'] += len(keep)
        if trash_loot:
            out_enc.append({'name': 'Trash', 'creature': 0, 'loot': trash_loot, 'picks': {}, 'trash': True,
                            '_je': None, 'desc': '', 'sections': []})
            enc_ids.append(len(out_enc))
            stats['trash_pages'] += 1
        # text: a boss retail has no entry for may sit as a header inside a sibling's entry -> move it over
        moved = defaultdict(set)
        here = [out_enc[i - 1] for i in enc_ids]
        for e in here:
            if e['_je']:
                continue
            for o in here:
                sec = o['_je'] and text.find_section(o['_je'], e['name'])
                if sec:
                    e['_from'] = (o['_je'], sec)
                    moved[o['_je']['ID']].add(sec['ID'])
                    stats['text_moved_from_sibling'] += 1
                    break
        for e in here:
            je = e.pop('_je')
            src = e.pop('_from', None)
            if je:
                e['desc'] = text.render(je['Description_lang'])
                e['sections'] = text.sections(je, skip=frozenset(moved.get(je['ID'], ())))
            elif src:
                pje, sec = src
                e['desc'] = text.render(text._known_sentences(sec['BodyText_lang']) or '', 0)
                e['sections'] = text.sections(pje, root=sec['ID'])
        page = boss_spells.page_key(m, exp) if BOSS_SPELLS_FILE.exists() else None
        boss_spells.set_page(page)
        if page:
            # abilities = what our bosses cast (boss_spells), retail text only where it names one of those spells
            bosses = [e for e in here if not e.get('trash')]
            base_of = {id(e): next((c for _, c in sorted((e.get('cres') or {}).items()) if c), e['creature'])
                       for e in bosses}
            cast_by = {id(e): boss_spells.casters(page, e['name']) for e in bosses}
            group_ents = {x for e in bosses for x in [*(e.get('group') or []), *cast_by[id(e)].values()]}
            abil = boss_spells.boss_abilities(db, set(base_of.values()) | group_ents)
            for v in abil.values():
                for a in v:
                    if a.mode and a.diffs is None:
                        a.diffs = boss_spells.mode_diffs(a.mode, {d for d, _, _ in dlist}, raid)
            ids = {a.spell for v in abil.values() for a in v}
            variants = boss_spells.spell_variants(db)
            cnames = text.prepare(ids | {x for i in ids for x in variants.get(i, [])})
            gone = boss_spells.absent_difficulties(db, set(base_of.values()))
            gnames = {r['entry']: r['name'] for r in db.w(
                f"SELECT entry, name FROM creature_template WHERE entry IN ({','.join(map(str, group_ents))})")} if group_ents else {}
            for e in bosses:
                who = cast_by[id(e)]
                if not who and not e.get('group') and not base_of[id(e)]:
                    report.append(f"  no creature to read casts from, retail text kept: {name}: {e['name']}")
                    continue
                groups = ([(h, abil.get(x, [])) for h, x in who.items()] if len(who) != 1 else []) or \
                    [(gnames.get(x, str(x)), abil.get(x, [])) for x in ([] if who else e.get('group') or [])]
                own = [a for _, v in groups for a in v] if groups else abil.get(next(iter(who.values()), base_of[id(e)]), [])
                e['sections'], e['retail_only'], e['hidden'] = text.our_sections(
                    [] if boss_spells.own_words(page) else e['sections'], own, cnames, groups=groups, variants=variants, diffs=[d for d, _, _ in dlist],
                    owner=e['name'])
                stats['bosses_from_casts'] += 1
                away = gone.get(base_of[id(e)], set())
                if away:     # despawns itself on those difficulties: list it, and its loot, on the others only
                    e['only'] = [d for d, _, _ in dlist if d not in away]
                    for d in away:
                        e['loot'].pop(d, None)
                        e['picks'].pop(d, None)
        # its story (retail's text, else ours) and its place on the map
        dmap = dungeon_map(m)
        for e in here:
            if e.get('trash'):
                continue
            key = f"{m}/{_norm(e['name'])}"
            if not e['desc']:
                e['desc'] = story.get(key, '')
                story_used.add(key)
                if not e['desc']:
                    report.append(f"  no story: {name}: {key} (journal_stories.txt)")
            if dmap:
                e['places'] = boss_places(m, e, dmap)
                if e['places']:
                    stats['bosses_on_map'] += 1
                    if e['places'][0][0] not in dmap[1]:
                        dmap = (dmap[0], sorted({*dmap[1], e['places'][0][0]}))
                else:
                    report.append(f"  no place on the map: {name}: {e['name']} (journal_boss_places.json)")
        boss_marks(m, here, dmap)
        out_inst.append({'lore': text.instance_lore(m, matched), 'map': m, 'name': name, 'mname': mp.get('name_enus') or '', 'exp': min(exp, len(EXPANSIONS) - 1), 'raid': raid,
                         'tex': lf0.get('texture') or '', 'diffs': dlist, 'enc': enc_ids, 'dmap': dmap})
        if not out_inst[-1]['dmap']:
            report.append(f"  no dungeon map art: {name} (map {m})")
        stats['dungeon_maps'] += 1 if out_inst[-1]['dmap'] else 0
        stats['instances'] += 1

    # open-world zones: rares, rare elites, world bosses (cli/lib/journal_zones.py)
    from lib import journal_zones
    boss_spells.set_page(None)          # the last raid's own words (`page_texts`) are not for the open-world zones
    journal_zones.build(db, loot, text, _load_items, _world_map_tiles()[1:], THRESHOLDS['custom_item_min_id'],
                        ITEM_BLACKLIST, out_inst, out_enc, used_items, stats,
                        zpak_dir=Path(__file__).resolve().parents[2] / 'zpaks' / 'zep-options', report=report)
    for e in out_enc:
        if e.get('info'):                              # a zone creature
            e['desc'] = story.get(str(e['creature']), '')
            story_used.add(str(e['creature']))
            if not e['desc']:
                report.append(f"  no story: {e['creature']} {e['name']} (journal_stories.txt)")
    report += [f'  story of nothing in the journal: {k}' for k in sorted(set(story) - story_used)]
    report += [f'  place of nothing in the journal: {m}/{n}' for m, n in sorted({*placed, *also})]
    # an encounter without a boss of its own (a chest, an event) still shows someone (journal_chests.json, models);
    # `instead`: also when it has one, because that one is an invisible controller (the Illidari Council)
    models = json.loads(EXTRA_CHESTS_FILE.read_text()).get('models', [])
    stand_in = {(x['map'], _norm(x['encounter_label'])): x['creature'] for x in models}
    instead = {(x['map'], _norm(x['encounter_label'])) for x in models if x.get('instead')}
    for i in out_inst:
        for k in i['enc']:
            e = out_enc[k - 1]
            if (not e['creature'] or (i['map'], _norm(e['name'])) in instead) and not e.get('trash'):
                e['creature'] = stand_in.get((i['map'], _norm(e['name'])), 0)
                if not e['creature']:
                    report.append(f"  no model: {i['name']} / {e['name']} (journal_chests.json, models)")
    # the camera of each creature's model, for moving and zooming it in the panel (cli/lib/journal_camera.py)
    from lib import journal_camera
    cams = journal_camera.views(db, [e['creature'] for e in out_enc], report)
    for e in out_enc:
        e['cam'] = cams.get(e['creature'])
    stats['cameras'] = len(cams)
    if collect is not None:
        collect.update(instances=out_inst, encounters=out_enc, items=loot.items, ct=ct)
    from lib import journal_caches
    caches = {i: c for i, c in journal_caches.contents(
        db, loot, lambda ip: (-loot.items[ip[0]]['Quality'], loot.items[ip[0]]['InventoryType'] or 99, loot.items[ip[0]]['name']),
        lambda ids: _load_items(db, loot.items, ids - set(loot.items)), report).items() if i in used_items}
    used_items.update(i for c in caches.values() for rows in c['loot'].values() for i, _, _ in rows)
    stats['caches'] = len(caches)
    lua = _emit(out_inst, out_enc, {i: loot.items[i] for i in used_items}, icons, caches)
    stats['items'] = len(used_items)
    stats['text_unresolved'] = text.unresolved
    stats['sections_dropped_retail_only'] = text.dropped
    stats['sentences_dropped_empty_token'] = text.emptied
    stats['sections_trimmed_retail_only'] = text.partial
    report += [f'  unresolved text token: {t!r}' for t in text.unresolved_samples]
    return lua, dict(stats)


STOCK_FILES = Path('/workspace/project/Zeppelin-Tools/Asset Library/STOCK/files')


_TILES = None

# instance maps no other zpak ships: retail's picture, 12 tiles, drawn for the same WorldMapArea bounds as ours
RETAIL_MAPS = ('RuinsofAhnQiraj',)


def retail_maps(zpak_dir: Path) -> List[str]:
    """Fetch the missing tiles of RETAIL_MAPS into zpak_dir's source-assets (BLPs are not in git). The world map (M) in
    the instance shows them too. Returns the tiles that could not be had: then the instance has no map."""
    from lib import retail
    failed = []
    for name in RETAIL_MAPS:
        out = zpak_dir / 'mpq' / 'source-assets' / 'Interface' / 'WorldMap' / name
        for n in range(1, 13):
            dst = out / f'{name}{n}.blp'
            if dst.exists():
                continue
            data = retail.fetch(retail.listfile()[0].get(f'interface/worldmap/{name}/{name}{n}.blp'.lower(), 0))
            if not data or data[:4] != b'BLP2':
                failed.append(dst.name)
                continue
            out.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
    return failed


def _world_map_tiles():
    """{folder (lower): {floor: tiles}} for every Interface\\WorldMap\\<folder>\\<folder><floor>_<tile>.blp the client
    gets: enabled zpak source-assets (patch-open-azeroth ships the Classic/TBC dungeon maps) plus stock (Wrath).
    Returns (dungeon floors, {zone folder (lower): tiles}, {folder: {file name: path}}, all lower case) - zone maps are
    <folder><1..12>.blp, no floor; the path is the file the client reads (zpak over stock, later stock MPQ over earlier)."""
    global _TILES
    if _TILES is not None:
        return _TILES
    import os
    roots = [p for p in (CLI_DIR.parent / 'zpaks').glob('*/mpq/source-assets')]
    roots += [STOCK_FILES / d for d in ('patch-enUS-3', 'patch-enUS-2', 'patch-enUS', 'patch-3', 'patch-2', 'patch',
                                        'locale-enUS', 'lichking', 'expansion', 'common-2', 'common')]
    floors: Dict[str, Dict[int, int]] = defaultdict(lambda: defaultdict(int))
    zone_tiles: Dict[str, set] = defaultdict(set)
    files: Dict[str, Dict[str, Path]] = defaultdict(dict)
    for root in roots:
        if not root.is_dir():
            continue
        for sub in root.iterdir():
            if sub.name.lower() != 'interface':
                continue
            for wm in sub.iterdir():
                if wm.name.lower() != 'worldmap':
                    continue
                for folder in wm.iterdir():
                    if not folder.is_dir():
                        continue
                    f = folder.name.lower()
                    for fn in os.listdir(folder):
                        files[f].setdefault(fn.lower(), folder / fn)
                        mt = re.fullmatch(re.escape(f) + r'(\d+)_(\d+)\.blp', fn.lower())
                        if mt:
                            floors[f][int(mt.group(1))] += 1
                        mz = re.fullmatch(re.escape(f) + r'(\d+)\.blp', fn.lower())
                        if mz and 1 <= int(mz.group(1)) <= 12:
                            zone_tiles[f].add(int(mz.group(1)))
    _TILES = (floors, {f: len(t) for f, t in zone_tiles.items()}, files)
    return _TILES


def _inst_sort(key, lfg):
    m = key[0]
    for d in range(0, 4):
        if (m, d) in lfg:
            return lfg[(m, d)]['min_level']
    return 999


def _chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def _load_items(db: _Db, cache: dict, ids):
    for chunk in _chunks(sorted(ids), 2000):
        for r in db.w("SELECT entry, name, Quality, class, subclass, InventoryType, displayid, AllowableClass, "
                      f"ItemLevel FROM item_template WHERE entry IN ({','.join(map(str, chunk))})"):
            cache[r['entry']] = r


def _emit_section(x: tuple) -> str:
    """{ depth, kind, title, body, icon, spellId[, when[, {difficulties} or false[, {[difficulty] = variant spell}
    [, {[difficulty] = variant body}]]]] }"""
    head = f"{{ {x[0]}, {x[1]}, {_lua_str(x[2])}, {_lua_str(x[3])}, {_lua_str(x[4])}, {x[5]}"
    when, ds, var, vbody = (list(x[6:10]) + ['', None, {}, {}])[:4]
    tail = []
    if vbody:
        tail = [_lua_str(when or ''), '{ ' + ', '.join(map(str, sorted(ds))) + ' }' if ds else 'false',
                '{ ' + ', '.join(f'[{d}] = {v}' for d, v in sorted(var.items())) + ' }',
                '{ ' + ', '.join(f'[{d}] = {_lua_str(t)}' for d, t in sorted(vbody.items())) + ' }']
    elif var:
        tail = [_lua_str(when or ''), '{ ' + ', '.join(map(str, sorted(ds))) + ' }' if ds else 'false',
                '{ ' + ', '.join(f'[{d}] = {v}' for d, v in sorted(var.items())) + ' }']
    elif ds:
        tail = [_lua_str(when or ''), '{ ' + ', '.join(map(str, sorted(ds))) + ' }']
    elif when:
        tail = [_lua_str(when)]
    return head + ''.join(', ' + t for t in tail) + ' }'


def _emit(instances, encounters, items, icons, caches) -> str:
    L = ['-- GENERATED by `zep build journal` (cli/lib/journal.py) from the live world + DBC databases - do not edit.',
         '-- ACF-248 Encounter Journal data, read by ZepJournal.lua.',
         '--   instances[i] = { map, name, mname (Map.dbc = GetInstanceInfo name), exp (1-based tier), raid, tex (LFG art), diffs = { {d, label, levels} },'
         ' enc = { encounter index } }',
         '--   instances[i].lore = retail journal instance text; dmap/floors = Interface\\WorldMap\\<dmap>\\<dmap><floor>_<1..12> tiles',
         '--   instances[i].zone = AreaTable zone id: an open-world zone (rares + world bosses); its map = <dmap>\\<dmap><1..12>, encounters[i].pins = { x, y, ... } (0-1 on that map) = its camps, mark = { x, y } its one marker on the zone page, level = "23" or "60-61", paths = { { x, y, ... } } patrol routes (closed), quests = { questId, ... } the trophy quests of a rare (green tick when one is done), instances[i].art = Interface\\ZepJournal\\<art> zone card (256x128)',
         '--   instances[i].over = { name, width, height, x, y, ... }: the explored-area pictures laid over a zone map (WorldMapOverlay.dbc), <dmap>\\<name><1..n>, pixels on the 1002 x 668 map; tiles = { [name .. n] = { width, height } }: files of another size than the next power of two',
         '--   encounters[i] = { name, creature, loot = { [difficulty] = { itemId, chance x10, pool, ... } } (pool 0 = rolls alone, n = pool n), picks = { [difficulty] = { items pool n drops } }, desc,'
         ' sections = { { depth, kind (1 creature, 2 ability, 3 overview), title, body, icon, spellId[, when[, { difficulties } or false[, { [difficulty] = variant spellId }]]] } } }',
         '--   encounters[i].desc = its story (retail, else cli/data/journal_stories.txt); places = { floor, x, y, ... } where a dungeon or raid boss stands on the map (0-1, all on one floor; floor 0 = <dmap><1..12>, no floor number); info = "Rare. 4 spawn points. Patrols." (zones)',
         '--   encounters[i].mark = { x, y } of a boss: its marker on the instance page, on the floor of places (on the skull painted into the map where there is one, cli/lib/journal_skulls.py); also = { floor, x, y, ... }: his markers on further floor pictures that show his room again',
         '--   encounters[i].cam = { distance, middle y, z, fov, max zoom, own camera 1/0, rise, start zoom, y, z over a map, start zoom, y, z at full height[, far clip, reach, camera x, y, z] } of the creature\'s model (cli/lib/journal_camera.py)',
         '--   ZepJournalItems[id] = { name, quality, icon, inventoryType, class, subclass, allowableClass, itemLevel }',
         '--   ZepJournalCaches[id] = { loot = { [class id] = { itemId, chance x10, pool, ... } }, picks = { [class id] = { 1 } } }: what is inside a cache item, per class, in the shape of an encounter\'s loot',
         'ZepJournalData = {',
         '\ttiers = { ' + ', '.join(_lua_str(e) for e in EXPANSIONS) + ' },',
         '\tfold = { ' + ', '.join(f'[{_lua_str(c)}] = {_lua_str(z)}' for c, z in
                                   sorted(__import__('lib.journal_zones', fromlist=['x']).FOLD_NAMES.items())) + ' },',
         '\tinstances = {']
    for i in instances:
        diffs = ', '.join(f'{{ {d}, {_lua_str(lab)}, {_lua_str(lv)} }}' for d, lab, lv in i['diffs'])
        L.append(f"\t\t{{ map = {i['map']}, name = {_lua_str(i['name'])}, mname = {_lua_str(i['mname'])}, exp = {i['exp'] + 1}, "
                 f"raid = {'true' if i['raid'] else 'false'}, tex = {_lua_str(i['tex'])}, diffs = {{ {diffs} }}, "
                 f"enc = {{ {', '.join(map(str, i['enc']))} }}, lore = {_lua_str(i['lore'])}"
                 + (f", dmap = {_lua_str(i['dmap'][0])}, floors = {{ {', '.join(map(str, i['dmap'][1]))} }}" if i['dmap'] else '')
                 + (f", zone = {i['zone']}" if i.get('zone') else '')
                 + (f", art = {_lua_str(i['art'])}" if i.get('art') else '')
                 + (", over = { " + ', '.join(f'{_lua_str(n)}, {w}, {h}, {x}, {y}' for n, w, h, x, y in i['over'][0]) + " }"
                    if i.get('over') and i['over'][0] else '')
                 + (", tiles = { " + ', '.join(f'[{_lua_str(n)}] = {{ {w}, {h} }}' for n, (w, h) in i['over'][1].items()) + " }"
                    if i.get('over') and i['over'][1] else '')
                 + (f", cont = {i['cont']}" if i.get('cont') is not None else '')
                 + " },")
    L += ['\t},', '\tencounters = {']
    for e in encounters:
        parts = []
        for d, keep in sorted(e['loot'].items()):
            flat = ', '.join(f'{i}, {max(1, round(p * 10))}, {g}' for i, p, g in keep)
            parts.append(f'[{d}] = {{ {flat} }}')
        picks = ', '.join(f"[{d}] = {{ {', '.join(map(str, pk))} }}" for d, pk in sorted(e['picks'].items()) if pk)
        secs = ', '.join(_emit_section(x) for x in e['sections'])
        L.append(f"\t\t{{ name = {_lua_str(e['name'])}, creature = {e['creature']}, loot = {{ {', '.join(parts)} }}, picks = {{ {picks} }}, "
                 + ("trash = true, " if e.get('trash') else "") + ("optional = true, " if e.get('optional') else "")
                 + (f"only = {{ {', '.join(map(str, e['only']))} }}, " if e.get('only') else "")
                 + (f"cam = {{ {', '.join(f'{v:.4g}' for v in e['cam'])} }}, " if e.get('cam') else "")
                 + (f"level = {_lua_str(e['level'])}, " if e.get('level') else "")
                 + (f"quests = {{ {', '.join(map(str, e['quests']))} }}, " if e.get('quests') else "")
                 + (f"pins = {{ {', '.join(f'{x}, {y}' for x, y in e['pins'])} }}, " if e.get('pins') else "")
                 + (f"places = {{ {', '.join(f'{f}, {x}, {y}' for f, x, y in e['places'])} }}, " if e.get('places') else "")
                 + (f"info = {_lua_str(e['info'])}, " if e.get('info') else "")
                 + (f"mark = {{ {e['mark'][0]}, {e['mark'][1]} }}, " if e.get('mark') else "")
                 + (f"also = {{ {', '.join(f'{f}, {x}, {y}' for f, x, y in e['also'])} }}, " if e.get('also') else "")
                 + ("paths = { " + ', '.join('{ ' + ', '.join(f'{x}, {y}' for x, y in r) + ' }' for r in e['paths']) + " }, "
                    if e.get('paths') else "")
                 + f"desc = {_lua_str(e['desc'])}, sections = {{ {secs} }} }},")
    L += ['\t},', '};', 'ZepJournalItems = {']
    for iid in sorted(items):
        it = items[iid]
        icon = icons.get(it['displayid']) or 'INV_Misc_QuestionMark'
        L.append(f"\t[{iid}] = {{ {_lua_str(it['name'])}, {it['Quality']}, {_lua_str(icon)}, {it['InventoryType']}, "
                 f"{it['class']}, {it['subclass']}, {it['AllowableClass'] & 0xFFFFFFFF if it['AllowableClass'] != -1 else -1}, "
                 f"{it['ItemLevel']} }},")
    L += ['};', 'ZepJournalCaches = {']
    for iid, c in sorted(caches.items()):
        rows = ', '.join(f"[{k}] = {{ {', '.join(f'{i}, {max(1, round(p * 10))}, {g}' for i, p, g in v)} }}"
                         for k, v in sorted(c['loot'].items()))
        picks = ', '.join(f"[{k}] = {{ {', '.join(map(str, v))} }}" for k, v in sorted(c['picks'].items()) if v)
        L.append(f"\t[{iid}] = {{ loot = {{ {rows} }}, picks = {{ {picks} }} }},")
    L.append('};')
    return '\n'.join(L) + '\n'


def find_skulls() -> Dict[str, list]:
    """Look for the boss skulls painted into every instance's map art again (cli/lib/journal_skulls.py)."""
    from lib import journal_skulls
    retail_maps(CLI_DIR.parent / 'zpaks' / 'zep-options')
    floors, zone_tiles, files = _world_map_tiles()
    todo = []
    for r in _Db().d("SELECT DISTINCT area_name FROM worldmaparea WHERE map_id IN (SELECT map_id FROM dungeonencounter)"):
        f = (r['area_name'] or '').lower()
        todo += [(f, n) for n, tiles in floors.get(f, {}).items() if tiles >= 12]
        todo += [(f, 0)] if zone_tiles.get(f, 0) >= 12 else []
    return journal_skulls.find(todo, files)


def write(zpak_dir: Path, report: Optional[list] = None, refresh_retail: bool = False,
          collect: Optional[dict] = None) -> dict:
    """Generate and write ZepJournalData.lua into zpak_dir's source- and parsed-assets."""
    failed = retail_maps(zpak_dir)
    if failed and report is not None:
        report.append(f"  retail map tiles not found: {', '.join(failed)}")
    lua, stats = build(report, refresh_retail, collect)
    src = zpak_dir / 'mpq' / 'source-assets' / DATA_REL
    parsed = zpak_dir / 'mpq' / 'parsed-assets' / Path(*(p.upper() for p in DATA_REL.parts))
    for t in (src, parsed):
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_text(lua)
    stats['bytes'] = len(lua.encode())
    stats['zone_art'] = __import__('lib.journal_zones', fromlist=['x']).write_art(zpak_dir)
    return stats
