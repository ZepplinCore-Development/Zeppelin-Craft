"""ACF-247 zone lighting for the offline scene renderer: the 3.3.5 client's Light.dbc blend at a spot and a time of day,
turned into the constants the viewer engine's shaders read from their scene uniform block.

The web engine build has no database (apiContainer->databaseHandler = nullptr), so it lights every scene with one
default light and no fog. scene_offline serves a shader bundle in which every read of the scene block's exterior light
and fog fields is replaced by these constants (patch_shaders), so terrain, M2s, WMOs and water all take the zone's
light without an engine rebuild.

3.3.5 light data (all from the live DBC database, i.e. what ships):
  * Light: per map, spheres in DBC units (yd * 36) at (pos_x, pos_z) = (17066.666 - world y, 17066.666 - world x);
    the map's default light sits at 0,0,0. Full weight inside falloff_start, fading to 0 at falloff_end.
  * Light.params_clear -> LightParams id P. LightIntBand rows P*18-17 .. P*18 (colours) and LightFloatBand rows
    P*6-5 .. P*6 (floats), each up to 16 (time, value) keys; time in half-minutes (0-2880), values interpolated
    linearly and wrapped over midnight. Colours are 0xRRGGBB.
  * Sun direction: Light.dbc has none (the client derives it from the time); sun_dir() approximates it, and the
    shaders get it in view space (the scene block's uLookAtMat * world direction), as the engine's own value is.
  * Int bands used: 0 direct (diffuse) colour, 1 ambient, 2-6 sky top..horizon, 7 fog colour.
    Float bands: 0 fog end (DBC units), 1 fog start as a fraction of the end.
"""
from __future__ import annotations

import math
import re

WORLD = 17066.666


def _q(sql):
    from lib.display_reach import _q as q
    return q(sql, dbc=True)


def _interp(times, values, t, colour):
    keys = [(int(a), b) for a, b in zip(times, values)]
    if not keys:
        return (0.0, 0.0, 0.0) if colour else 0.0
    if len(keys) == 1:
        v = keys[0][1]
        return _rgb(v) if colour else float(v)
    for i, (ta, va) in enumerate(keys):
        tb, vb = keys[(i + 1) % len(keys)]
        span = (tb - ta) % 2880 or 2880
        d = (t - ta) % 2880
        if d <= span:
            f = d / span
            if colour:
                a, b = _rgb(va), _rgb(vb)
                return tuple(x + (y - x) * f for x, y in zip(a, b))
            return float(va) + (float(vb) - float(va)) * f
    v = keys[-1][1]
    return _rgb(v) if colour else float(v)


def _rgb(v):
    v = int(v)
    return ((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255


def _bands(table, first, count, t, colour):
    col = 'colour_value' if colour else 'float_value'
    rows = {int(r[0]): r for r in _q(
        f"SELECT id, num_entries, {', '.join(f'time_value_{i}' for i in range(1, 17))}, "
        f"{', '.join(f'{col}_{i}' for i in range(1, 17))} FROM {table} WHERE id BETWEEN {first} AND {first + count - 1}")}
    out = []
    for k in range(count):
        r = rows.get(first + k)
        if not r:
            out.append((0.0, 0.0, 0.0) if colour else 0.0)
            continue
        n = int(r[1] or 0)
        out.append(_interp(r[2:2 + n], r[18:18 + n], t, colour))
    return out


def _params(pid: int, t: int) -> dict:
    ints = _bands('lightintband', pid * 18 - 17, 18, t, True)
    floats = _bands('lightfloatband', pid * 6 - 5, 6, t, False)
    end = floats[0] / 36 if floats[0] else 1000.0
    lp = _q(f"SELECT water_shallow_alpha, water_deep_alpha, ocean_shallow_alpha, ocean_deep_alpha FROM lightparams "
            f"WHERE id = {int(pid)}")
    wa = [float(v) for v in lp[0]] if lp else [0.5, 1.0, 0.75, 1.0]
    return dict(direct=ints[0], ambient=ints[1], sky=ints[2:7], fog_colour=ints[7], fog_end=end,
                fog_start=end * (floats[1] if 0 < floats[1] < 1 else 0.25),
                # LightIntBand 14-17 = ocean close / far, river close / far (lib.scene_water draws them)
                ocean_close=ints[14], ocean_far=ints[15], river_close=ints[16], river_far=ints[17],
                water_alpha=(wa[0], wa[1]), ocean_alpha=(wa[2], wa[3]))


def _lerp(a, b, f):
    if isinstance(a, (int, float)):
        return a + (b - a) * f
    if isinstance(a, tuple):
        return tuple(_lerp(x, y, f) for x, y in zip(a, b))
    if isinstance(a, list):
        return [_lerp(x, y, f) for x, y in zip(a, b)]
    return {k: _lerp(a[k], b[k], f) for k in a}


def zone_light(map_id: int, x: float, y: float, time_hm: str = '12:00') -> dict:
    """The blended clear-weather light at world (x, y) and time 'HH:MM': direct, ambient, sky[5], fog_colour,
    fog_start / fog_end (yd), plus the Light ids used (lights)."""
    hh, mm = (int(v) for v in time_hm.split(':'))
    t = (hh * 60 + mm) * 2 % 2880
    lx, lz = (WORLD - y) * 36, (WORLD - x) * 36
    rows = _q(f"SELECT id, pos_x, pos_y, pos_z, falloff_start, falloff_end, params_clear FROM light WHERE map_id = {map_id}")
    default, local = None, []
    for lid, px, py, pz, fs, fe, pc in rows:
        px, pz, fs, fe = float(px), float(pz), float(fs), float(fe)
        if px == 0 and float(py) == 0 and pz == 0:
            default = (int(lid), int(pc))
            continue
        d = math.hypot(px - lx, pz - lz)
        if d < fe:
            w = 1.0 if d <= fs or fe <= fs else (fe - d) / (fe - fs)
            local.append((w, int(lid), int(pc)))
    if default is None:                      # a map without its own default: the world default light (id 1)
        default = (1, int(_q('SELECT params_clear FROM light WHERE id = 1')[0][0]))
    out = _params(default[1], t)
    used = [default[0]]
    for w, lid, pc in sorted(local):        # weakest first, so the strongest light ends on top
        out = _lerp(out, _params(pc, t), w)
        used.append(lid)
    out['lights'] = used
    out['time'] = time_hm
    out['sun'] = sun_dir(time_hm)
    return out


# --------------------------------------------------------------------------- shader bundle

def _v4(c, w=1.0):
    return f'vec4({c[0]:.4f}, {c[1]:.4f}, {c[2]:.4f}, {w:.4f})'


def constants(L: dict) -> dict:
    """Scene-block field -> GLSL vec4 expression. Fog: the engine's exp fog with no height or sun part, reaching
    ~95 % at the 3.3.5 fog end (density 3 / (end - start)); its own end fade makes it solid at fog_end."""
    amb, fog = L['ambient'], L['fog_colour']
    start, end = L['fog_start'], max(L['fog_end'], L['fog_start'] + 1)
    return {
        'uExteriorAmbientColor': _v4(amb),
        'uExteriorHorizontAmbientColor': _v4(amb),
        'uExteriorGroundAmbientColor': _v4(amb),
        'uExteriorDirectColor': _v4(L['direct']),
        'densityParams': f'vec4({start:.2f}, {end:.2f}, {3.0 / (end - start):.6f}, 0.0)',
        'heightPlane': 'vec4(0.0)',
        'color_and_heightRate': _v4(fog, 0.0),
        'heightDensity_and_endColor': f'vec4(0.0, {fog[0]:.4f}, {fog[1]:.4f}, {fog[2]:.4f})',
        'sunAngle_and_sunColor': f'vec4(1.0, {fog[0]:.4f}, {fog[1]:.4f}, {fog[2]:.4f})',
        'heightColor_and_endFogDistance': _v4(fog, end),
        'sunPercentage': 'vec4(0.0)',
    }


_FIELD = re.compile(r'\b(_\d+)(\.scene\.extLight\.|_scene_extLight_|\.fogData\.|_fogData_)(\w+)\b')
_SKY = re.compile(r'\b_\d+(?:\.|_)skyColor\[')


def sun_dir(time_hm: str) -> tuple[float, float, float]:
    """World direction the sunlight travels (x north, y west, z up): rises in the east at 06:00, south and
    highest (65 deg) at noon, sets in the west at 18:00; at night a low moonlight from the same arc."""
    hh, mm = (int(v) for v in time_hm.split(':'))
    h = hh + mm / 60
    az = math.pi * ((h - 6) % 24) / 12               # 0 east, pi/2 south, pi west
    el = math.radians(65) * math.sin(math.pi * (h - 6) / 12) if 6 <= h <= 18 else 0.0
    el = max(el, math.radians(15))
    s = (-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))   # towards the sun
    return -s[0], -s[1], -s[2]


def _field(m, k, L, terrain=False):
    pfx, sep, name = m[1], m[2], m[3]
    if name == 'uExteriorDirectColorDir':        # view space, like the engine's own: lookAt * world sun dir
        # terrain normals come out with both horizontal axes the other way round from M2/WMO normals (the ADT vertex
        # shader applies lookAt's 3x3 to the file normal, M2s get a proper inverse-transpose). Proved by stills: with
        # one direction, a 12:00 south sun lit north-facing slopes, a 15:00 west sun lit east slopes, while models
        # were right; so ADT shaders get x and y negated
        s = L['sun']
        d = (-s[0], -s[1], s[2]) if terrain else s
        look = f'{pfx}.scene.uLookAtMat' if sep.startswith('.') else f'{pfx}_scene_uLookAtMat'
        return f'({look} * vec4({d[0]:.4f}, {d[1]:.4f}, {d[2]:.4f}, 0.0))'
    return f'({k[name]})' if name in k else m[0]


def patch_shader(src: str, L: dict, name: str = '') -> str:
    """One GLSL file with the scene block's light and fog fields read as constants (declaration lines kept, so the
    engine's uniform setup still finds them), and skyConus' colours from the zone's sky bands."""
    k = constants(L)
    sky = 'const vec4 ZL_SKY[6] = vec4[](' + ', '.join(_v4(c) for c in (L['sky'] + [L['fog_colour']])) + ');'
    out = []
    for line in src.split('\n'):
        if not line.lstrip().startswith('uniform '):
            line = _FIELD.sub(lambda m: _field(m, k, L, 'adtShader' in name or 'adtLod' in name), line)
            line = _SKY.sub('ZL_SKY[', line)
        out.append(line)
    text = '\n'.join(out)
    if 'ZL_SKY[' in text:                    # declare after the version / precision lines
        lines = text.split('\n')
        at = max(i for i, l in enumerate(lines[:6]) if l.startswith(('#version', 'precision'))) + 1
        lines.insert(at, sky)
        text = '\n'.join(lines)
    return text


def patch_bundle(data: bytes, js: str, L: dict, also=None) -> tuple[bytes, str]:
    """(project.data, project.js) with every shader patched; file offsets in project.js's loadPackage() table and
    remote_package_size rewritten (the packager reads files by those offsets). `also(bytes) -> bytes` runs on each
    file first (the terrain UV fix)."""
    import json
    m = re.search(r'loadPackage\((\{"files":.*?\})\)', js)
    meta = json.loads(m[1])
    blob, pos = bytearray(), 0
    for f in meta['files']:
        part = data[f['start']:f['end']]
        if also:
            part = also(part)
        if L is not None:
            part = patch_shader(part.decode('latin1'), L, f['filename']).encode('latin1')
        f['start'], f['end'] = pos, pos + len(part)
        blob += part
        pos += len(part)
    meta['remote_package_size'] = len(blob)
    js = js[:m.start(1)] + json.dumps(meta, separators=(',', ':')) + js[m.end(1):]
    js = re.sub(r'(remote_package_size\s*[:=]\s*)\d+', lambda mm: mm[1] + str(len(blob)), js)
    return bytes(blob), js
