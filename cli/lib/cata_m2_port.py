"""Cata 4.3.4 (MD20 v272) model + skin -> WotLK 3.3.5a (v264), for shipping a donor model.

Used by the goblin/Gilneas port gen (`ctx.ship_model`, ACI-499) to give Cata-only weapon
models a real file instead of an icon-only ItemDisplayInfo row (which the client draws as
the blue checkered missing-model cube).

Two converters, tried in order:
  1. `m2_retroport.retroport` (pure Python, byte-exact, I-328): version word + the
     texture-unit-lookup repair, skin shader ids zeroed. Refuses particle / ribbon
     emitters and texture_combiner_combos.
  2. MultiConverter (wine, Zeppelin-Tools/Retroport, the tool kajamite/fallback models
     used): rewrites particle emitters, fills the lookup table and splits Cata combo
     shaders into WotLK batches (Firearm_2H_Rifle_Worgen_B_01: shader 0x8000 -> 2
     batches + global flag 0x08). Needs ~/.local/wine + ~/.wine-retroport.

`hardcoded_textures` lists the type-0 texture names an M2 carries: particle and
reflection textures the caller must ship when they are not stock (Flower_Petal.blp,
GlowStar.blp).
"""
import hashlib
import os
import shutil
import struct
import subprocess
import tempfile

from lib import m2_retroport

TOOLS = "/workspace/project/Zeppelin-Tools"
MC_DIR = os.path.join(TOOLS, "Retroport", "retroport_tools", "MultiConverter2")
WINE = os.path.expanduser("~/.local/wine/bin/wine")
WINEPREFIX = os.path.expanduser("~/.wine-retroport")


class PortFailed(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def hardcoded_textures(m2):
    """Type-0 texture filenames embedded in an MD20 (any version)."""
    n, o = struct.unpack_from("<II", m2, 0x50)
    out = []
    for i in range(n):
        typ, _fl, nl, no = struct.unpack_from("<IIII", m2, o + 16 * i)
        if typ == 0 and nl:
            out.append(m2[no:no + nl].rstrip(b"\0").decode("latin1"))
    return out


def _multiconverter(m2, skin, stem):
    if not (os.path.exists(WINE) and os.path.isdir(WINEPREFIX)):
        raise PortFailed("MultiConverter needs wine (%s) and prefix %s" % (WINE, WINEPREFIX))
    work = tempfile.mkdtemp(prefix="cata_m2_port_")
    try:
        p = os.path.join(work, stem + ".m2")
        open(p, "wb").write(m2)
        open(os.path.join(work, stem + "00.skin"), "wb").write(skin)
        env = dict(os.environ, WINEPREFIX=WINEPREFIX, WINEDEBUG="-all")
        r = subprocess.run([WINE, "MultiConverter_Console.exe", "Z:" + p], cwd=MC_DIR, env=env,
                           input="\n", capture_output=True, text=True, timeout=300)
        out = open(p, "rb").read()
        if struct.unpack_from("<I", out, 4)[0] != m2_retroport.VERSION_WOTLK:
            raise PortFailed("MultiConverter left %s at v%d: %s" % (
                stem, struct.unpack_from("<I", out, 4)[0], (r.stdout + r.stderr)[-200:]))
        return out, open(os.path.join(work, stem + "00.skin"), "rb").read()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def convert(m2, skin, stem):
    """(cata m2, cata 00.skin, file stem) -> (m2_264, skin_264, tool name)."""
    v = struct.unpack_from("<I", m2, 4)[0]
    if m2[:4] != b"MD20" or v not in (m2_retroport.VERSION_CATA, m2_retroport.VERSION_WOTLK):
        raise PortFailed("%s: not MD20 v264/v272 (%r v%d)" % (stem, m2[:4], v))
    if v == m2_retroport.VERSION_WOTLK:
        return m2, skin, "copy"
    try:
        return (m2_retroport.retroport(m2), m2_retroport.retroport_skin(skin),
                "cli/lib/m2_retroport.py")
    except m2_retroport.NotRetroportable:
        pass
    a, b = _multiconverter(m2, skin, stem)
    lookup = struct.unpack_from("<38I", a, 8)[32]
    if not lookup:                                   # #132 guard (I-328)
        a = m2_retroport.ensure_texture_unit_lookup(a)
    return a, b, "MultiConverter2 (wine)"
