"""Zone audio audit: what music/intro/ambience the 3.3.5a client resolves per area and
per placed WMO group, decoded from the SERVED MPQs (ACI-567).

Client rules (wowdecomp WorldClient/AreaList.cpp, SoundInterface2ZoneSounds.cpp):
  * Outdoors: area value if non-zero, else its PARENT's (one level only). A WMO the
    player stands in overrides with its group row value, else its root row (group -1),
    when that is non-zero.
  * Indoors (group flag 0x2000): ONLY the WMO group row, else the root row. No AreaTable
    fallback, so a WMO with no WMOAreaTable rows is silent inside.
  * SetZoneMusicID with an id that has no ZoneMusic row = silence.
  * SoundEntries file = base_dir + '\\' + file, opened verbatim: a `.wav` name whose
    asset only ships as `.ogg` plays nothing (no extension fallback in 3.3.5a).
  * Zone music is intermittent by design: ZoneMusic silence_min/max (Cata zones
    180-300 s) between tracks; intros replay only after ZoneIntroMusicTable minutes.

Archives are read in client load order (stock base/locale/patch MPQs of a slot
install, then served PATCH-*.MPQ alphabetically); the last archive holding a path wins.
"""
import collections
import glob
import hashlib
import os
import re
import struct
import subprocess

MPQCLI = '/workspace/project/Zeppelin-Tools/mpqcli/mpqcli'
STOCK_DATA = '/home/claude-user/wowtest/Data'
SERVED = '/workspace/project/nginx/wow/MPQ'
WHITEMANE_DBC = '/workspace/project/Zeppelin-Tools/whitemane-15595/extracted/DBFilesClient/'
CACHE = '/workspace/project/Zeppelin-Tools/zone-audio-cache'

_LOCALE = ['locale-enUS', 'speech-enUS', 'expansion-locale-enUS', 'expansion-speech-enUS',
           'lichking-locale-enUS', 'lichking-speech-enUS', 'base-enUS', 'backup-enUS']


def norm(p):
    return p.replace('/', '\\').upper()


class ClientFS:
    """Path -> winning archive over the client's MPQ chain; cached single-file extraction."""

    def __init__(self, stock=STOCK_DATA, served=SERVED, cache=CACHE):
        order = [(stock + '/' + n + '.MPQ') for n in ('common', 'common-2', 'expansion', 'lichking')]
        order += [stock + '/enUS/' + n + '.MPQ' for n in _LOCALE]
        for n in ('patch', 'enUS/patch-enUS', 'patch-2', 'enUS/patch-enUS-2', 'patch-3', 'enUS/patch-enUS-3'):
            order.append(stock + '/' + n + '.MPQ')
        order += sorted(glob.glob(served + '/PATCH-*.MPQ'))
        self.order = [p for p in order if os.path.exists(p)]
        self.cache = cache
        self.index = {}
        self.orig = {}
        for mpq in self.order:
            for line in self._listing(mpq):
                k = norm(line)
                self.index[k] = mpq
                self.orig[(mpq, k)] = line

    def _listing(self, mpq):
        st = os.stat(mpq)
        key = hashlib.md5(('%s|%d|%d' % (mpq, st.st_size, int(st.st_mtime))).encode()).hexdigest()
        lf = os.path.join(self.cache, 'lists', key + '.txt')
        if not os.path.exists(lf):
            os.makedirs(os.path.dirname(lf), exist_ok=True)
            r = subprocess.run([MPQCLI, 'list', mpq], capture_output=True, text=True, errors='replace')
            with open(lf + '.%d.tmp' % os.getpid(), 'w', encoding='latin1', errors='replace') as f:
                f.write(r.stdout)
            os.replace(lf + '.%d.tmp' % os.getpid(), lf)
        return [l.rstrip('\r\n') for l in open(lf, encoding='latin1') if l.strip()]

    def where(self, p):
        return self.index.get(norm(p))

    def exists(self, p):
        return norm(p) in self.index

    def resolve(self, p):
        """Archive path for a SoundEntries-style name: repeated/leading backslashes
        collapsed (stock rows carry doubled separators and play), else None."""
        k = re.sub(r'\\+', lambda _m: '\\', norm(p)).lstrip('\\')
        return k if k in self.index else None

    def read(self, p):
        mpq = self.where(p)
        if not mpq:
            return None
        st = os.stat(mpq)
        key = hashlib.md5(('%s|%d|%d|%s' % (mpq, st.st_size, int(st.st_mtime), norm(p))).encode()).hexdigest()
        d = os.path.join(self.cache, 'files', key)
        if not os.path.isdir(d) or not os.listdir(d):
            os.makedirs(d, exist_ok=True)
            subprocess.run([MPQCLI, 'extract', mpq, '-o', d, '-f', self.orig[(mpq, norm(p))]],
                           capture_output=True)
        for dp, _dn, fns in os.walk(d):
            for fn in fns:
                return open(os.path.join(dp, fn), 'rb').read()
        return None


def parse_wdbc(data):
    """WDBC bytes -> ({id: tuple[int32]}, get_string(offset))."""
    _m, rc, fc, rs, _ss = struct.unpack_from('<4sIIII', data, 0)
    sb = 20 + rc * rs
    recs = {}
    for i in range(rc):
        r = struct.unpack_from('<%di' % fc, data, 20 + i * rs)
        recs[r[0]] = r

    def s(off):
        e = data.index(b'\0', sb + off)
        return data[sb + off:e].decode('latin1')
    return recs, s


def chunks(d):
    i = 0
    while i + 8 <= len(d):
        yield d[i:i + 4][::-1].decode('latin1'), i + 8, struct.unpack_from('<I', d, i + 4)[0]
        i += 8 + struct.unpack_from('<I', d, i + 4)[0]


class Audit:
    def __init__(self, fs=None):
        self.fs = fs or ClientFS()
        g = lambda n: parse_wdbc(self.fs.read('DBFilesClient\\' + n))
        self.AT, self.ats = g('AreaTable.dbc')
        self.ZM, self.zms = g('ZoneMusic.dbc')
        self.SE, self.ses = g('SoundEntries.dbc')
        self.ZI, self.zis = g('ZoneIntroMusicTable.dbc')
        self.SA, _ = g('SoundAmbience.dbc')
        self.WA, self.was = g('WMOAreaTable.dbc')
        self.WI = {(r[1], r[2], r[3]): r for r in self.WA.values()}
        self.cata = None
        if os.path.isdir(WHITEMANE_DBC):
            c = lambda n: parse_wdbc(open(WHITEMANE_DBC + n, 'rb').read())
            self.cata = dict(AT=c('AreaTable.dbc')[0], WA=c('WMOAreaTable.dbc')[0])
            self.cata['WI'] = {(r[1], r[2], r[3]): r for r in self.cata['WA'].values()}

    # -- sound chain ---------------------------------------------------------
    def se(self, sid):
        """'ok' | problem string for one SoundEntries id."""
        if sid <= 0:
            return 'ok'
        r = self.SE.get(sid)
        if not r:
            return 'SoundEntries %d missing' % sid
        base = self.ses(r[23])
        bad = []
        for i in range(3, 13):
            f = self.ses(r[i])
            if f:
                p = (base + '\\' + f) if base else f
                if not self.fs.resolve(p):
                    alt = self.alt_ext(p)
                    bad.append(p + ((' (%s ships)' % alt[-4:]) if alt else ''))
        return ('%s: missing %s' % (self.ses(r[2]), ', '.join(bad))) if bad else 'ok'

    def alt_ext(self, p):
        """Same name with another audio extension that DOES ship, else None."""
        for e in ('.ogg', '.wav', '.mp3'):
            if not p.lower().endswith(e) and self.fs.resolve(p[:-4] + e):
                return p[:-4] + e
        return None

    def all_sounds(self, zpaks_dir=None):
        """Every SoundEntries row in the served DBC with a file that resolves in no archive.
        Rows unchanged from stock 3.3.5a are Blizzard's own gaps (stock=True); the rest are
        ours, with the zpak SQL file that last defines the row (owner)."""
        stock_mpq = [m for m in self.fs.order if not os.path.basename(m).startswith('PATCH-')]
        k = norm('DBFilesClient\\SoundEntries.dbc')
        src = [m for m in stock_mpq if (m, k) in self.fs.orig][-1]
        saved = self.fs.index[k]
        self.fs.index[k] = src
        try:
            SS, ss = parse_wdbc(self.fs.read('DBFilesClient\\SoundEntries.dbc'))
        finally:
            self.fs.index[k] = saved
        owners = {}
        zpaks_dir = zpaks_dir or os.path.join(os.path.dirname(__file__), '..', '..', 'zpaks')
        for f in sorted(glob.glob(os.path.join(zpaks_dir, '*', 'dbc', '*soundentries.sql'))):
            txt = open(f, encoding='utf-8', errors='replace').read()
            rel = os.path.relpath(f, zpaks_dir)
            for m in re.finditer(r"(?:VALUES \((\d+),|WHERE `?id`? *(?:= *|IN *\()([\d, ]+))", txt):
                for i in re.findall(r'\d+', m.group(1) or m.group(2)):
                    owners.setdefault(int(i), []).append(rel)
        rowtxt = lambda r, st: [st(r[23])] + [st(r[i]) for i in range(2, 13)]
        out = []
        for sid, r in sorted(self.SE.items()):
            base = self.ses(r[23])
            miss = []
            for i in range(3, 13):
                f = self.ses(r[i])
                if f:
                    p = (base + '\\' + f) if base else f
                    if not self.fs.resolve(p):
                        miss.append((i - 2, p, self.alt_ext(p)))
            if miss:
                stock = sid in SS and rowtxt(SS[sid], ss) == rowtxt(r, self.ses)
                out.append(dict(id=sid, name=self.ses(r[2]), stock=stock, missing=miss,
                                owner=sorted(set(owners.get(sid, [])))))
        return out

    def music(self, zm):
        if not zm:
            return 'SILENT (no ZoneMusic)', []
        r = self.ZM.get(zm)
        if not r:
            return 'SILENT (ZoneMusic %d has no row)' % zm, []
        probs = [p for p in (self.se(r[6]), self.se(r[7])) if p != 'ok']
        return '%d %s [%d-%ds]' % (zm, self.zms(r[1]), r[2] // 1000, r[4] // 1000), probs

    def ambience(self, a):
        if not a:
            return 'none', []
        r = self.SA.get(a)
        if not r:
            return 'SoundAmbience %d has no row' % a, []
        return str(a), [p for p in (self.se(r[1]), self.se(r[2])) if p != 'ok']

    def intro(self, z):
        if not z:
            return 'none', []
        r = self.ZI.get(z)
        if not r:
            return 'ZoneIntroMusic %d has no row' % z, []
        p = self.se(r[2])
        return '%d %s' % (z, self.zis(r[1])), ([] if p == 'ok' else [p])

    def family(self, zone):
        out = [zone]
        for _ in range(3):
            out += [i for i, r in self.AT.items() if r[2] in out and i not in out]
        return sorted(set(out), key=lambda a: (a != zone, a))

    def area_rows(self, zone):
        rows = []
        for a in self.family(zone):
            r = self.AT[a]
            par = self.AT.get(r[2])
            zm = r[8] or (par[8] if par else 0)
            m, mp = self.music(zm)
            i, ip = self.intro(r[9] or (par[9] if par else 0))
            amb, ap = self.ambience(r[7] or (par[7] if par else 0))
            cata = ''
            if self.cata:
                c = self.cata['AT'].get(a)
                if c is None:
                    cata = 'no Cata row'
                elif (c[7], c[8], c[9]) != (r[7], r[8], r[9]):
                    cata = 'Cata amb/music/intro %d/%d/%d' % (c[7], c[8], c[9])
            rows.append(dict(id=a, name=self.ats(r[11]), parent=r[2], music=m,
                             src='own' if r[8] else 'parent', intro=i, amb=amb,
                             problems=mp + ip + ap, cata=cata))
        return rows

    # -- WMOs ------------------------------------------------------------------
    def _server_tiles(self, map_dir, fam, maps_dir='/workspace/project/data/maps'):
        """ADT (x, y) tiles whose server .map AREA grid holds an area of `fam`, or None when
        the map has no server grids (swap maps: few tiles, read them all). Saves extracting
        every continent ADT from the served MPQs."""
        recs, s = parse_wdbc(self.fs.read('DBFilesClient\\Map.dbc'))
        mid = next((i for i, r in recs.items() if s(r[1]).upper() == map_dir.upper()), None)
        if mid is None or not glob.glob('%s/%03d*.map' % (maps_dir, mid)):
            return None
        from pathlib import Path
        from lib.terrain_reader import MapHeightReader
        rd = MapHeightReader(Path(maps_dir))
        keep = set()
        for f in glob.glob('%s/%03d*.map' % (maps_dir, mid)):
            b = os.path.basename(f)
            gx, gy = int(b[3:5]), int(b[5:7])
            g = rd._load_grid(mid, gx, gy)
            if not g or not g.valid:
                continue
            ids = set(g.area_map) if g.area_map is not None else {g.grid_area}
            if ids & fam:
                keep.add((gy, gx))      # server file = map, ADT y, ADT x
        return keep

    def wmo_rows(self, map_dir, zone):
        """Every WMO group placed on tiles of `map_dir` that hold `zone` (or its subareas)."""
        fam = set(self.family(zone))
        pre = 'WORLD\\MAPS\\%s\\%s_' % (map_dir.upper(), map_dir.upper())
        tiles = sorted({k for k in self.fs.index if k.startswith(pre) and k.endswith('.ADT')
                        and '_OBJ' not in k and '_TEX' not in k and '_LOD' not in k})
        keep = self._server_tiles(map_dir, fam)
        if keep is not None:
            tiles = [t for t in tiles if tuple(int(x) for x in t[len(pre):-4].split('_')[:2]) in keep]
        placed = {}
        for t in tiles:
            d = self.fs.read(t)
            if not d or not any(m == 'MCNK' and sz >= 0x38 and struct.unpack_from('<I', d, o + 0x34)[0] in fam
                                for m, o, sz in chunks(d)):
                continue
            od = self.fs.read(t[:-4] + '_OBJ0.ADT') if self.fs.exists(t[:-4] + '_OBJ0.ADT') else d
            mwmo, offs = b'', ()
            for m, o, sz in chunks(od):
                if m == 'MWMO':
                    mwmo = od[o:o + sz]
                elif m == 'MWID':
                    offs = struct.unpack_from('<%dI' % (sz // 4), od, o)
                elif m == 'MODF':
                    for k in range(sz // 64):
                        e = struct.unpack_from('<II3f3f6fHHHH', od, o + k * 64)
                        off = offs[e[0]]
                        name = mwmo[off:mwmo.index(b'\0', off)].decode('latin1').upper()
                        placed.setdefault((name, e[16]), []).append(os.path.basename(t))
        out = []
        for (name, ns), where in sorted(placed.items()):
            root = self.fs.read(name)
            if root is None:
                out.append(dict(wmo=name, ns=ns, error='root not shipped'))
                continue
            ngroups = wid = 0
            for m, o, sz in chunks(root):
                if m == 'MOHD':
                    ngroups, wid = struct.unpack_from('<I', root, o + 4)[0], struct.unpack_from('<I', root, o + 32)[0]
            rrec = self.WI.get((wid, ns, -1))
            crrec = self.cata['WI'].get((wid, ns, -1)) if self.cata else None
            for g in range(ngroups):
                gd = self.fs.read('%s_%03d.WMO' % (name[:-4], g))
                if gd is None:
                    continue
                flags = gid = 0
                for m, o, sz in chunks(gd):
                    if m == 'MOGP':
                        flags, gid = struct.unpack_from('<I', gd, o + 8)[0], struct.unpack_from('<I', gd, o + 56)[0]
                        break
                grec = self.WI.get((wid, ns, gid))
                zm = (grec[7] if grec and grec[7] else (rrec[7] if rrec else 0))
                czm = None
                if self.cata:
                    cg = self.cata['WI'].get((wid, ns, gid))
                    czm = (cg[7] if cg and cg[7] else (crrec[7] if crrec else 0))
                out.append(dict(wmo=name, ns=ns, wid=wid, group=g, gid=gid, inside=bool(flags & 0x2000),
                                rows=bool(rrec or grec), zm=zm, cata_zm=czm, tiles=where,
                                archive=os.path.basename(self.fs.where(name))))
        return out


# -- served WMOs that replace a stock WMO under a different wmoID ----------------
# WMOAreaTable is keyed on (MOHD wmoID, name set, MOGP groupID). An HD pack that
# re-exports a stock building at the stock path usually carries the retail ids, so the
# stock rows (music, ambience, subzone names like "Splintertree Post") stop matching:
# no rows = silent inside, or a COLLIDING id = some other building's rows.
def _mohd(d):
    out = dict(ng=0, wid=0, names={}, mogi=[])
    mogn = b''
    for m, o, sz in chunks(d):
        if m == 'MOHD':
            out['ng'], out['wid'], out['mohd'] = (struct.unpack_from('<I', d, o + 4)[0],
                                                  struct.unpack_from('<I', d, o + 32)[0], o)
        elif m == 'MOGN':
            mogn = d[o:o + sz]
        elif m == 'MOGI':
            out['mogi'] = [struct.unpack_from('<I6fi', d, o + i * 32) for i in range(sz // 32)]
    for i, g in enumerate(out['mogi']):
        off = g[7]
        if 0 <= off < len(mogn) and b'\0' in mogn[off:]:
            out['names'][i] = mogn[off:mogn.index(b'\0', off)].decode('latin1').lower()
    return out


def _mogp(d):
    for m, o, sz in chunks(d):
        if m == 'MOGP':
            return dict(gid=struct.unpack_from('<I', d, o + 56)[0],
                        flags=struct.unpack_from('<I', d, o + 8)[0], off=o)
    return None


class ReplacedWmos:
    """Served root WMOs at a stock path whose wmoID / groupIDs differ from stock while
    stock WMOAreaTable rows exist for the stock id. plan() maps every served group to the
    stock group it plays the role of (same group name, else same indoor bit, in order)."""

    def __init__(self, audit):
        self.a = audit
        self.fs = audit.fs
        self.stock_mpq = [m for m in self.fs.order if not os.path.basename(m).startswith('PATCH-')]
        self.stock_key = {}
        for (mpq, k) in self.fs.orig:
            if mpq in self.stock_mpq and k.endswith('.WMO'):
                self.stock_key[k] = mpq
        self.rows = collections.defaultdict(list)
        for r in self.a.WA.values():
            self.rows[r[1]].append(r)

    def _read(self, k, mpq):
        saved = self.fs.index.get(k)
        self.fs.index[k] = mpq
        try:
            return self.fs.read(k)
        finally:
            self.fs.index[k] = saved

    def find(self):
        out = []
        for k, mpq in sorted(self.fs.index.items()):
            if (not os.path.basename(mpq).startswith('PATCH-') or not k.endswith('.WMO')
                    or re.search(r'_\d{3}\.WMO$', k) or k not in self.stock_key):
                continue
            p = self.plan(k)
            if p and p['changes']:
                out.append(p)
        return out

    def plan(self, k):
        sd, hd = self._read(k, self.stock_key[k]), self.fs.read(k)
        if not sd or not hd:
            return None
        si, hi = _mohd(sd), _mohd(hd)
        # Same wmoID = the stock building's own lineage (OA/Cata edits keep it); only a
        # re-export under another id (HD packs) loses the rows wholesale.
        if not self.rows.get(si['wid']) or hi['wid'] == si['wid']:
            return None
        # Rows with no ambience/music/intro/area/name do nothing audible or visible.
        if not any(r[6] or r[7] or r[8] or r[10] or self.a.was(r[11]) for r in self.rows[si['wid']]):
            return None
        sg = []
        for i in range(si['ng']):
            gk = '%s_%03d.WMO' % (k[:-4], i)
            g = _mogp(self._read(gk, self.stock_key[gk]) or b'') if gk in self.stock_key else None
            if g:
                sg.append(dict(i=i, name=si['names'].get(i, ''), **g))
        hg = []
        for i in range(hi['ng']):
            d = self.fs.read('%s_%03d.WMO' % (k[:-4], i))
            g = _mogp(d or b'')
            if g:
                hg.append(dict(i=i, name=hi['names'].get(i, ''), path='%s_%03d.WMO' % (k[:-4], i),
                               archive=os.path.basename(self.fs.where('%s_%03d.WMO' % (k[:-4], i))), **g))
        used, mapping = set(), {}
        ind = lambda g: g['flags'] & 0x2000
        for g in hg:                                   # 0. already a stock id, same indoor bit
            m = next((s for s in sg if s['gid'] == g['gid'] and ind(s) == ind(g)), None)
            if m:
                mapping[g['i']] = m['gid']
                used.add(m['gid'])
        for g in hg:                                   # 1. same group name and indoor bit
            if g['i'] in mapping:
                continue
            m = next((s for s in sg if s['name'] and s['name'] == g['name'] and ind(s) == ind(g)
                      and s['gid'] not in used), None)
            if m:
                mapping[g['i']] = m['gid']
                used.add(m['gid'])
        for g in hg:                                   # 2. same indoor bit, stock order
            if g['i'] in mapping:
                continue
            m = (next((s for s in sg if ind(s) == ind(g) and s['gid'] not in used), None)
                 or next((s for s in sg if ind(s) == ind(g)), None))
            if m:
                mapping[g['i']] = m['gid']
                used.add(m['gid'])
        changes = []
        if hi['wid'] != si['wid']:
            changes.append(('root', k, 'wmoID %d -> %d' % (hi['wid'], si['wid'])))
        for g in hg:
            want = mapping.get(g['i'], g['gid'])
            if want != g['gid']:
                changes.append(('group', g['path'], 'grp %d %s groupID %d -> %d' % (
                    g['i'], g['name'] or '-', g['gid'], want)))
        collide = hi['wid'] != si['wid'] and bool(self.rows.get(hi['wid']))
        return dict(key=k, archive=os.path.basename(self.fs.where(k)), stock_wid=si['wid'],
                    served_wid=hi['wid'], stock_groups=sg, groups=hg, mapping=mapping,
                    changes=changes, collide=collide, stock_rows=len(self.rows[si['wid']]))


HD_ROW_BLOCK = (92500, 92699)        # WMOAreaTable ids for rows keyed on HD wmoIDs (ACI-567)


def hd_id_rows(rw, plans):
    """WMOAreaTable rows keyed on the SERVED (HD) wmoID/groupIDs that mirror the stock
    rows of the building it replaces. Only for an HD id no other WMO's rows use and no
    second replaced building shares (a DBC row can't tell those apart). Root rows drop
    the minimap bits 0x1/0x18: the HD groups are ordered differently from the stock
    groups the stock minimap tiles are named after (MinimapFrame.cpp). Returns
    (rows, skipped) with rows as dicts in id order."""
    shared = collections.Counter(p['served_wid'] for p in plans)
    rows, skipped, nid = [], [], HD_ROW_BLOCK[0]
    for p in plans:
        name = p['key'].split('\\')[-1]
        if p['collide'] or shared[p['served_wid']] > 1 or not p['served_wid']:
            skipped.append('%s (HD id %d %s)' % (name, p['served_wid'],
                           'collides with another WMO' if p['collide'] else 'shared/unset'))
            continue
        for r in sorted(rw.rows[p['stock_wid']], key=lambda r: (r[2], r[3] if r[3] < 0x80000000 else -1)):
            sgid = r[3] - 0x100000000 if r[3] >= 0x80000000 else r[3]
            if sgid == -1:
                targets = [-1]
            else:
                targets = [g['gid'] for g in p['groups'] if p['mapping'].get(g['i']) == sgid]
            for gid in targets:
                if nid > HD_ROW_BLOCK[1]:
                    raise RuntimeError('HD_ROW_BLOCK exhausted')
                u = lambda v: v & 0xFFFFFFFF        # parse_wdbc reads int32; DB columns are unsigned
                flags = u(r[9]) & ~0x19 if gid == -1 else u(r[9])
                rows.append(dict(id=nid, wmo_id=p['served_wid'], name_set_id=u(r[2]), wmo_group_id=gid,
                                 sound_provider_pref=u(r[4]), sound_provider_pref_underwater=u(r[5]),
                                 ambience_id=u(r[6]), zone_music=u(r[7]), intro_sound=u(r[8]), flags=flags,
                                 area_table_id=u(r[10]), name_enus=rw.a.was(r[11]),
                                 src='%s stock row %d (wmo %d grp %d)' % (name, r[0], p['stock_wid'], sgid)))
                nid += 1
    return rows, skipped


def stamp_curated_wmos(parsed_root, log=print, dry=False):
    """Stamp the stock WMOAreaTable ids into the HD copies of stock buildings (ACI-567).

    parsed_root is zep-hd-curated/mpq/parsed-assets (what PATCH-Q packs). For every root WMO
    there at a stock path whose MOHD wmoID differs from stock, write the stock wmoID into the
    root and the mapped stock groupID into each group file's MOGP (ReplacedWmos.plan: same
    group name, else same indoor bit, in stock order). The HD art is untouched (two uint32s per
    file), so the stock rows give music, ambience and subzone names back; colliding or shared
    HD ids (OrcInn 461, Duskwood_Barn 55, the farms' 13915) are fixed too, which no DBC row can.
    The stamped file gets a new mtime (the PATCH-Q split hash cache keys on size + mtime), so the
    next sync_parsed recopies the source and stamps it again. Idempotent: an already stamped root plans no change. Returns the stamped archive paths."""
    from pathlib import Path
    pa = Path(parsed_root)
    rw = ReplacedWmos(Audit())
    fs = rw.fs
    orig_read = fs.read

    def hd_read(p):
        f = pa / norm(p).replace('\\', '/')
        return f.read_bytes() if f.is_file() else orig_read(p)

    def stock_read(k, mpq):
        saved = fs.index.get(k)
        fs.index[k] = mpq
        try:
            return orig_read(k)
        finally:
            fs.index[k] = saved

    fs.read = hd_read
    rw._read = stock_read
    stamped = []

    def write(f, d):
        f.write_bytes(bytes(d))        # new mtime: patch_split caches content hashes by (size, mtime)
        stamped.append(str(f.relative_to(pa)))

    roots = [f for f in pa.rglob('*') if f.is_file() and f.name.upper().endswith('.WMO')
             and not re.search(r'_\d{3}\.WMO$', f.name.upper())]
    for f in sorted(roots):
        k = norm(str(f.relative_to(pa)))
        if k not in rw.stock_key:
            continue
        p = rw.plan(k)
        if not p or not p['changes']:
            continue
        log('  %s: wmoID %d -> %d, %d group(s)' % (k, p['served_wid'], p['stock_wid'],
                                                   sum(1 for c in p['changes'] if c[0] == 'group')))
        if dry:
            continue
        d = bytearray(f.read_bytes())
        mh = _mohd(d)
        if mh['wid'] != p['served_wid']:
            log('    skipped: root wmoID %d is not the planned %d' % (mh['wid'], p['served_wid']))
            continue
        struct.pack_into('<I', d, mh['mohd'] + 32, p['stock_wid'])
        write(f, d)
        for g in p['groups']:
            want = p['mapping'].get(g['i'], g['gid'])
            if want == g['gid']:
                continue
            gf = pa / norm(g['path']).replace('\\', '/')
            gd = bytearray(gf.read_bytes())
            mg = _mogp(gd)
            if not mg or mg['gid'] != g['gid']:
                log('    skipped group %s: groupID is not the planned %d' % (g['path'], g['gid']))
                continue
            struct.pack_into('<I', gd, mg['off'] + 56, want)
            write(gf, gd)
    return stamped
