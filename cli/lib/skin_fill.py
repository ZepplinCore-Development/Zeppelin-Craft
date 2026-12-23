"""F-216: skins for a display that names none, on a model that needs them.

A pack that swaps in a model using creature-skin slots (texture types 11/12/13) must give every
display on it skin names; one it leaves blank draws empty (patch-hd-everything's battaxi: displays
1566 and 24377 get skins, 31725 Recon/Scout Bat none). memory: reference_hd_model_swap_blank_monster_skins.

fill() picks, in order:
  1. the STOCK look: the stock model's hardcoded textures (battaxi: batskin01, batskin02) when the
     option's sources ship files of those names - the same creature, now with the new mesh;
  2. the skins most of the sibling displays on the model name.
Used by the picker's panes and by zep model curate, so both agree.
"""
import struct
from collections import Counter
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

TEX = ('texture_variation_1', 'texture_variation_2', 'texture_variation_3')


def texture_table(m2: bytes) -> List[Tuple[int, str]]:
    if m2[:4] != b'MD20' or len(m2) < 0x58:
        return []
    n, o = struct.unpack_from('<II', m2, 0x50)
    out = []
    for i in range(n):
        if o + 16 * i + 16 > len(m2):
            break                                         # a malformed file: its table runs past the end
        typ, _f, ln, no = struct.unpack_from('<4I', m2, o + 16 * i)
        name = m2[no:no + ln - 1].decode('latin1').replace('\\', '/').lower() if ln and no + ln <= len(m2) else ''
        out.append((typ, name))
    return out


def needed(table: Sequence[Tuple[int, str]]) -> List[int]:
    """Variation indices (0..2) the model reads: type 11 -> 0, 12 -> 1, 13 -> 2."""
    return sorted({t - 11 for t, _ in table if t in (11, 12, 13)})


def drawn(m2: bytes, skin: bytes) -> Dict[int, List[dict]]:
    """Variation indices (0..2) a batch of this skin profile actually samples -> those batches.

    needed() lists the texture RECORDS of type 11/12/13; an HD/retail mesh often carries a record no
    batch samples (HD TallStrider: a type-13 record, one batch, on slot 11), and an unread slot never
    draws white. Each batch reads textureCount units from textureLookup[textureComboIndex..] (ACI-604).
    Per batch: geoset id, material layer, texture unit, blend mode (M2Material), triangle count."""
    tab = texture_table(m2)
    if not tab or skin[:4] != b'SKIN' or len(m2) < 0x88:
        return {}
    nm, om = struct.unpack_from('<II', m2, 0x70)
    nl, ol = struct.unpack_from('<II', m2, 0x80)
    look = [struct.unpack_from('<H', m2, ol + 2 * i)[0] for i in range(nl) if ol + 2 * i + 2 <= len(m2)]
    ns, osub = struct.unpack_from('<II', skin, 0x1C)
    nb, ob = struct.unpack_from('<II', skin, 0x24)
    out: Dict[int, List[dict]] = {}
    for b in range(nb):
        if ob + 24 * b + 24 > len(skin):
            break
        _fl, _pp, _sh, sub, _g, _c, mat, layer, tc, combo = struct.unpack_from('<BbHHHHHHHH', skin, ob + 24 * b)
        geo = struct.unpack_from('<H', skin, osub + 48 * sub)[0] if sub < ns else -1
        tris = struct.unpack_from('<H', skin, osub + 48 * sub + 10)[0] // 3 if sub < ns else 0
        blend = struct.unpack_from('<H', m2, om + 4 * mat + 2)[0] if mat < nm else 0
        for k in range(tc):
            ti = look[combo + k] if combo + k < len(look) else -1
            if 0 <= ti < len(tab) and tab[ti][0] in (11, 12, 13):
                out.setdefault(tab[ti][0] - 11, []).append(
                    {'batch': b, 'geoset': geo, 'layer': layer, 'unit': k, 'blend': blend, 'tris': tris})
    return out


def is_blank(names: Sequence[str], need: Iterable[int]) -> bool:
    need = list(need)
    return bool(need) and all(not str(names[i] if i < len(names) else '').strip() for i in need)


def fill(path: str, table: Sequence[Tuple[int, str]], stock_table: Sequence[Tuple[int, str]],
         has_file: Callable[[str], bool], siblings: Iterable[Sequence[str]]) -> Optional[Tuple[str, str, str]]:
    need = needed(table)
    if not need:
        return None
    folder = path.rsplit('/', 1)[0] + '/'
    hard = [n for t, n in stock_table if t == 0 and n.startswith(folder) and n.endswith('.blp')]
    if len(hard) >= len(need) and all(has_file(h) for h in hard[:len(need)]):
        out = ['', '', '']
        for i, h in zip(need, hard):
            out[i] = h.rsplit('/', 1)[-1][:-4]
        return tuple(out)
    common = Counter(tuple(str(s[i] or '') for i in range(3)) for s in siblings
                     if not is_blank(s, need)).most_common(1)
    return common[0][0] if common else None
