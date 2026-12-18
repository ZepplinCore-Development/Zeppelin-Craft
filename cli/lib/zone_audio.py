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
            with open(lf + '.tmp', 'w', encoding='latin1', errors='replace') as f:
                f.write(r.stdout)
            os.replace(lf + '.tmp', lf)
        return [l.rstrip('\r\n') for l in open(lf, encoding='latin1') if l.strip()]

    def where(self, p):
        return self.index.get(norm(p))

    def exists(self, p):
        return norm(p) in self.index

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
                if not self.fs.exists(p):
                    hint = ' (.ogg ships)' if p.lower().endswith('.wav') and self.fs.exists(p[:-4] + '.ogg') else ''
                    bad.append(p + hint)
        return ('%s: missing %s' % (self.ses(r[2]), ', '.join(bad))) if bad else 'ok'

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
