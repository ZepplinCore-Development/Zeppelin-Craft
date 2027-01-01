"""Moored gameobject decks in a base map's navmesh (ACI-588). Config: cli/data/deck_navmesh.json.

The navmesh is built from terrain and static vmaps; a gameobject (moored ship, gangplank) is neither,
so players walk its deck by client collision while pets path through the water below. This rebuilds the
tiles the objects touch with their models injected, like the server swaps of lib/terrain_swap_build.py,
but under the base map's own id. The base vmaps stay as they are: a spawned object already collides
through the server's dynamic tree, provided its display is in GameObjectModels.dtree (server_models).
"""
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

from lib.terrain_swap_build import (DATA, MMAPS_GENERATOR, NOBLE_LIBS, VMAP_MAGIC, _go_models, _spawn_record,
                                    _tiles_of, _vmtree_with_slots, map_name)

CRAFT = Path(__file__).resolve().parents[2]
CONFIG = CRAFT / "cli/data/deck_navmesh.json"


def load_config(key):
    conf = {k: v for k, v in json.load(open(CONFIG)).items() if not k.startswith("_")}
    if key not in conf:
        raise SystemExit(f"no deck '{key}' in {CONFIG} (known: {', '.join(sorted(conf))})")
    return conf[key]


def m2_collision(path):
    """(vertices, triangles) of a 3.3.5 M2's collision mesh, as vmap4_extractor writes them."""
    d = open(path, "rb").read()
    if d[:4] != b"MD20":
        raise SystemExit(f"{path}: not a 3.3.5 M2")
    nt, ot, nv, ov = struct.unpack_from("<4I", d, 0xD8)
    if not nt or not nv:
        raise SystemExit(f"{path}: no collision mesh")
    idx = struct.unpack_from("<%dH" % nt, d, ot)
    return ([struct.unpack_from("<3f", d, ov + 12 * i) for i in range(nv)],
            [(idx[i], idx[i + 2], idx[i + 1]) for i in range(0, nt, 3)])


def _bounds(verts):
    return tuple(min(v[i] for v in verts) for i in range(3)) + tuple(max(v[i] for v in verts) for i in range(3))


def _bih(bound, prims):
    """BIH with one leaf that holds every primitive."""
    return (struct.pack("<6f", *bound) + struct.pack("<4I", 3, 3 << 30, prims, 0)
            + struct.pack("<%dI" % (prims + 1), prims, *range(prims)))


def vmo_bytes(verts, tris):
    """One-group .vmo (WorldModel::writeFile)."""
    b = _bounds(verts)
    return (VMAP_MAGIC + b"WMOD" + struct.pack("<2I", 8, 0) + b"GMOD" + struct.pack("<I", 1)
            + struct.pack("<6f2I", *b, 0, 0)
            + b"VERT" + struct.pack("<2I", 4 + 12 * len(verts), len(verts)) + b"".join(struct.pack("<3f", *v) for v in verts)
            + b"TRIM" + struct.pack("<2I", 4 + 12 * len(tris), len(tris)) + b"".join(struct.pack("<3I", *t) for t in tris)
            + b"MBIH" + _bih(b, len(tris)) + b"LIQU" + struct.pack("<I", 0)
            + b"GBIH" + _bih(b, 1))


def _replace(path, blob):
    """Rename into place: other trees (data/swapnav) hold hard links to the old file."""
    with open(path + ".new", "wb") as f:
        f.write(blob)
    os.replace(path + ".new", path)


def add_server_models(models, vmaps, log=print):
    """Write <Name>.m2.vmo and the GameObjectModels.dtree row of each {display: M2 path} into `vmaps`."""
    dtree = os.path.join(vmaps, "GameObjectModels.dtree")
    d = open(dtree, "rb").read()
    want = {int(k): v for k, v in models.items()}
    out, p = d[:8], 8
    while p < len(d):                                  # every row but ours
        did, _wmo, nl = struct.unpack_from("<IBI", d, p)
        end = p + 9 + nl + 24
        if did not in want:
            out += d[p:end]
        p = end
    for did, rel in sorted(want.items()):
        verts, tris = m2_collision(CRAFT / rel)
        name = Path(rel).stem.capitalize() + ".m2"
        _replace(os.path.join(vmaps, name + ".vmo"), vmo_bytes(verts, tris))
        out += struct.pack("<IBI", did, 0, len(name)) + name.encode() + struct.pack("<6f", *_bounds(verts))
        log(f"display {did}: {name}.vmo, {len(tris)} collision triangles")
    if out != d:
        _replace(dtree, out)


def build(key, stage, data=DATA, install=False, bare=False, log=print):
    """Build the tiles deck `key` touches in `stage` (emptied first; same filesystem as data/).
    bare = without the objects (control: must equal a tile that never had them). Returns the tile names."""
    c = load_config(key)
    m = c["map"]
    live, stage = os.path.join(data, "vmaps"), os.path.abspath(stage)
    if os.path.exists(stage):
        if not os.path.exists(os.path.join(stage, ".deck-stage")):
            raise SystemExit(f"{stage} exists and is not a deck stage")
        shutil.rmtree(stage)
    svmaps, smaps, smmaps = (os.path.join(stage, s) for s in ("vmaps", "maps", "mmaps"))
    for s in (svmaps, smaps, smmaps):
        os.makedirs(s)
    open(os.path.join(stage, ".deck-stage"), "w").close()
    shutil.copyfile(os.path.join(data, "mmaps-config.yaml"), os.path.join(stage, "mmaps-config.yaml"))
    for f in os.listdir(live):
        if not f.endswith((".vmtree", ".vmtile", ".new")):
            os.link(os.path.join(live, f), os.path.join(svmaps, f))
    add_server_models(c.get("server_models", {}), svmaps, log=log)

    gos = _go_models({"gameobjects": c["gameobjects"]}, svmaps)
    if any(g["map"] != m for g in gos):
        raise SystemExit(f"{key}: a gameobject is not on map {m}")
    tiles = sorted({t for g in gos for t in _tiles_of(g)})
    tree, first = _vmtree_with_slots(os.path.join(live, f"{m:03}.vmtree"), len(gos))
    _replace(os.path.join(svmaps, f"{m:03}.vmtree"), tree)
    # the whole map as links: the tile's grid position inside the navmesh counts from the map's first tile
    for src, dst in ((os.path.join(data, "maps"), smaps), (live, svmaps)):
        for f in os.listdir(src):
            if f.startswith(f"{m:03}") and f.endswith((".map", ".vmtile")):
                os.link(os.path.join(src, f), os.path.join(dst, f))
    for x, y in tiles:
        recs = []
        for i, g in enumerate(gos):
            if (x, y) in _tiles_of(g) and not bare:
                recs.append(_spawn_record(g, first + i))
        name = f"{m:03}_{x:02}_{y:02}.vmtile"
        src = os.path.join(live, name)
        d = open(src, "rb").read() if os.path.exists(src) else VMAP_MAGIC + struct.pack("<I", 0)
        n, = struct.unpack_from("<I", d, 8)
        _replace(os.path.join(svmaps, name), VMAP_MAGIC + struct.pack("<I", n + len(recs)) + d[12:] + b"".join(recs))

    lib = os.path.join(NOBLE_LIBS, "root/usr/lib/x86_64-linux-gnu")
    if not os.path.exists(os.path.join(lib, "ld-linux-x86-64.so.2")):
        raise SystemExit(f"no Ubuntu 24.04 libraries: cd {NOBLE_LIBS} && python3 get.py")
    names = []
    for x, y in tiles:
        r = subprocess.run([os.path.join(lib, "ld-linux-x86-64.so.2"), "--library-path", lib, MMAPS_GENERATOR, str(m),
                            "--tile", f"{x},{y}", "--threads", "1", "--silent",
                            "--config", os.path.join(stage, "mmaps-config.yaml")],
                           cwd=stage, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        f = map_name(m, x, y)[:-4] + ".mmtile"
        new, old = os.path.join(smmaps, f), os.path.join(data, "mmaps", f)
        head = lambda p: open(p, "rb").read(12)          # magic, dtVersion, mmapVersion
        if r.returncode or not os.path.exists(new) or head(new) != head(old):
            raise SystemExit(f"{f}: exit {r.returncode}, missing or another version\n{(r.stdout + r.stderr)[-1500:]}")
        mmap = f"{m:03}.mmap"
        if open(os.path.join(smmaps, mmap), "rb").read() != open(os.path.join(data, "mmaps", mmap), "rb").read():
            raise SystemExit(f"{mmap}: navmesh parameters differ from the live ones, the tile would not load")
        log(f"{f}: {os.path.getsize(old)} -> {os.path.getsize(new)} bytes")
        names.append(f)
    if install and not bare:
        add_server_models(c.get("server_models", {}), live, log=log)
        for f in names:
            _replace(os.path.join(data, "mmaps", f), open(os.path.join(smmaps, f), "rb").read())
        log(f"installed {len(names)} tile(s) in {data} (restart the worldserver)")
    return names
