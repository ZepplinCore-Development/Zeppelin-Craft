"""I-471: which shipped M2 models draw their alpha-key (blend mode 1) batches at the retail threshold.

3.3.5 tests alpha-key texels against 224/255; Cataclysm and later test against 128/255, and their
textures are painted for that (foliage fades to alpha 128-223 at the leaf edges, which 3.3.5 cuts away).
The threshold belongs to how a TEXTURE's alpha was painted, so the rule is decided per texture and
lifted to the model (the client flags the model, CM2Shared, once at load):

  a model is RETAIL-KEYED when
    - it ships as MD21 (a retail file, ZepModernM2 downports it at load), or
    - one of its alpha-key draws (blend-mode-1 batches in skin 00, alpha-key particle emitters and ribbons,
      which all go through the same material setup) samples a texture whose shipped bytes are NOT the stock
      3.3.5 file: a path stock does not have, or a stock path a zpak replaces - unless that replacement
      is an upscale of the stock texture (same alpha mask at the stock size), which keeps 3.3.5 painting.
      A replaceable texture slot (creature/item skin, type != 0) counts as non-stock when the M2 itself
      is not the stock file (a pack's own mesh wears that pack's skins).

Every other model keeps 224, including every stock model that still wears stock textures (the Shattrath
brazier Morfium found). Candidates: every M2 the enabled mpq/hybrid zpaks ship (winner in client load
order: later patch letter, then higher zpak priority) plus every stock M2 that names a replaced texture.
"""
import hashlib
import json
import pickle
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib import model_sources as ms

CACHE = Path('/workspace/project/logs/m2_alpha_key_cache.pkl')
CACHE_VERSION = 3
UPSCALE_MATCH = 0.97        # share of stock-size texels whose (alpha >= 224) agrees with stock = an upscale


def shipped_winners(zpaks_dir: Path) -> Dict[str, Tuple[str, Path]]:
    """normalised path -> (zpak, file) of the copy the client loads (patch-*.MPQ sorted, later wins;
    inside one MPQ the higher-priority zpak's copy)."""
    rows = []
    for d in sorted(zpaks_dir.iterdir()):
        mf = d / 'zpak.json'
        if not mf.is_file():
            continue
        try:
            man = json.loads(mf.read_text())
        except ValueError:
            continue
        if not man.get('enabled', True) or man.get('type') not in ('mpq', 'hybrid'):
            continue
        rows.append(((man.get('client_patch') or '').upper(), int(man.get('priority', 0) or 0), d.name, d))
    out: Dict[str, Tuple[str, Path]] = {}
    for _, _, name, d in sorted(rows):
        for sub in ('parsed-assets', 'wxl-assets'):
            for k, f in ms.list_files(d / 'mpq' / sub).items():
                out[k] = (name, f)
    return out


class _Cache:
    def __init__(self):
        self.data = {}
        try:
            v, d = pickle.loads(CACHE.read_bytes())
            if v == CACHE_VERSION:
                self.data = d
        except Exception:
            pass
        self.dirty = False

    def get(self, kind: str, f: Path, fn):
        size, mt = ms.FILE_STAT.get(str(f)) or (f.stat().st_size, int(f.stat().st_mtime))
        k = (kind, str(f))
        hit = self.data.get(k)
        if hit and hit[0] == size and hit[1] == mt:
            return hit[2]
        val = fn(f)
        self.data[k] = (size, mt, val)
        self.dirty = True
        return val

    def save(self):
        if self.dirty:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            tmp = CACHE.with_suffix('.tmp')
            tmp.write_bytes(pickle.dumps((CACHE_VERSION, self.data)))
            tmp.replace(CACHE)


def _sha1(f: Path) -> str:
    h = hashlib.sha1()
    with f.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _m2_head(f: Path):
    """('md21', None) | ('md20', {textures, texlookup, blend}) | (None, None)."""
    with f.open('rb') as fh:
        data = fh.read()
    if data[:4] == b'MD21':
        return 'md21', None
    if data[:4] != b'MD20':
        return None, None
    try:
        def arr(off):
            return struct.unpack_from('<II', data, off)
        n_tex, o_tex = arr(0x50)
        textures = []
        for i in range(n_tex):
            t, _fl, ln, no = struct.unpack_from('<IIII', data, o_tex + 16 * i)
            name = data[no:no + ln].split(b'\0')[0].decode('latin-1') if ln else ''
            textures.append((t, name))
        n_mat, o_mat = arr(0x70)
        blend = [struct.unpack_from('<HH', data, o_mat + 4 * i)[1] for i in range(n_mat)]
        n_lk, o_lk = arr(0x80)
        lk = [struct.unpack_from('<h', data, o_lk + 2 * i)[0] for i in range(n_lk)]
        # particles and ribbons draw through the same material path (CM2SceneRender::SetupMaterial with the
        # model's CM2Shared): (M2 blend mode, [texture indices]) each. Particle blending type 1 = alpha key.
        ver = struct.unpack_from('<I', data, 4)[0]
        extra = []
        n_par, o_par = arr(0x128)
        psize = 476 if ver <= 264 else 492
        for i in range(n_par):
            b = o_par + psize * i
            tex = struct.unpack_from('<H', data, b + 0x16)[0]
            texs = [tex] if ver <= 264 else sorted({tex & 0x1F, (tex >> 5) & 0x1F, (tex >> 10) & 0x1F})
            extra.append((1 if data[b + 0x28] == 1 else 0, texs))
        n_rib, o_rib = arr(0x120)
        for i in range(n_rib):
            b = o_rib + 0xB0 * i
            nt, ot = struct.unpack_from('<II', data, b + 0x14)
            nm, om = struct.unpack_from('<II', data, b + 0x1C)
            texs = [struct.unpack_from('<H', data, ot + 2 * k)[0] for k in range(min(nt, 16))]
            mats = [struct.unpack_from('<H', data, om + 2 * k)[0] for k in range(min(nm, 16))]
            if mats and mats[0] < n_mat:
                extra.append((blend[mats[0]], texs))
        return 'md20', {'textures': textures, 'blend': blend, 'texlookup': lk, 'extra': extra}
    except struct.error:
        return None, None


def _skin_batches(f: Path) -> List[Tuple[int, int, int]]:
    """(material index, texture count, texture combo index) per skin batch."""
    b = f.read_bytes()
    if len(b) < 44 or b[:4] != b'SKIN':
        return []
    nb, ob = struct.unpack_from('<II', b, 36)
    out = []
    for i in range(nb):
        if ob + 24 * i + 24 > len(b):
            break
        mat, _layer, tcount, tcombo = struct.unpack_from('<HHHH', b, ob + 24 * i + 10)
        out.append((mat, tcount, tcombo))
    return out


MASK_SIDE = 128             # alpha masks are compared at this size (largest side), from the matching mip


def blp_alpha(f: Path, side: int = 0):
    """A BLP2's alpha channel as a uint8 numpy array (h, w) from the first mip whose larger side is <= side
    (0 = mip 0), or None for BLP1 / no alpha. Alpha only, decoded with numpy (PIL's DXT decode is pure
    Python and took minutes per thousand textures)."""
    import numpy as np
    b = f.read_bytes()
    if b[:4] != b'BLP2' or len(b) < 148:
        return None
    comp, adepth, atype, mips = b[8], b[9], b[10], b[11]
    if adepth == 0:
        return None
    w, h = struct.unpack_from('<II', b, 12)
    offs = struct.unpack_from('<16I', b, 20)
    sizes = struct.unpack_from('<16I', b, 84)
    lvl = 0
    if side:
        while mips and lvl + 1 < 16 and offs[lvl + 1] and sizes[lvl + 1] and max(w >> lvl, h >> lvl) > side:
            lvl += 1
    mw, mh = max(1, w >> lvl), max(1, h >> lvl)
    data = b[offs[lvl]:offs[lvl] + sizes[lvl]]
    n = mw * mh
    if comp == 1:                                   # palettised: alpha after the indices
        if adepth == 8:
            a = np.frombuffer(data[n:2 * n], np.uint8)
        elif adepth == 1:
            bits = np.unpackbits(np.frombuffer(data[n:n + (n + 7) // 8], np.uint8), bitorder='little')[:n]
            a = bits * 255
        elif adepth == 4:
            nib = np.frombuffer(data[n:n + (n + 1) // 2], np.uint8)
            a = np.stack([nib & 15, nib >> 4], 1).reshape(-1)[:n] * 17
        else:
            return None
        if a.size < n:
            return None
        return a.astype(np.uint8).reshape(mh, mw)
    if comp == 3:
        a = np.frombuffer(data[:n * 4], np.uint8)
        return a.reshape(mh, mw, 4)[:, :, 3].copy() if a.size >= n * 4 else None
    if comp != 2:
        return None
    bw, bh = max(1, (mw + 3) // 4), max(1, (mh + 3) // 4)
    bpb = 8 if atype == 0 else 16
    blk = np.frombuffer(data[:bw * bh * bpb], np.uint8)
    if blk.size < bw * bh * bpb:
        return None
    blk = blk.reshape(bw * bh, bpb)
    if atype == 0:                                  # DXT1: index 3 in 3-colour mode is transparent
        c = blk[:, :4].copy().view('<u2')
        bits = blk[:, 4:8].copy().view('<u4')[:, 0]
        ix = (bits[:, None] >> (2 * np.arange(16, dtype=np.uint32))) & 3
        three = (c[:, 0] <= c[:, 1])[:, None]
        px = np.where(three & (ix == 3), 0, 255).astype(np.uint8)
    elif atype == 1:                                # DXT3: explicit 4-bit alpha
        nib = blk[:, :8]
        px = (np.stack([nib & 15, nib >> 4], 2).reshape(-1, 16) * 17).astype(np.uint8)
    else:                                           # DXT5: interpolated alpha
        a0 = blk[:, 0].astype(np.int32)
        a1 = blk[:, 1].astype(np.int32)
        bits = np.zeros(len(blk), np.uint64)
        for k in range(6):
            bits |= blk[:, 2 + k].astype(np.uint64) << np.uint64(8 * k)
        ix = ((bits[:, None] >> (np.uint64(3) * np.arange(16, dtype=np.uint64))) & np.uint64(7)).astype(np.int32)
        eight = (a0 > a1)[:, None]
        i8 = ((8 - ix) * a0[:, None] + (ix - 1) * a1[:, None]) // 7
        i6 = ((6 - ix) * a0[:, None] + (ix - 1) * a1[:, None]) // 5
        v = np.where(eight, i8, np.where(ix == 6, 0, np.where(ix == 7, 255, i6)))
        v = np.where(ix == 0, a0[:, None], np.where(ix == 1, a1[:, None], v))
        px = np.clip(v, 0, 255).astype(np.uint8)
    img = px.reshape(bh, bw, 4, 4).transpose(0, 2, 1, 3).reshape(bh * 4, bw * 4)[:mh, :mw]
    return img


def _alpha_mask(f: Path, shape=None):
    """alpha >= 224 at a small mip; with `shape`, resampled to that (h, w) first. None without alpha."""
    try:
        import numpy as np
        a = blp_alpha(f, MASK_SIDE if shape is None else max(shape))
        if a is None:
            return None
        if shape is not None and a.shape != tuple(shape):
            from PIL import Image
            a = np.asarray(Image.fromarray(a).resize((shape[1], shape[0]), Image.BILINEAR))
        return a >= 224
    except Exception:
        return None


class Classifier:
    def __init__(self, craft_root: Path, log=print):
        self.root = craft_root
        self.log = log
        self.cache = _Cache()
        ms.stock_asset('')
        self.stock: Dict[str, Path] = ms._stock_asset_index
        self.eff = shipped_winners(craft_root / 'zpaks')
        self._tex: Dict[str, Tuple[bool, str]] = {}

    def _hash(self, f: Path) -> str:
        return self.cache.get('sha1', f, _sha1)

    def _file(self, p: str) -> Tuple[Optional[Path], str]:
        w = self.eff.get(p)
        if w:
            return w[1], w[0]
        s = self.stock.get(p)
        return (s, 'stock') if s else (None, '')

    def is_stock_file(self, p: str) -> bool:
        w, s = self.eff.get(p), self.stock.get(p)
        if not w:
            return s is not None
        return s is not None and self._hash(w[1]) == self._hash(s)

    def texture_origin(self, p: str) -> Tuple[bool, str]:
        """(retail-keyed?, why) for one texture path as it ships."""
        if p in self._tex:
            return self._tex[p]
        w, s = self.eff.get(p), self.stock.get(p)
        if not w:
            r = (False, 'stock') if s else (False, 'missing')
        elif not s:
            r = (True, 'new:' + w[0])
        elif self._hash(w[1]) == self._hash(s):
            r = (False, 'stock')
        else:
            st = self.cache.get('amask', s, lambda f: _alpha_mask(f))
            if st is None:
                r = (True, 'replaced:' + w[0])
            else:
                sh = st.shape
                pk = self.cache.get('amask%dx%d' % sh, w[1], lambda f: _alpha_mask(f, sh))
                if pk is not None and pk.shape == st.shape and float((pk == st).mean()) >= UPSCALE_MATCH:
                    r = (False, 'upscale:' + w[0])
                else:
                    r = (True, 'repainted:' + w[0])
        self._tex[p] = r
        return r

    def classify(self, p: str) -> Tuple[bool, str]:
        """(retail-keyed?, reason) for one model path."""
        f, owner = self._file(p)
        if f is None:
            return False, 'missing'
        kind, h = self.cache.get('m2head', f, _m2_head)
        if kind == 'md21':
            return True, 'md21:' + owner
        if kind != 'md20':
            return False, 'unparsed'
        sk, _ = self._file(p[:-3] + '00.skin')
        if sk is None:
            return False, 'no-skin'
        batches = self.cache.get('skin', sk, _skin_batches)
        own_mesh = owner != 'stock' and not self.is_stock_file(p)
        tex, lk, blend = h['textures'], h['texlookup'], h['blend']
        users = []                                  # texture indices each alpha-key draw samples
        for mat, tcount, tcombo in batches:
            if mat < len(blend) and blend[mat] == 1:
                users.append([lk[tcombo + k] for k in range(max(1, tcount)) if tcombo + k < len(lk)])
        users += [texs for bl, texs in h.get('extra', ()) if bl == 1]
        keyed = bool(users)
        for idxs in users:
            for ti in idxs:
                if not 0 <= ti < len(tex):
                    continue
                t, name = tex[ti]
                if t != 0:
                    if own_mesh:
                        return True, 'skin-slot:' + owner
                    continue
                if not name:
                    continue
                rk, why = self.texture_origin(ms.norm(name))
                if rk:
                    return True, why
        return False, 'stock-keyed' if keyed else 'no-alpha-key'

    def candidates(self) -> List[str]:
        """Every shipped M2, plus every stock M2 that names a texture a zpak replaces."""
        out = {p for p in self.eff if p.endswith('.m2')}
        replaced = {p for p in self.eff if p.endswith('.blp') and p in self.stock}
        for p, f in self.stock.items():
            if not p.endswith('.m2') or p in out:
                continue
            kind, h = self.cache.get('m2head', f, _m2_head)
            if kind == 'md20' and any(t == 0 and ms.norm(n) in replaced for t, n in h['textures']):
                out.add(p)
        return sorted(out)

    def run(self) -> Dict[str, str]:
        """model path -> reason, for every retail-keyed model."""
        keyed: Dict[str, str] = {}
        stats: Dict[str, int] = {}
        try:
            for p in self.candidates():
                rk, why = self.classify(p)
                stats[why.split(':')[0]] = stats.get(why.split(':')[0], 0) + 1
                if rk:
                    keyed[p] = why
        finally:
            self.cache.save()
        self.stats = stats
        return keyed
