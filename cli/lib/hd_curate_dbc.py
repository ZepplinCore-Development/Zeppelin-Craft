"""F-216 build integration: the DBC side of the curated HD collection.

The curated zpak takes patch-hd-everything's DBC slot (priority 30, nothing applies
before it). Its dbc/ folder holds, in filename (= apply) order:
  1. [BASE,F-049]_*.sql   Maribeth's pack data, copied as is (today's state)
  2. [F-216]_<table>.sql  overrides: every row a model-viewer choice needs from a
                          pack other than the base, as one consolidated statement
                          per row (UPDATE of the columns that differ from the base
                          state; DELETE + INSERT for rows stock does not have)
  3. [I-xxx]_*.sql        our own fixes that lived in Maribeth's zpak, still last

Rows are typed by the live DBC schema (column names and types), so emitted values
match what the DBC database stores; stock comes from the clean client's WDBC files.
"""
import struct
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from lib import model_sources as ms

# table -> (stock WDBC file, key columns)
TABLES = {
    'creaturedisplayinfo': ('CreatureDisplayInfo.dbc', ('id',)),
    'creaturemodeldata': ('CreatureModelData.dbc', ('id',)),
    'creaturedisplayinfoextra': ('CreatureDisplayInfoExtra.dbc', ('id',)),
    'charsections': ('CharSections.dbc', ('id',)),
    'characterfacialhairstyles': ('CharacterFacialHairStyles.dbc', ('race', 'gender', 'variation_id')),
    'charhairgeosets': ('CharHairGeosets.dbc', ('id',)),
}

_schema_cache: Dict[str, List[Tuple[str, str]]] = {}


_unsigned: Dict[str, set] = {}     # table -> its UNSIGNED int columns (schema() fills it)


def _col_lit(table: str, col: str, v) -> str:
    """_lit, with a 32-bit int written in the column's signedness: the WDBC and the pack SQL give -1 where the
    dbc database column is UNSIGNED (blood_id, missile_attachment, start_anim_id: ERROR 1264 at rebuild),
    and 4294967295 where it is signed."""
    if v is None:
        # a column the source row lacks (the other-locale strings of a pack's custom spell: 'None' in the SQL,
        # ERROR 1054 at rebuild): the column type's empty value, as the WDBC would hold it
        kind = dict(schema(table)).get(col, 'int')
        return "''" if kind == 'str' else '0'
    if isinstance(v, int) and not isinstance(v, bool):
        if col in _unsigned.get(table, ()):
            if v < 0:
                v &= 0xFFFFFFFF
        elif v >= 2**31 and v < 2**32:
            v -= 2**32
    return _lit(v)


def schema(table: str) -> List[Tuple[str, str]]:
    """[(column, kind)] in table order; kind = 'int' | 'float' | 'str'."""
    if table not in _schema_cache:
        import subprocess
        import sys
        r = subprocess.run([sys.executable, '-m', 'cli.zep', 'dbc', 'info', 'query', f'SHOW COLUMNS FROM {table}'],
                           cwd=str(Path(__file__).resolve().parents[2]), capture_output=True, text=True)
        cols = []
        for line in r.stdout.splitlines():
            parts = line.split('\t')
            if len(parts) < 2 or parts[0] in ('Field',) or ' ' in parts[0]:
                continue
            t = parts[1].lower()
            # the DBC database stores DBC floats as decimal(38,16): read as float from the WDBC
            # (as int they came out as bit patterns - model_scale 1065353216 - in any stock-copied row)
            kind = 'float' if ('float' in t or 'double' in t or 'decimal' in t) else 'str' if ('char' in t or 'text' in t) else 'int'
            cols.append((parts[0], kind))
            if kind == 'int' and 'unsigned' in t:
                _unsigned.setdefault(table, set()).add(parts[0])
        if not cols:
            raise RuntimeError(f'no schema for {table}: {r.stderr[-300:]}')
        _schema_cache[table] = cols
    return _schema_cache[table]


def meta(table: str) -> Tuple[str, Tuple[str, ...]]:
    """(stock WDBC file name, key columns) for any DBC table."""
    if table in TABLES:
        return TABLES[table]
    names = {p.name.lower(): p.name for p in ms.STOCK_DBC_DIR.glob('*.dbc')}
    fn = names.get(f'{table}.dbc')
    if not fn:
        raise RuntimeError(f'no stock DBC for {table}')
    cols = [c for c, _ in schema(table)]
    return fn, ('id',) if 'id' in cols else (cols[0],)


def _key(table: str, row: dict) -> tuple:
    return tuple(row[k] for k in meta(table)[1])


def stock_rows(table: str) -> Dict[tuple, dict]:
    """Stock rows from the clean client's WDBC, typed by the live schema."""
    return wdbc_rows(table, (ms.STOCK_DBC_DIR / meta(table)[0]).read_bytes())


def wdbc_rows(table: str, data: bytes) -> Dict[tuple, dict]:
    """Rows of any WDBC file of this table (stock, or a community pack's), typed by the live schema."""
    cols = schema(table)
    n, fc, rs, _ = struct.unpack_from('<4I', data, 4)
    if fc != len(cols):
        raise RuntimeError(f'{table}: WDBC has {fc} fields, schema {len(cols)}')
    strings = data[20 + n * rs:]
    out = {}
    for i in range(n):
        o = 20 + i * rs
        row = {}
        for j, (name, kind) in enumerate(cols):
            raw = data[o + 4 * j: o + 4 * j + 4]
            if kind == 'float':
                v = struct.unpack('<f', raw)[0]
            elif kind == 'str':
                off = struct.unpack('<I', raw)[0]
                v = strings[off:strings.index(b'\0', off)].decode('utf-8', 'replace')
            else:
                v = struct.unpack('<i', raw)[0]
            row[name] = v
        out[_key(table, row)] = row
    return out


def _coerce(table: str, row: dict) -> dict:
    kinds = dict(schema(table))
    out = {}
    for k, v in row.items():
        kk = k.lower()
        kind = kinds.get(kk)
        if kind == 'float' and v is not None and not isinstance(v, str):
            v = float(v)
        elif kind == 'int' and isinstance(v, float) and v.is_integer():
            v = int(v)
        elif kind == 'int' and isinstance(v, int) and v > 0x7FFFFFFF:
            v -= 1 << 32                                  # uint32 literal of a signed column
        out[kk] = v
    return out


def apply_files(table: str, rows: Dict[tuple, dict], files: Iterable[Path]) -> Dict[tuple, dict]:
    """Apply the INSERT / INSERT SET / UPDATE / DELETE statements for `table`."""
    import re
    rows = {k: dict(v) for k, v in rows.items()}
    tname = re.compile(rf'(?is)^\s*(insert|replace|update|delete)\b[^;]*?`?{table}`?(\s|\(|$)')
    for f in files:
        for stmt in ms._split_statements(f.read_text(errors='replace')):
            m = tname.match(stmt)
            if not m:
                continue
            kind = m.group(1).lower()
            if kind in ('insert', 'replace'):
                cm = re.search(rf'(?is)`?{table}`?\s*\(([^)]*)\)\s*values\s*(.*)$', stmt)
                if cm:
                    cols = [c.strip(' `\n\t').lower() for c in cm.group(1).split(',')]
                    new = [dict(zip(cols, vals)) for vals in ms._tuple_values(cm.group(2))]
                else:
                    sp = re.split(r'(?is)\bset\b', stmt, 1)
                    new = [{k.lower(): ms._val(v) for k, v in ms._ASSIGN_RE.findall(sp[1])}] if len(sp) == 2 else []
                for r in new:
                    r = _coerce(table, r)
                    rows[_key(table, r)] = r
                continue
            # col LIKE 'text%' ([I-135]) is not known to the scan's parser: taken out here, matched below
            likes = []
            stmt = re.sub(r"(?i)`?(\w+)`?\s+like\s+'([^']*)'\s+and\s+|\s+and\s+`?(\w+)`?\s+like\s+'([^']*)'",
                          lambda m_: likes.append((m_.group(1) or m_.group(3), m_.group(2) or m_.group(4))) or '', stmt)
            likes = [(c_.lower(), re.compile('.*'.join('.'.join(re.escape(y) for y in x.split('_')) for x in t_.split('%')), re.I | re.S))
                     for c_, t_ in likes]
            preds = ms._parse_where(stmt)
            if preds is None:
                raise RuntimeError(f'{f.name}: unsupported WHERE: {" ".join(stmt.split())[:160]}')
            if meta(table)[1] == ('id',) and len(preds) == 1 and preds[0][0] == 'id' and preds[0][1] in ('=', 'in'):
                hits = [(int(v),) for v in preds[0][2] if (int(v),) in rows]      # fast path: by id
            else:
                hits = [k for k, r in rows.items() if ms._match(r, preds)]
            hits = [k for k in hits if all(x.fullmatch(str(rows[k].get(c_) or '')) for c_, x in likes)]
            if kind == 'delete':
                for k in hits:
                    rows.pop(k, None)
            else:
                sets = _coerce(table, {k.lower(): ms._val(v) for k, v in ms._ASSIGN_RE.findall(
                    re.split(r'(?is)\bwhere\b', re.split(r'(?is)\bset\b', stmt, 1)[1])[0])})
                for k in hits:
                    rows[k] = {**rows[k], **sets}
    return rows


def _zpak_files(craft_root: Path, zpak: str, table: str, base_only: bool = False) -> List[Path]:
    from lib.model_sources import pack_dir
    d = pack_dir(zpak) / 'dbc'
    fs = sorted(p for p in d.glob('*.sql') if p.name.lower().endswith(f'_{table}.sql'))
    if base_only:
        fs = [p for p in fs if p.name.startswith('[BASE,')]
    return fs


def _same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(float(a) - float(b)) <= 1e-5 * max(1.0, abs(float(a)), abs(float(b)))
        except (TypeError, ValueError):
            return False
    if isinstance(a, str) or isinstance(b, str):
        return str(a).lower() == str(b).lower()
    return a == b


def _lit(v) -> str:
    if isinstance(v, str):
        # backslash first: a stock name ending in one ('Stoneharry\\') swallowed its closing quote
        return "'" + v.replace('\\', '\\\\').replace("'", "''") + "'"
    if isinstance(v, float):
        return repr(round(v, 6))
    return str(v)


class Layers:
    """Typed table states: stock, the curated base (stock + Maribeth's [BASE] files)
    and each candidate source's own state (stock + that zpak's files for the table)."""

    BASE_ZPAK = 'patch-hd-everything'

    def __init__(self, craft_root: Path):
        self.root = craft_root
        self._stock: Dict[str, dict] = {}
        self._state: Dict[Tuple[str, str], dict] = {}

    def stock(self, table: str) -> Dict[tuple, dict]:
        if table not in self._stock:
            self._stock[table] = stock_rows(table)
        return self._stock[table]

    def state(self, table: str, source: str) -> Dict[tuple, dict]:
        """'base' = what the curated zpak's [BASE] files produce; 'stock'; or a zpak."""
        k = (table, source)
        if k not in self._state:
            if source == 'stock':
                self._state[k] = self.stock(table)
            elif source in ('base', self.BASE_ZPAK):
                # the base pack's own [I-xxx] fixes apply after the overrides anyway
                self._state[k] = apply_files(table, self.stock(table),
                                             _zpak_files(self.root, self.BASE_ZPAK, table, base_only=True))
            else:
                self._state[k] = apply_files(table, self.stock(table), _zpak_files(self.root, source, table))
        return self._state[k]

    def live(self, table: str) -> Dict[tuple, dict]:
        """What the curated zpak ships today (ACI-395): stock + its generated [F-216]_<table>.sql."""
        k = (table, 'curated zpak')
        if k not in self._state:
            f = self.root / 'zpaks' / 'zep-hd-curated' / 'dbc' / f'[F-216]_{table}.sql'
            self._state[k] = apply_files(table, self.stock(table), [f] if f.is_file() else [])
        return self._state[k]

    def own_fixes(self, table: str, rows: Dict[tuple, dict]) -> Dict[tuple, dict]:
        """rows with the zpak's hand-written SQL ([I-nnn]_*.sql) on top: what the client reads in the end. Every file,
        whatever its name: [I-604]_creaturedisplayinfo_skins.sql does not end in the table's name."""
        d = self.root / 'zpaks' / 'zep-hd-curated' / 'dbc'
        fs = sorted(p for p in d.glob('*.sql') if not p.name.startswith('[F-216]'))
        return apply_files(table, rows, fs)

    def apply_row_fixes(self, assets_of: Dict[str, dict]) -> int:
        """pack_row_fixes.json on the pack states too: the scan corrects its own copy of the rows, but curate builds
        the SQL from these (display 2002 went back to the pack's scale 0.2, ACI-616)."""
        import json
        t, n = 'creaturedisplayinfo', 0
        fixes = {k.lower(): v for k, v in json.loads(ms.PACK_ROW_FIXES.read_text()).items() if not k.startswith('_')}
        for path, fx in fixes.items():
            for name, assets in assets_of.items():
                if path not in assets:
                    continue
                for src in [name] + (['base'] if name == self.BASE_ZPAK else []):
                    st = self.state(t, src)
                    for did, cols in (fx.get('rows') or {}).items():
                        new = ms.fixed_pack_row(st[(int(did),)], cols) if (int(did),) in st else None
                        if new is not None:
                            st[(int(did),)] = new
                            n += 1
        return n


def row_needs(result: dict, choices: Dict[str, dict], layers: Layers) -> Dict[Tuple[str, tuple], Dict[str, set]]:
    """(table, key) -> {source: displays} for every DBC row a choice depends on."""
    needs: Dict[Tuple[str, tuple], Dict[str, set]] = {}

    def need(table, key, src, did):
        needs.setdefault((table, key), {}).setdefault(src, set()).add(did)

    for did_s, c in choices.items():
        if not did_s.isdigit():
            continue                      # game objects / items: no DBC rows of their own
        did, src = int(did_s), c['source']
        cdi = layers.state('creaturedisplayinfo', src).get((did,))
        if not cdi:
            continue
        need('creaturedisplayinfo', (did,), src, did)
        mid = int(cdi.get('model_id') or 0)
        if mid:
            need('creaturemodeldata', (mid,), src, did)
        ext = int(cdi.get('extended_display_info_id') or 0)
        if ext:
            need('creaturedisplayinfoextra', (ext,), src, did)
            x = layers.state('creaturedisplayinfoextra', src).get((ext,))
            if x:
                race, sex = int(x.get('race') or 0), int(x.get('gender') or 0)
                # the race model's geoset + skin tables come with the pick of that body
                for t in ('characterfacialhairstyles', 'charhairgeosets', 'charsections'):
                    for k, r in layers.state(t, src).items():
                        if r.get('race') == race and r.get('gender') == sex:
                            need(t, k, src, did)
                    for k, r in layers.state(t, 'base').items():
                        if r.get('race') == race and r.get('gender') == sex:
                            need(t, k, src, did)
    return needs


def resolve_rows(needs: Dict[Tuple[str, tuple], Dict[str, set]], layers: Layers):
    """-> ({(table, key): wanted row or None}, collisions). The majority of displays
    wins a row that several picks disagree on."""
    wanted: Dict[Tuple[str, tuple], Optional[dict]] = {}
    collisions = []
    for (table, key), by_src in sorted(needs.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        cands: Dict[str, Tuple[Optional[dict], set, List[str]]] = {}
        for src, dids in by_src.items():
            row = layers.state(table, src).get(key)
            sig = repr(sorted(row.items())) if row else 'ABSENT'
            if sig not in cands:
                cands[sig] = (row, set(), [])
            cands[sig][1].update(dids)
            cands[sig][2].append(src)
        ranked = sorted(cands.values(), key=lambda t: -len(t[1]))
        want, dids, srcs = ranked[0]
        if len(ranked) > 1:
            collisions.append({'table': table, 'key': list(key), 'kept': f"{'/'.join(srcs)} ({len(dids)} displays)",
                               'lost': [f"{'/'.join(s)} ({len(d)} displays)" for _, d, s in ranked[1:]],
                               'displays': {'/'.join(s): sorted(map(str, d)) for _, d, s in ranked}})
        wanted[(table, key)] = want
    return wanted, collisions


def base_tables(layers: Layers) -> List[str]:
    """Every table the base pack's [BASE] files touch."""
    out = set()
    from lib.model_sources import pack_dir
    for f in (pack_dir(layers.BASE_ZPAK) / 'dbc').glob('[[]BASE,*.sql'):
        out.add(f.name.split(']_', 1)[1][:-4].lower())
    return sorted(out)


def final_state(table: str, layers: Layers, wanted: Dict[Tuple[str, tuple], Optional[dict]],
                keep_live: bool = False) -> Dict[tuple, dict]:
    """The curated collection's rows: the base pack's state (keep_live: what the zpak ships today), with
    every row a pick depends on replaced by the picked source's row."""
    rows = dict(layers.live(table) if keep_live else layers.state(table, 'base'))
    for (t, key), row in wanted.items():
        if t != table:
            continue
        if row is None:
            rows.pop(key, None)
        else:
            rows[key] = row
    return rows


def stock_diff_sql(table: str, final: Dict[tuple, dict], stock: Dict[tuple, dict],
                   touched: Optional[set] = None) -> List[str]:
    """Stock -> curated, one statement per row: UPDATE of the columns that differ
    from STOCK; DELETE + INSERT for rows stock does not have; DELETE for stock rows
    the curated state removes.
    touched = WHERE clauses the previous version of this file wrote. A row that drops out
    of the curated state (back to stock) would otherwise vanish from the file, and a DB
    that applied the old file keeps the old value forever (I-395: cow model 155 stayed on
    a cow2.m2 the pack no longer shipped -> blue cube). Such rows get a full restore to
    stock, or a DELETE when stock has no row."""
    cols = [c for c, _ in schema(table)]
    keyc = meta(table)[1]
    out = []

    def where(key):
        return ' AND '.join(f'`{k}` = {_col_lit(table, k, v)}' for k, v in zip(keyc, key))
    for key in sorted(set(final) | set(stock), key=lambda k: tuple(str(x) for x in k) if any(isinstance(x, str) for x in k) else k):
        f, st = final.get(key), stock.get(key)
        if f is None:
            out.append(f'DELETE FROM `{table}` WHERE {where(key)};')
        elif st is None:
            out.append(f'DELETE FROM `{table}` WHERE {where(key)};')
            out.append(f'INSERT INTO `{table}` (' + ', '.join(f'`{c}`' for c in cols) + ') VALUES ('
                       + ', '.join(_col_lit(table, c, f.get(c)) for c in cols) + ');')
        else:
            diff = [c for c in cols if not _same(f.get(c), st.get(c))]
            if diff:
                out.append(f'UPDATE `{table}` SET ' + ', '.join(f'`{c}` = {_col_lit(table, c, f.get(c))}' for c in diff)
                           + f' WHERE {where(key)};')
            elif touched and where(key) in touched:
                out.append(f'UPDATE `{table}` SET ' + ', '.join(f'`{c}` = {_col_lit(table, c, st.get(c))}' for c in cols if c not in keyc)
                           + f' WHERE {where(key)};')
    if touched:
        live = {where(k) for k in set(final) | set(stock)}
        out.extend(f'DELETE FROM `{table}` WHERE {w};' for w in sorted(touched - live))
    return out


def previous_touched(table: str, dbc_dir: Optional[Path]) -> set:
    """WHERE clauses the current [F-216]_<table>.sql writes (see stock_diff_sql touched)."""
    import re
    f = dbc_dir / f'[F-216]_{table}.sql' if dbc_dir else None
    if not f or not f.is_file():
        return set()
    return {m.group(1) for m in re.finditer(r'^(?:UPDATE|DELETE FROM) `[^`]+`.*? WHERE (.+);$', f.read_text(), re.M)}


def pack_dbc_sql(dbc_dirs: Iterable[Path]) -> Dict[str, List[str]]:
    """An Asset Library pack that ships binary DBCs (DBFilesClient/ in its extracted MPQs) -> the stock diff
    of each display table in TABLES, as the dbc/*.sql the model viewer and curate read (parse_zpak_dbc).
    dbc_dirs in client load order: a table shipped by several MPQs takes the last one's file."""
    files: Dict[str, Path] = {}
    for d in dbc_dirs:
        if d.is_dir():
            for f in d.iterdir():
                if f.suffix.lower() == '.dbc' and f.stem.lower() in TABLES:
                    files[f.stem.lower()] = f
    return {t: stock_diff_sql(t, wdbc_rows(t, f.read_bytes()), stock_rows(t)) for t, f in sorted(files.items())}


def curated_sql(layers: Layers, wanted: Dict[Tuple[str, tuple], Optional[dict]],
                prev_dbc_dir: Optional[Path] = None, keep_live: bool = False) -> Dict[str, List[str]]:
    """{table: statements} for every table the base pack or a pick touches, or the previous
    curated file touched (prev_dbc_dir = the zpak's dbc/, read before it is rewritten)."""
    prev = {}
    if prev_dbc_dir and prev_dbc_dir.is_dir():
        for f in prev_dbc_dir.glob('[[]F-216[]]_*.sql'):
            t = f.stem[len('[F-216]_'):]
            prev[t] = previous_touched(t, prev_dbc_dir)
    tables = sorted(set(base_tables(layers)) | {t for t, _ in wanted} | {t for t in prev if t in TABLES})
    return {t: stock_diff_sql(t, final_state(t, layers, wanted, keep_live), layers.stock(t), prev.get(t)) for t in tables}
