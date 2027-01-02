"""Server side of an ADT height edit (ACI-378): heights in data/maps, navmesh tile in data/mmaps.

`zep build adt-place` changes only the client's ground. The server keeps its own copy of the heights
(extracted .map) and a navmesh built from it, so pets, summons and the indoors test use the old ground
until the tile is redone. This writes the changed vertices into the one .map and rebuilds its .mmtile,
without a full extraction. Liquid, holes and area ids are not touched.
"""
import os
import shutil
import struct
import subprocess
from pathlib import Path

from lib.adt_placement import CHUNK_SIZE, MAP_HALF, AdtFile
from lib.deck_navmesh import _replace
from lib.terrain_swap_build import DATA, MMAPS_GENERATOR, NOBLE_LIBS

V9, V8 = 129, 128


def patch_heights(blob: bytes, adt: AdtFile, tile_x: int, tile_y: int, tol: float):
    """(new .map bytes, [(x, y, old, new)]): every height further than `tol` from the ADT's vertex."""
    at = struct.unpack_from('<I', blob, 20)[0]
    magic, flags, lo, hi = struct.unpack_from('<4sIff', blob, at)
    if magic != b'MHGT' or flags & 0x1:
        raise ValueError('.map has no height section')
    fmt, size, top = ('H', 2, 65535) if flags & 0x2 else ('B', 1, 255) if flags & 0x4 else ('f', 4, 0)
    out, changed = bytearray(blob), []
    step = CHUNK_SIZE / 8.0
    x0, y0 = MAP_HALF - tile_y * CHUNK_SIZE * 16, MAP_HALF - tile_x * CHUNK_SIZE * 16
    for _, _, _, i, x, y, h in adt._terrain_vertices():
        r, c = (x0 - x) / step, (y0 - y) / step
        if i % 17 < 9:
            off = at + 16 + (round(r) * V9 + round(c)) * size
        else:
            off = at + 16 + (V9 * V9 + int(r) * V8 + int(c)) * size
        raw = struct.unpack_from('<' + fmt, out, off)[0]
        old = raw if fmt == 'f' else lo + raw * (hi - lo) / top
        if abs(old - h) <= tol:
            continue
        if fmt != 'f' and h < lo:        # dug far down (cliff_depth): the tile's lowest storable height is under every floor too
            h = lo
            if abs(old - h) <= tol:
                continue
        if fmt != 'f' and h > hi:
            raise ValueError(f'height {h:.2f} is outside the range {lo:.2f}..{hi:.2f} the .map can store')
        struct.pack_into('<' + fmt, out, off, h if fmt == 'f' else round((h - lo) * top / (hi - lo)))
        changed.append((x, y, old, h))
    return bytes(out), changed


def sync(adt_path, map_id: int, tile_x: int, tile_y: int, stage: str, *, tol=0.05, install=False, data=DATA, log=print):
    """Patch the tile's .map and rebuild its .mmtile in `stage`; install = replace both in data/."""
    name = f'{map_id:03}{tile_y:02}{tile_x:02}'
    live_map = os.path.join(data, 'maps', name + '.map')
    blob, changed = patch_heights(open(live_map, 'rb').read(), AdtFile(Path(adt_path).read_bytes()), tile_x, tile_y, tol)
    log(f'{name}.map: {len(changed)} heights differ by more than {tol} yd')
    for x, y, old, new in changed[:40]:
        log(f'  {x:.1f} {y:.1f}: {old:.2f} -> {new:.2f}')
    if not changed:
        return []
    if os.path.exists(stage):
        raise SystemExit(f'{stage} exists: remove it first')
    for s in ('maps', 'vmaps', 'mmaps'):
        os.makedirs(os.path.join(stage, s))
    shutil.copyfile(os.path.join(data, 'mmaps-config.yaml'), os.path.join(stage, 'mmaps-config.yaml'))
    # the whole map as links: the tile's place in the navmesh counts from the map's first tile
    for s, keep in (('maps', lambda f: f.startswith(f'{map_id:03}')),
                    ('vmaps', lambda f: not f.endswith(('.vmtree', '.vmtile', '.new')) or f.startswith(f'{map_id:03}'))):
        for f in os.listdir(os.path.join(data, s)):
            if keep(f):
                os.link(os.path.join(data, s, f), os.path.join(stage, s, f))
    lib = os.path.join(NOBLE_LIBS, 'root/usr/lib/x86_64-linux-gnu')
    new, old = (os.path.join(d, 'mmaps', name + '.mmtile') for d in (stage, data))

    def generate():
        r = subprocess.run([os.path.join(lib, 'ld-linux-x86-64.so.2'), '--library-path', lib, MMAPS_GENERATOR,
                            str(map_id), '--tile', f'{tile_x},{tile_y}', '--threads', '1', '--silent',
                            '--config', os.path.join(stage, 'mmaps-config.yaml')],
                           cwd=stage, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if r.returncode or not os.path.exists(new):
            raise SystemExit(f'{name}.mmtile: exit {r.returncode}\n{(r.stdout + r.stderr)[-1500:]}')
        return open(new, 'rb').read()

    # Control: the unedited heights must give the live tile. If not, the generator or its input changed since
    # the live navmesh was made, and the new tile would carry that change as well: then only the heights go in.
    control = generate() == open(old, 'rb').read()
    os.remove(new)                                       # the generator skips tiles that exist
    _replace(os.path.join(stage, 'maps', name + '.map'), blob)
    tile = generate()
    log(f'{name}.mmtile: {os.path.getsize(old)} -> {len(tile)} bytes, control ' + ('equal' if control else
        'DIFFERS from the live tile: navmesh not installed, it needs a full mmaps rebuild with this generator'))
    if install:
        _replace(live_map, blob)
        if control:
            _replace(old, tile)
        log(f'installed {name}.map' + (' and .mmtile' if control else '') + f' in {data} (restart the worldserver)')
    return changed
