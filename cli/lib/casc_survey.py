"""ACF-210: which files of a WoW client build are readable, and which are sealed (encrypted).

Reads any product on Blizzard's patch server (default the Warcraft Forever beta) with the tables
of lib.casc_store. The encoding table names, per encoded file, the layout it was packed with
(ESpec); an encrypted block there carries its key name (`e:{KEY,iv,z}`). So the state of every
file in the build is known without downloading any of them:

  open    no encrypted block                 keyed   encrypted, every key is public (TACTKeys)
  part    some blocks under a missing key    sealed  the whole file under a missing key
  absent  the FileDataID is not in the build's root

`fetch` then downloads and decodes single files (md5 checked) to prove a state.
Nothing is written to the retail store's file index, only to its meta/ cache.
"""
import hashlib
import re
import struct
from collections import Counter
from typing import Dict, Iterable, List, Optional, Set, Tuple

from lib import casc_store as cs

STATES = ('open', 'keyed', 'part', 'sealed', 'absent')
# WDT MAID: eight FileDataIDs per tile
TILE_FILES = ('root', 'obj0', 'obj1', 'tex0', 'lod', 'maptexture', 'maptexture_n', 'minimap')
_KEY = re.compile(r'e:\{([0-9A-Fa-f]{16}),')


def chunks(data: bytes) -> List[Tuple[str, bytes]]:
    """Top-level IFF chunks; the on-disk magic is reversed (ADT/WDT/WMO), M2 chunks are not."""
    out, o = [], 0
    while o + 8 <= len(data):
        size = struct.unpack_from('<I', data, o + 4)[0]
        out.append((data[o:o + 4][::-1].decode('latin1'), data[o + 8:o + 8 + size]))
        o += 8 + size
    return out


def _u32s(b: bytes) -> Tuple[int, ...]:
    return struct.unpack(f'<{len(b) // 4}I', b[:len(b) // 4 * 4])


class Survey:
    def __init__(self, product: str = 'wow_classic_beta'):
        self.cdn = cs.CDN(product=product)
        self.version = self.cdn.version
        cs.refresh_keys(lambda *_: None)
        self.root = cs.root(self.cdn)
        self.enc = cs.encoding(self.cdn, set(self.root.values()))
        self._specs()

    def _specs(self) -> None:
        """ekey -> (index into specs, encoded size), from the encoding table's second half."""
        raw = cs.blte(self.cdn.get('data', self.cdn.build_config['encoding'][1], cache=True))
        ck_sz, ek_sz = raw[3], raw[4]
        ce_kb, ee_kb = struct.unpack_from('>HH', raw, 5)
        ce_pages, ee_pages = struct.unpack_from('>II', raw, 9)
        espec_sz = struct.unpack_from('>I', raw, 18)[0]
        self.specs = raw[22:22 + espec_sz].decode('latin1').split('\0')
        o = 22 + espec_sz + ce_pages * (ck_sz + 16 + ce_kb * 1024) + ee_pages * (ek_sz + 16)
        want = set(self.enc.values())
        self.espec: Dict[bytes, int] = {}
        step = ek_sz + 9
        for p in range(ee_pages):
            q, end = o + p * ee_kb * 1024, o + (p + 1) * ee_kb * 1024
            while q + step <= end:
                ek = raw[q:q + ek_sz]
                idx = struct.unpack_from('>I', raw, q + ek_sz)[0]
                if idx == 0xFFFFFFFF or not any(ek):
                    break
                if ek in want:
                    self.espec[ek] = idx
                q += step
        # an ESpec writes the key name in stored byte order, the reverse of the published name
        have = {k[::-1].hex().upper() for k in cs.tact_keys()}
        self.spec_state: List[Tuple[str, Tuple[str, ...]]] = []
        for s in self.specs:
            keys = [bytes.fromhex(k)[::-1].hex().upper() for k in _KEY.findall(s)]
            miss = tuple(sorted({k for k in keys if k not in have}))
            if not keys:
                st = 'open'
            elif not miss:
                st = 'keyed'
            else:                                    # sealed = every block is under a missing key
                body = s[3:-1] if s.startswith('b:{') else s
                blocks = [b for b in re.split(r',(?=[0-9*]+[KM]?(?:\*[0-9]*)?=)', body) if b]
                raw_miss = [bytes.fromhex(k)[::-1].hex().upper() for k in miss]
                bad = sum(any(k in b.upper() for k in raw_miss) for b in blocks)
                st = 'sealed' if bad == len(blocks) else 'part'
            self.spec_state.append((st, miss))

    def state(self, fdid: int) -> Tuple[str, Tuple[str, ...]]:
        ck = self.root.get(fdid)
        ek = self.enc.get(ck) if ck else None
        if ek is None:
            return 'absent', ()
        i = self.espec.get(ek)
        if i is None:
            raise LookupError(f'{fdid}: no ESpec for its encoded key')
        return self.spec_state[i]

    def count(self, fdids: Iterable[int]) -> Counter:
        return Counter(self.state(f)[0] for f in fdids)

    def fetch(self, fdids: Iterable[int]) -> Dict[int, object]:
        """fdid -> decoded bytes, or the exception that stopped it (Encrypted = missing key)."""
        eks = {f: self.enc[self.root[f]] for f in set(fdids) if self.root.get(f) in self.enc}
        loc = cs.archive_index(self.cdn, set(eks.values()))

        def one(f):
            ek = eks[f]
            try:
                if ek in loc:
                    a, off, size = loc[ek]
                    blob = self.cdn.get('data', a, rng=(off, size))
                else:
                    blob = self.cdn.get('data', ek.hex())
                data = cs.blte(blob)
                if hashlib.md5(data).digest() != self.root[f]:
                    raise ValueError('md5 differs')
                return f, data
            except Exception as ex:
                return f, ex
        with cs.ThreadPoolExecutor(16) as ex:
            return dict(ex.map(one, eks))

    def tiles(self, wdt: bytes) -> Dict[Tuple[int, int], Tuple[int, ...]]:
        """(x, y) -> the eight tile FileDataIDs of a WDT (MAID chunk; x runs first in a row)."""
        maid = dict(chunks(wdt)).get('MAID', b'')
        out = {}
        for i in range(len(maid) // 32):
            ids = struct.unpack_from('<8I', maid, i * 32)
            if any(ids):
                out[(i % 64, i // 64)] = ids
        return out


def wdt_wmo(wdt: bytes) -> Optional[int]:
    """The global WMO's FileDataID of a WMO-only map."""
    m = dict(chunks(wdt)).get('MODF', b'')
    return struct.unpack_from('<I', m)[0] if len(m) >= 64 else None


def placements(obj0: bytes) -> Tuple[Set[int], Set[int]]:
    """(M2 fdids, WMO fdids) placed by a modern _obj0 ADT (entries whose id is a FileDataID)."""
    c = dict(chunks(obj0))
    dd, mf = c.get('MDDF', b''), c.get('MODF', b'')
    m2 = {struct.unpack_from('<I', dd, o)[0] for o in range(0, len(dd) - 35, 36)
          if struct.unpack_from('<H', dd, o + 34)[0] & 0x40}
    wmo = {struct.unpack_from('<I', mf, o)[0] for o in range(0, len(mf) - 63, 64)
           if struct.unpack_from('<H', mf, o + 56)[0] & 0x8}
    return m2, wmo


def wmo_groups(root_wmo: bytes) -> List[int]:
    return [x for x in _u32s(dict(chunks(root_wmo)).get('GFID', b'')) if x]


def m2_files(m2: bytes) -> Dict[str, List[int]]:
    """Files a modern M2 needs: skins, textures, animations, skeleton."""
    c = {k[::-1]: v for k, v in chunks(m2)}
    out = {'skin': list(_u32s(c.get('SFID', b''))), 'texture': list(_u32s(c.get('TXID', b''))),
           'skeleton': list(_u32s(c.get('SKID', b''))),
           'anim': [struct.unpack_from('<I', c['AFID'], o + 4)[0] for o in range(0, len(c.get('AFID', b'')), 8)]}
    return {k: [x for x in v if x] for k, v in out.items()}


def area_ids(adt_root: bytes) -> Counter:
    """AreaTable id -> number of map chunks, from a root ADT."""
    return Counter(struct.unpack_from('<I', d, 0x34)[0] for n, d in chunks(adt_root) if n == 'MCNK')


def wmo_files(root_wmo: bytes) -> Dict[str, List[int]]:
    """Group files, doodad models and textures of a modern WMO root."""
    c = dict(chunks(root_wmo))
    mats = c.get('MOMT', b'')
    tex = {x for o in range(0, len(mats) - 63, 64)
           for x in (struct.unpack_from('<I', mats, o + 12)[0], struct.unpack_from('<I', mats, o + 24)[0]) if x}
    return {'group': wmo_groups(root_wmo), 'doodad': sorted({x for x in _u32s(c.get('MODI', b'')) if x}),
            'texture': sorted(tex)}


# ---- DB2 rows (wago.tools csv of the same build) ------------------------------------------
def table(name: str, build: str) -> List[Dict[str, str]]:
    import csv
    import io
    from lib.retail import WAGO
    f = cs.META / f'db2_{build}_{name}.csv'
    if not f.exists():
        text = cs._http(WAGO.replace('/api', '') + f'/db2/{name}/csv?build={build}')
        if text.lstrip()[:1] in (b'<', b'{', b''):   # an error page, not rows
            raise ValueError(f'{name}: wago.tools has no csv for {build}')
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text)
    return list(csv.DictReader(io.StringIO(f.read_text(errors='replace'))))


def zone_tiles(area: int, build: str) -> Tuple[int, Set[Tuple[int, int]]]:
    """(map id, tiles under the zone's world map rectangle) from UiMapAssignment."""
    rows = [r for r in table('UiMapAssignment', build) if r['AreaID'] == str(area)]
    if not rows:
        raise LookupError(f'no world map rectangle for area {area}')
    r = rows[0]
    x0, y0, x1, y1 = (float(r[f'Region_{i}']) for i in (0, 1, 3, 4))
    s = 1600 / 3
    t = {(x, y) for x in range(max(0, int(32 - y1 / s)), min(63, int(32 - y0 / s)) + 1)
         for y in range(max(0, int(32 - x1 / s)), min(63, int(32 - x0 / s)) + 1)}
    return int(r['MapID']), t


def race_models(race: int, build: str) -> List[Tuple[int, int, int]]:
    """(sex, model fdid, skeleton fdid) of a playable race."""
    def by(name):
        return {r['ID']: r for r in table(name, build)}
    cm, di, md = by('ChrModel'), by('CreatureDisplayInfo'), by('CreatureModelData')
    return [(int(r['Sex']), int(md[di[cm[r['ChrModelID']]['DisplayID']]['ModelID']]['FileDataID']),
             int(cm[r['ChrModelID']]['SkeletonFileDataID']))
            for r in table('ChrRaceXChrModel', build) if r['ChrRacesID'] == str(race)]


def race_textures(race: int, build: str) -> Set[int]:
    """Skin, face, hair and similar textures of a race's character customisation choices."""
    models = {r['ChrModelID'] for r in table('ChrRaceXChrModel', build) if r['ChrRacesID'] == str(race)}
    opts = {r['ID'] for r in table('ChrCustomizationOption', build) if r['ChrModelID'] in models}
    choices = {r['ID'] for r in table('ChrCustomizationChoice', build) if r['ChrCustomizationOptionID'] in opts}
    mats = {r['ChrCustomizationMaterialID'] for r in table('ChrCustomizationElement', build)
            if r['ChrCustomizationChoiceID'] in choices} - {'0'}
    res = {r['MaterialResourcesID'] for r in table('ChrCustomizationMaterial', build) if r['ID'] in mats}
    return {int(r['FileDataID']) for r in table('TextureFileData', build) if r['MaterialResourcesID'] in res}


def describe(data: bytes) -> str:
    """What a decoded file is, by parsing it."""
    if data[:4] == b'MD21':
        n = struct.unpack_from('<I', data, 8 + 4)[0]
        md = data[8:]
        name = md[struct.unpack_from('<I', md, 12)[0]:][:struct.unpack_from('<I', md, 8)[0]].rstrip(b'\0')
        return (f"M2 v{n} '{name.decode('latin1')}', {struct.unpack_from('<I', md, 0x3C)[0]:,} vertices, "
                + ', '.join(f'{len(v)} {k}' for k, v in m2_files(data).items()))
    if data[:4] == b'BLP2':
        return 'BLP2 {}x{}'.format(*struct.unpack_from('<II', data, 12))
    if data[:4] == b'SKIN':
        return f'M2 skin, {struct.unpack_from("<I", data, 12)[0] // 3:,} triangles'
    try:
        names = Counter(n for n, _ in chunks(data))
    except struct.error:
        return f'unknown {data[:4]!r}'
    c = dict(chunks(data))
    if 'MOHD' in c:
        return 'WMO root, ' + ', '.join(f'{len(v)} {k}' for k, v in wmo_files(data).items())
    if 'MOGP' in c:
        return f"WMO group, {len(dict(chunks(c['MOGP'][68:])).get('MOVT', b'')) // 12:,} vertices"
    if 'MAIN' in c:
        return f"WDT, MAID {len(c.get('MAID', b'')):,} bytes"
    if 'MHDR' in c and names['MCNK']:
        return f"ADT root, {names['MCNK']} chunks, areas {dict(area_ids(data).most_common(4))}"
    if 'MDDF' in c or 'MODF' in c:
        m2, wmo = placements(data)
        return f"ADT obj0, {len(c.get('MDDF', b'')) // 36:,} M2 and {len(c.get('MODF', b'')) // 64} WMO placements"
    return 'chunks ' + ', '.join(f'{k}x{v}' for k, v in list(names.items())[:8])
