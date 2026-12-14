"""Quest gate audit: which stock quests have their availability gates changed, and by which SQL file.

Gates = the fields that decide whether a character is offered a quest:
  quest_template        MinLevel, AllowableRaces
  quest_template_addon  PrevQuestID, NextQuestID, ExclusiveGroup, BreadcrumbForQuestId, MaxLevel,
                        AllowableClasses, RequiredSkillID/Points, Required{Min,Max}Rep{Faction,Value}

Method: replay every world SQL file `zep world sql` applies, in its apply order
(commands.sql.collect_all_sql_files), keeping only statements on those two tables.
The state after the core-azerothcore base + AC update files is STOCK; every later write is
attributed to its file. The replayed end state is compared with the live database: a live value no
replayed file explains is reported as `unexplained` (written by C++, a generator, a statement this
parser skips, or by hand).
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

QT, QA = 'quest_template', 'quest_template_addon'
GATES = {
    QT: ['MinLevel', 'AllowableRaces'],
    QA: ['PrevQuestID', 'NextQuestID', 'ExclusiveGroup', 'BreadcrumbForQuestId', 'MaxLevel',
         'AllowableClasses', 'RequiredSkillID', 'RequiredSkillPoints', 'RequiredMinRepFaction',
         'RequiredMinRepValue', 'RequiredMaxRepFaction', 'RequiredMaxRepValue'],
}
CRAFT = Path(__file__).resolve().parents[2]
UNKNOWN = '?'


# --------------------------------------------------------------------------- SQL tokenising
def _statements(text: str):
    """Split SQL into statements on ';' outside quotes and comments; comments dropped."""
    out, buf, i, n = [], [], 0, len(text)
    q = None
    while i < n:
        c = text[i]
        if q:
            buf.append(c)
            if c == '\\':
                buf.append(text[i + 1:i + 2]); i += 2; continue
            if c == q:
                if text[i + 1:i + 2] == q:
                    buf.append(q); i += 2; continue
                q = None
            i += 1; continue
        if c in "'\"`":
            q = c; buf.append(c); i += 1; continue
        if c == '-' and text.startswith('--', i):
            j = text.find('\n', i); i = n if j < 0 else j; continue
        if c == '#':
            j = text.find('\n', i); i = n if j < 0 else j; continue
        if c == '/' and text.startswith('/*', i):
            j = text.find('*/', i + 2); i = n if j < 0 else j + 2; continue
        if c == ';':
            s = ''.join(buf).strip()
            if s:
                out.append(s)
            buf = []; i += 1; continue
        buf.append(c); i += 1
    s = ''.join(buf).strip()
    if s:
        out.append(s)
    return out


def _values(s: str):
    """Comma-separated SQL values (top level) -> list of raw tokens."""
    vals, buf, q, depth, i = [], [], None, 0, 0
    while i < len(s):
        c = s[i]
        if q:
            buf.append(c)
            if c == '\\':
                buf.append(s[i + 1:i + 2]); i += 2; continue
            if c == q:
                if s[i + 1:i + 2] == q:
                    buf.append(q); i += 2; continue
                q = None
        elif c in "'\"":
            q = c; buf.append(c)
        elif c == '(':
            depth += 1; buf.append(c)
        elif c == ')':
            depth -= 1; buf.append(c)
        elif c == ',' and depth == 0:
            vals.append(''.join(buf).strip()); buf = []
        else:
            buf.append(c)
        i += 1
    if buf or vals:
        vals.append(''.join(buf).strip())
    return vals


def _tuples(s: str):
    """'(a,b),(c,d)' -> [[a,b],[c,d]] at top level."""
    out, i, n = [], 0, len(s)
    while i < n:
        if s[i] != '(':
            i += 1; continue
        depth, q, j = 0, None, i
        while j < n:
            c = s[j]
            if q:
                if c == '\\':
                    j += 2; continue
                if c == q:
                    q = None
            elif c in "'\"":
                q = c
            elif c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out.append(_values(s[i + 1:j]))
        i = j + 1
    return out


_NUM = re.compile(r'^-?\d+$')


def _num(tok: str, env: dict):
    t = tok.strip().strip("'\"").strip()
    if _NUM.match(t):
        return int(t)
    if t.startswith('@') and t.lower() in env:
        return env[t.lower()]
    m = re.fullmatch(r'(@\w+)\s*([+-])\s*(\d+)', t)
    if m and m.group(1).lower() in env:
        b = env[m.group(1).lower()]
        return b + int(m.group(3)) if m.group(2) == '+' else b - int(m.group(3))
    if t.upper() == 'NULL':
        return 0
    return UNKNOWN


def _col(name: str) -> str:
    return name.strip().strip('`').strip()


def _table(name: str):
    t = _col(name.split('.')[-1]).lower()
    return QT if t == QT else QA if t == QA else None


def _balanced(s: str) -> bool:
    d = 0
    for c in s:
        d += c == '('
        d -= c == ')'
        if d < 0:
            return False
    return d == 0


_TOK = re.compile(r"\s*(<=|>=|<>|!=|=|<|>|\||&|~|\+|-|\*|\(|\)|,|-?\d+|@\w+|`?\w+`?)", re.I)


def _pyexpr(expr: str, fields, env: dict):
    """SQL expression over tracked fields -> Python source, or None if it uses anything else."""
    out, pos, e = [], 0, expr.strip()
    fl = {f.lower(): f for f in fields}
    while pos < len(e):
        m = _TOK.match(e, pos)
        if not m or m.end() == pos:
            return None
        t, pos = m.group(1), m.end()
        u = t.strip('`').upper()
        if t in ('=',):
            out.append('==')
        elif t in ('<>', '!='):
            out.append('!=')
        elif t in ('<=', '>=', '<', '>', '|', '&', '~', '+', '-', '*', '(', ')', ','):
            out.append(t)
        elif re.fullmatch(r'-?\d+', t):
            out.append(t)
        elif t.startswith('@'):
            if t.lower() not in env:
                return None
            out.append(str(env[t.lower()]))
        elif u in ('AND', 'OR', 'NOT', 'IN'):
            out.append(u.lower())
        elif t.strip('`').lower() in fl:
            out.append(f"r[{fl[t.strip('`').lower()]!r}]")
        else:
            return None
    src = ' '.join(out)
    # SQL 'x in (a, b)' works as Python tuple membership; a 1-element list needs a trailing comma
    src = re.sub(r'in \( (-?\d+) \)', r'in (\1,)', src)
    try:
        compile(src, '<sql>', 'eval')
    except SyntaxError:
        return None
    return src


def _where_ids(where: str, env: dict):
    """IDs selected by a WHERE that only filters on ID. None = not a pure-ID filter."""
    w = re.sub(r'\s+', ' ', where).strip().rstrip(';')
    w = re.sub(r'`?(?:\w+\.)?`?ID`?', 'ID', w, flags=re.I)
    w = w.strip()
    while w.startswith('(') and w.endswith(')') and _balanced(w[1:-1]):
        w = w[1:-1].strip()
    ids = []
    for part in re.split(r'\s+OR\s+', w, flags=re.I):
        part = part.strip()
        while part.startswith('(') and part.endswith(')') and _balanced(part[1:-1]):
            part = part[1:-1].strip()
        m = re.fullmatch(r'ID\s*=\s*(\S+)', part, re.I)
        if m:
            v = _num(m.group(1), env)
            if v == UNKNOWN:
                return None
            ids.append(v); continue
        m = re.fullmatch(r'ID\s+IN\s*\((.*)\)', part, re.I | re.S)
        if m:
            vs = [_num(x, env) for x in _values(m.group(1))]
            if UNKNOWN in vs:
                return None
            ids += vs; continue
        m = re.fullmatch(r'ID\s+BETWEEN\s+(\S+)\s+AND\s+(\S+)', part, re.I)
        if m:
            a, b = _num(m.group(1), env), _num(m.group(2), env)
            if UNKNOWN in (a, b):
                return None
            ids += range(a, b + 1); continue
        return None
    return ids


def _create_columns(base_dir: Path):
    cols = {}
    for t in (QT, QA):
        txt = (base_dir / f'{t}.sql').read_text(errors='replace')
        m = re.search(r'CREATE TABLE `%s` \((.*?)\n\)' % t, txt, re.S)
        cols[t] = re.findall(r'^\s*`(\w+)`', m.group(1), re.M)
    return cols


# --------------------------------------------------------------------------- replay
class Replay:
    def __init__(self, columns, resolve=None):
        self.columns = columns
        self.resolve = resolve                 # callable(sql) -> [int]: live answer to an `ID IN (SELECT ...)`
        self.state = {QT: {}, QA: {}}          # table -> id -> {field: value}
        self.writer = {QT: {}, QA: {}}         # table -> id -> {field: (file, value)}
        self.history = defaultdict(list)       # (table, id, field) -> [(file, value)]
        self.skipped = []                      # (file, statement head) not understood

    def _set(self, table, qid, field, value, src):
        if field not in GATES[table]:
            return
        self.state[table].setdefault(qid, {})[field] = value
        self.writer[table].setdefault(qid, {})[field] = (src, value)
        self.history[(table, qid, field)].append((src, value))

    def _row(self, table, qid, row: dict, src):
        if table == QA:
            # a new addon row resets every gate to its default first
            for f in GATES[QA]:
                if f not in row:
                    self._set(table, qid, f, 0, src)
        for f, v in row.items():
            self._set(table, qid, f, v, src)

    def run_file(self, path: Path, src: str):
        text = path.read_text(errors='replace')
        if 'quest_template' not in text.lower():
            return
        env = {}
        for st in _statements(text):
            head = st[:30].upper()
            m = re.match(r'SET\s+(@\w+)\s*:?=\s*(.+)$', st, re.I | re.S)
            if m:
                v = _num(m.group(2), env)
                if v != UNKNOWN:
                    env[m.group(1).lower()] = v
                continue
            if 'QUEST_TEMPLATE' not in st[:200].upper():
                continue
            try:
                self._statement(st, env, src)
            except Exception as e:  # noqa: BLE001 - keep replaying, report it
                self.skipped.append((src, f'{type(e).__name__}: {st[:120]}'))

    def _subquery_ids(self, where):
        m = re.fullmatch(r'\s*`?ID`?\s+IN\s*\(\s*(SELECT\s.*)\)\s*', where, re.I | re.S)
        if not m or not self.resolve:
            return None
        try:
            return self.resolve(m.group(1))
        except Exception:  # noqa: BLE001
            return None

    def _statement(self, st, env, src):
        m = re.match(r'(INSERT(?:\s+IGNORE)?|REPLACE)\s+INTO\s+(\S+?)\s*(\(([^)]*)\))?\s*VALUES\s*(.*)$', st, re.I | re.S)
        if m:
            table = _table(m.group(2))
            if not table:
                return
            cols = [_col(c) for c in m.group(4).split(',')] if m.group(4) else self.columns[table]
            if 'ID' not in cols:
                self.skipped.append((src, st[:120])); return
            ignore = 'IGNORE' in m.group(1).upper()
            for tup in _tuples(m.group(5)):
                row = {c: _num(v, env) for c, v in zip(cols, tup)}
                qid = row.pop('ID')
                if qid == UNKNOWN:
                    self.skipped.append((src, st[:120])); continue
                if ignore and qid in self.state[table]:
                    continue
                self._row(table, qid, {k: v for k, v in row.items() if k in GATES[table]}, src)
            return
        m = re.match(r'(INSERT(?:\s+IGNORE)?|REPLACE)\s+INTO\s+(\S+)\s+SET\s+(.*)$', st, re.I | re.S)
        if m:
            table = _table(m.group(2))
            if not table:
                return
            row = {}
            for a in _values(m.group(3)):
                k, _, v = a.partition('=')
                row[_col(k)] = _num(v, env)
            qid = row.pop('ID', UNKNOWN)
            if qid == UNKNOWN:
                self.skipped.append((src, st[:120])); return
            self._row(table, qid, {k: v for k, v in row.items() if k in GATES[table]}, src)
            return
        m = re.match(r'UPDATE\s+(\S+)(?:\s+(?:AS\s+)?\w+)?\s+SET\s+(.*?)\s+WHERE\s+(.*)$', st, re.I | re.S)
        if m:
            table = _table(m.group(1))
            if not table:
                return
            assigns = {}
            for a in _values(m.group(2)):
                k, _, v = a.partition('=')
                f = _col(k.split('.')[-1])
                # case-insensitive field match (PrevQuestId vs PrevQuestID)
                f = next((g for g in GATES[table] if g.lower() == f.lower()), f)
                if f in GATES[table]:
                    n = _num(v, env)
                    assigns[f] = n if n != UNKNOWN else _pyexpr(v, GATES[table] + ['ID'], env)
            if not assigns:
                return
            if None in assigns.values():
                self.skipped.append((src, st[:160])); return
            ids = _where_ids(m.group(3), env)
            if ids is None:
                ids = self._subquery_ids(m.group(3))
            if ids is not None:
                rows = [(q, self.state[table].get(q)) for q in ids]
            else:
                cond = _pyexpr(m.group(3), GATES[table] + ['ID'], env)
                if cond is None:
                    self.skipped.append((src, st[:160])); return
                rows = []
                for q, r in self.state[table].items():
                    rr = {f: r.get(f, 0) for f in GATES[table]} | {'ID': q}
                    if eval(cond, {}, {'r': rr}):
                        rows.append((q, r))
            for qid, r in rows:
                rr = {f: (r or {}).get(f, 0) for f in GATES[table]} | {'ID': qid}
                new = {f: (eval(v, {}, {'r': rr}) if isinstance(v, str) else v) for f, v in assigns.items()}
                for f, v in new.items():
                    self._set(table, qid, f, v, src)
            return
        m = re.match(r'DELETE\s+FROM\s+(\S+)\s+WHERE\s+(.*)$', st, re.I | re.S)
        if m:
            table = _table(m.group(1))
            if not table:
                return
            ids = _where_ids(m.group(2), env)
            if ids is None:
                return  # bulk deletes are followed by re-inserts in practice; not a gate change
            for qid in ids:
                self.state[table].pop(qid, None)
                self.writer[table].pop(qid, None)
            return


def _src_label(path: Path, zpak: str) -> str:
    p = str(path.resolve())
    for root in (str((CRAFT.parent / 'Zeppelin-Core').resolve()) + '/', str(CRAFT.resolve()) + '/'):
        if p.startswith(root):
            return p[len(root):]
    return p


def _source_group(src: str) -> str:
    if src.startswith('modules/'):
        return src.split('/')[1]
    if src.startswith('zpaks/'):
        return 'zpak ' + src.split('/')[1]
    if src.startswith('data/sql/'):
        return 'azerothcore'
    return src


def audit(echo=print):
    """Replay all world SQL; return (stock, final_replay, live, titles, skipped)."""
    import sys
    sys.path.insert(0, str(CRAFT / 'cli'))
    from commands.sql import collect_all_sql_files
    from lib.quest_render import _dicts, AC_SQL

    files = [(f, z, s) for f, z, s, d in collect_all_sql_files(CRAFT) if d == 'world']
    from lib.quest_render import _q
    rp = Replay(_create_columns(AC_SQL / 'base' / 'db_world'),
                resolve=lambda sql: [int(r[0]) for r in _q(sql)])
    stock = None
    for f, z, s in files:
        is_stock = z == 'core-azerothcore' and s in ('base', 'updates')
        if stock is None and not is_stock:
            stock = {t: {q: dict(v) for q, v in rows.items()} for t, rows in rp.state.items()}
        rp.run_file(f, _src_label(f, z))
    if stock is None:
        stock = rp.state
    echo(f'replayed {len(files)} world SQL files; {len(rp.skipped)} quest statements not understood')

    live = {}
    for t in (QT, QA):
        cols = ', '.join(['ID'] + GATES[t])
        live[t] = {int(r['ID']): {k: int(v) for k, v in r.items() if k != 'ID'}
                   for r in _dicts(f'SELECT {cols} FROM {t}')}
    titles = {int(r['ID']): r['LogTitle'] for r in _dicts('SELECT ID, LogTitle FROM quest_template')}
    return stock, rp, live, titles


def changes(stock, rp, live, titles):
    """Rows: one per (quest, field) whose live value differs from stock, stock quests only."""
    rows = []
    stock_ids = set(stock[QT])
    for t in (QT, QA):
        for qid in sorted(set(live[t]) & stock_ids):
            for f in GATES[t]:
                sv = stock[t].get(qid, {}).get(f, 0)
                lv = live[t][qid].get(f, 0)
                if sv == lv:
                    continue
                hist = rp.history.get((t, qid, f), [])
                src = next((s for s, v in reversed(hist) if v == lv), None)
                rows.append({'id': qid, 'title': titles.get(qid, ''), 'table': t, 'field': f,
                             'stock': sv, 'live': lv,
                             'source': src or 'unexplained',
                             'group': _source_group(src) if src else 'unexplained'})
    return rows


def overrides(stock, rp, live, titles):
    """Gates a module or zpak changed that a later file put back to stock (live == stock)."""
    out = []
    stock_ids = set(stock[QT])
    for (t, qid, f), hist in rp.history.items():
        if qid not in stock_ids or qid not in live[t]:
            continue
        sv = stock[t].get(qid, {}).get(f, 0)
        if live[t][qid].get(f, 0) != sv:
            continue
        later = [(s, v) for s, v in hist if not s.startswith('data/sql/')]
        changed = [(s, v) for s, v in later if v != sv]
        if changed and later[-1][1] == sv:
            out.append({'id': qid, 'title': titles.get(qid, ''), 'field': f, 'stock': sv,
                        'changed_by': changed[-1][0], 'changed_to': changed[-1][1],
                        'restored_by': later[-1][0]})
    return sorted(out, key=lambda r: r['id'])


def chain_depth(qid: int, prev: dict, limit=40) -> int:
    d, seen = 0, set()
    while qid and qid not in seen and d < limit:
        seen.add(qid)
        p = abs(prev.get(qid, 0))
        if not p:
            break
        d, qid = d + 1, p
    return d
