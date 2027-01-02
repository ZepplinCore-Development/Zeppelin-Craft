"""Port Cataclysm Light.dbc rows (and any LightParams they need) onto our 3.3.5 DBC as zpak SQL (ACI-553).

Sources (wago.tools CSV exports, already on disk):
  Light positions   Zeppelin-Tools/retail-light/12.1.5.70688/Light.csv  (the same file gen_retail_light.py matches
                    against; Open Azeroth's own ported rows equal these positions to float precision)
  LightParams/Data  Zeppelin-Tools/wago-cata-classic/LightParams.csv, LightData.csv  (Cata-era values)

Conversion (checked against Open Azeroth's 4.3.4 imports of LightParams 832/853/860/862/867):
  Light.dbc         pos_x = (17066.666 - world y) * 36, pos_z = (17066.666 - world x) * 36, pos_y = world z * 36,
                    falloffs * 36; params = LightParamsID_0..4 (clear, clear underwater, storm, storm underwater,
                    death), slots 5-7 = 0.
  LightIntBand      id = (P - 1) * 18 + 1 + band; band order = LightData DirectColor, AmbientColor, SkyTopColor,
                    SkyMiddleColor, SkyBand1Color, SkyBand2Color, SkySmogColor, SkyFogColor, ShadowOpacity, SunColor,
                    CloudSunColor, CloudLayer1AmbientColor, CloudEmissiveColor, CloudLayer2AmbientColor,
                    OceanCloseColor, OceanFarColor, RiverCloseColor, RiverFarColor (all 18 matched 1:1); a negative
                    int is stored as its unsigned 32-bit value (OA stores 4284580535 for -10386761).
  LightFloatBand    id = (P - 1) * 6 + 1 + band; 1 = FogScaler and 3 = CloudDensity match 1:1. 0 = fog end does NOT:
                    Cata Classic re-authored FogEnd (OA/classic ratio 1.1-3.5 per params), so it is scaled by the
                    ratio of a reference params (--fog-end-ref) that has the same classic values. Bands 2, 4, 5
                    (1.0 / 0.95 / 1.0 in every OA import) are copied from the reference params.
  Dropped fog keys  --drop-fog-keys P:T leaves time T out of float bands 0/1 (fog end, fog start) of params P, so the
                    client interpolates across it. ACI-553: 869 (Cata 654 coast) has FogEnd 0 at 12:00 = a solid fog
                    wall on an open map (gen_retail_light.py FOG_KEY_DROP drops the same key from the HD fog).
  Town light        --town-light: one sphere for a whole town whose Cata lights leave gaps between them (dome()).
                    ACI-553: Gilneas City's five 867 lights are 82-121 yd spheres; the base light 832 (clear for the
                    first 48 yd) showed between them, over the canal and in some streets. Lights inside the town with
                    other params (the Cathedral Quarter's 2696 / 2697) paint over the dome: --repoint them.
  Time keys         LightData.Time (0-2880 half-minutes), the same scale as 3.3.5 bands. Up to 16 keys.
"""
import csv
from pathlib import Path

TOOLS = Path('/workspace/project/Zeppelin-Tools')
RETAIL_LIGHT = TOOLS / 'retail-light' / '12.1.5.70688' / 'Light.csv'
CATA = TOOLS / 'wago-cata-classic'

INT_COLS = ['DirectColor', 'AmbientColor', 'SkyTopColor', 'SkyMiddleColor', 'SkyBand1Color', 'SkyBand2Color',
            'SkySmogColor', 'SkyFogColor', 'ShadowOpacity', 'SunColor', 'CloudSunColor', 'CloudLayer1AmbientColor',
            'CloudEmissiveColor', 'CloudLayer2AmbientColor', 'OceanCloseColor', 'OceanFarColor', 'RiverCloseColor',
            'RiverFarColor']
ORIGIN = 17066.666


def parse_ids(spec):
    out = []
    for part in str(spec).split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-')
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def _csv(path):
    with open(path, newline='') as fh:
        return list(csv.DictReader(fh))


def retail_lights(ids, src_map):
    rows = {int(r['ID']): r for r in _csv(RETAIL_LIGHT) if r['ContinentID'] == str(src_map)}
    missing = [i for i in ids if i not in rows]
    if missing:
        raise ValueError('not on map %s in %s: %s' % (src_map, RETAIL_LIGHT, missing))
    return [rows[i] for i in ids]


def light_sql(rows, new_ids, to_map, dx=0.0, dy=0.0):
    out = []
    for r, nid in zip(rows, new_ids):
        x = float(r['GameCoords_0']) + dx
        y = float(r['GameCoords_1']) + dy
        z = float(r['GameCoords_2'])
        p = [int(r['LightParamsID_%d' % i]) for i in range(5)]
        out.append('DELETE FROM `light` WHERE `id` = %d;' % nid)
        out.append('INSERT INTO `light` SET\n  `id` = %d,\n  `map_id` = %d,\n  `pos_x` = %.4f,\n  `pos_y` = %.4f,\n'
                   '  `pos_z` = %.4f,\n  `falloff_start` = %.4f,\n  `falloff_end` = %.4f,\n  `params_clear` = %d,\n'
                   '  `params_clear_underwater` = %d,\n  `params_storm` = %d,\n  `params_storm_underwater` = %d,\n'
                   '  `params_death` = %d,\n  `params_unk_1` = 0,\n  `params_unk_2` = 0,\n  `params_unk_3` = 0;'
                   % (nid, to_map, (ORIGIN - y) * 36, z * 36, (ORIGIN - x) * 36,
                      float(r['GameFalloffStart']) * 36, float(r['GameFalloffEnd']) * 36, *p))
    return out


def cata_light_data(param):
    rows = [r for r in _csv(CATA / 'LightData.csv') if r['LightParamID'] == str(param)]
    rows.sort(key=lambda r: int(r['Time'] or 0))
    if not rows:
        raise ValueError('LightParams %s has no Cata Classic LightData' % param)
    if len(rows) > 16:
        raise ValueError('LightParams %s has %d time keys (max 16)' % (param, len(rows)))
    return rows


def cata_light_params(param):
    for r in _csv(CATA / 'LightParams.csv'):
        if r['ID'] == str(param):
            return r
    raise ValueError('LightParams %s not in Cata Classic LightParams.csv' % param)


def _band(bid, keys):
    times = [t for t, _ in keys] + [0] * (16 - len(keys))
    vals = [v for _, v in keys] + [0] * (16 - len(keys))
    cols = ['`id` = %d' % bid, '`num_entries` = %d' % len(keys)]
    cols += ['`time_value_%d` = %d' % (i + 1, t) for i, t in enumerate(times)]
    return cols, vals


def params_sql(param, ref_float_bands, fog_end_ratio, drop_fog_times=(), linear_far=None):
    """SQL rows for one LightParams (lightparams, lightintband, lightfloatband). ref_float_bands = {band: [(t, v)]}.
    linear_far: convert the fog end/start to the linear-mode equivalent at that far clip (see linear_equivalent)."""
    lp = cata_light_params(param)
    ld = cata_light_data(param)
    out = {'lightparams': [], 'lightintband': [], 'lightfloatband': []}
    out['lightparams'] += [
        'DELETE FROM `lightparams` WHERE `id` = %d;' % param,
        'INSERT INTO `lightparams` SET\n  `id` = %d,\n  `higlight_sky` = %d,\n  `skybox_id` = %d,\n  `cloud_type` = %d,\n'
        '  `glow` = %s,\n  `water_shallow_alpha` = %s,\n  `water_deep_alpha` = %s,\n  `ocean_shallow_alpha` = %s,\n'
        '  `ocean_deep_alpha` = %s;' % (param, int(lp['HighlightSky']), int(lp['LightSkyboxID']), int(lp['CloudTypeID']),
                                         lp['Glow'], lp['WaterShallowAlpha'], lp['WaterDeepAlpha'],
                                         lp['OceanShallowAlpha'], lp['OceanDeepAlpha'])]
    base = (param - 1) * 18 + 1
    out['lightintband'].append('DELETE FROM `lightintband` WHERE `id` BETWEEN %d AND %d;' % (base, base + 17))
    for i, col in enumerate(INT_COLS):
        keys = [(int(r['Time'] or 0), int(float(r[col] or 0)) & 0xFFFFFFFF) for r in ld]
        cols, vals = _band(base + i, keys)
        cols += ['`colour_value_%d` = %d' % (k + 1, v) for k, v in enumerate(vals)]
        out['lightintband'].append('INSERT INTO `lightintband` SET\n  ' + ',\n  '.join(cols) + ';')
    fbase = (param - 1) * 6 + 1
    out['lightfloatband'].append('DELETE FROM `lightfloatband` WHERE `id` BETWEEN %d AND %d;' % (fbase, fbase + 5))
    fog = [r for r in ld if int(r['Time'] or 0) not in drop_fog_times]
    fl = {0: [(int(r['Time'] or 0), float(r['FogEnd'] or 0) * fog_end_ratio) for r in fog],
          1: [(int(r['Time'] or 0), float(r['FogScaler'] or 0)) for r in fog],
          3: [(int(r['Time'] or 0), float(r['CloudDensity'] or 0)) for r in ld]}
    for b in (2, 4, 5):
        fl[b] = ref_float_bands[b]
    if linear_far:
        fl = converted_bands(fl, linear_far)
    for b in range(6):
        cols, vals = _band(fbase + b, fl[b])
        cols += ['`float_value_%d` = %s' % (k + 1, ('%.6f' % v).rstrip('0').rstrip('.') or '0') for k, v in enumerate(vals)]
        out['lightfloatband'].append('INSERT INTO `lightfloatband` SET\n  ' + ',\n  '.join(cols) + ';')
    return out


# =============================================================================
# 3.3.5 distance fog on map 0/1 vs Cata's exponential fog mode (ACI-553)
# =============================================================================
# DayNight::Update forces the LINEAR fog mode (fogMode 0) on every map below 530; maps 530+ (and Cata itself, and
# retail's DayNightLightHolder::fixLightTimedData) use the EXPONENTIAL mode: DayNight::CalcColors turns the light's
# fog end / start into a rate, CalcFogRate(start, end) = (1 - (end - start) / (min(farClip, 700) - 200)) * 5.5 + 1.5
# (1.5 when the span is longer), sets fog end = farClip and clamps a negative start to 0; the vertex shader draws
# f = ((end - z) / (end - start)) ^ rate (1 = unfogged, z = view depth). Cata authored its LightFloatBand fog ends
# for that mode: Gilneas City (867) ends at 61-96 yd, which the exponential mode draws as a haze that is half way
# at ~130 yd, but our map-0 linear mode draws as a solid wall at 61 yd.
# linear_equivalent() gives the linear end (start share kept, >= 0) whose half-fog distance equals the exponential
# mode's at a reference far clip (REF_FAR = the stock 3.3.5 maximum view distance; the exponential mode scales with
# farClip, the linear one does not). Fog ends below 27.78 yd stay linear in both modes and are left as they are.
REF_FAR = 1277.0
EXP_MIN_END = 27.777779            # CalcColors: shorter fog ends keep the linear mode
YD = 36.0                          # LightFloatBand fog end is stored in yards x 36


def exp_mode_rate(start, end, far=REF_FAR):
    rng = min(far, 700.0) - 200.0
    span = end - start
    return (1.0 - span / rng) * 5.5 + 1.5 if span <= rng else 1.5


def linear_equivalent(end_raw, start_mul, far=REF_FAR):
    """(end_raw', start_mul') for the linear mode: same half-fog distance as the exponential mode draws (yards x 36)."""
    end = max(end_raw / YD, 10.0)
    m = max(-1.0, min(1.0, start_mul))
    if end < EXP_MIN_END:
        return end_raw, start_mul
    rate = exp_mode_rate(m * end, end, far)
    s = max(m, 0.0)
    z50 = far - (far - s * far) * 0.5 ** (1.0 / rate)
    return 2.0 * z50 / (1.0 + s) * YD, s


def _sql_values(text):
    """Split one VALUES (...) list into python values (numbers, quoted strings)."""
    out, cur, q = [], '', False
    for ch in text:
        if ch == "'":
            q = not q
            continue
        if ch == ',' and not q:
            out.append(cur.strip())
            cur = ''
            continue
        cur += ch
    out.append(cur.strip())
    return out


def float_band_rows(sql_path, ids):
    """{id: [(time, value)]} for lightfloatband rows INSERTed (column-list form) in an SQL file (the source data,
    e.g. Open Azeroth's [BASE,F-036]_lightfloatband.sql) - read from the file, not the DBC database, so a re-run
    converts the source values and not its own output."""
    import re
    want, out = set(ids), {}
    for m in re.finditer(r'INSERT INTO `lightfloatband` \(([^)]*)\) VALUES \((.*?)\);', Path(sql_path).read_text()):
        cols = [c.strip(' `') for c in m.group(1).split(',')]
        row = dict(zip(cols, _sql_values(m.group(2))))
        rid = int(row['id'])
        if rid in want:
            n = int(row['num_entries'])
            out[rid] = [(int(row['time_value_%d' % (i + 1)]), float(row['float_value_%d' % (i + 1)])) for i in range(n)]
    missing = want - set(out)
    if missing:
        raise ValueError('%s has no lightfloatband rows %s' % (sql_path, sorted(missing)))
    return out


def _fmt(v):
    return ('%.6f' % v).rstrip('0').rstrip('.') or '0'


def fog_mode_updates(params, source_sql, far=REF_FAR):
    """One UPDATE per float band 0 (fog end) and 1 (fog start share) of each stock LightParams: the linear
    equivalent of Cata's exponential fog (see above). Returns (sql lines, report lines)."""
    ids = [((p - 1) * 6 + 1, (p - 1) * 6 + 2) for p in params]
    src = float_band_rows(source_sql, [i for pair in ids for i in pair])
    sql, rep = [], []
    for p, (b0, b1) in zip(params, ids):
        ends, starts = src[b0], src[b1]
        if [t for t, _ in ends] != [t for t, _ in starts]:
            raise ValueError('LightParams %d: fog end and start bands have different time keys' % p)
        new = [linear_equivalent(e, s, far) for (_, e), (_, s) in zip(ends, starts)]
        for bid, k, old in ((b0, 0, ends), (b1, 1, starts)):
            cols = ['`float_value_%d` = %s' % (i + 1, _fmt(v[k])) for i, v in enumerate(new)
                    if _fmt(v[k]) != _fmt(old[i][1])]
            if cols:                               # only the values that change (an unchanged start share: none)
                sql.append('UPDATE `lightfloatband` SET ' + ', '.join(cols) + ' WHERE `id` = %d;' % bid)
        for (t, e), (_, s), (ne, ns) in zip(ends, starts, new):
            rep.append('  params %d t %4d: fog end %6.1f yd start %+.3f (linear wall) -> %6.1f yd start %.3f '
                       '(exp mode rate %.2f)' % (p, t, e / YD, s, ne / YD, ns,
                                                 exp_mode_rate(max(-1, min(1, s)) * e / YD, e / YD, far)))
    return sql, rep


def converted_bands(bands, far=REF_FAR):
    """Apply linear_equivalent to a {band: [(t, v)]} float band set (bands 0 and 1 share their time keys)."""
    out = dict(bands)
    new = [linear_equivalent(e, s, far) for (_, e), (_, s) in zip(bands[0], bands[1])]
    out[0] = [(t, e) for (t, _), (e, _) in zip(bands[0], new)]
    out[1] = [(t, s) for (t, _), (_, s) in zip(bands[1], new)]
    return out


# =============================================================================
# Cata ZoneLight -> 3.3.5 Light.dbc spheres (ACI-553)
# =============================================================================
# Cata assigns a zone's base light with ZoneLight (a 2D polygon, Zmin/Zmax, at every height) and blends the small
# Light.dbc spheres over it. Gilneas = ZoneLight 157 "Glineas Main" -> Light 1866 (our 2692, params 832, a 12 yd
# sphere 300 yd up that only works through the zone light). 3.3.5 has zone lights too (World.cpp s_zones), but only
# a hard-coded Northrend list, so on our map 0 everything outside the small Gilneas spheres - the countryside edges
# and anything 100+ yd up (the bat ride) - falls back to map 0's global light 1 (Elwynn-style params 12).
# zone_cover() approximates the polygon with Light.dbc spheres carrying the zone light's params:
#   - the 3.3.5 client (DoAreaLights) and the HD fog (HdVulkanFog LightFog) blend area lights FARTHEST FIRST, so the
#     nearest centre wins. A zone sphere centred on the ground would paint over the zone's own small lights wherever
#     its centre is nearer the player than theirs. So every sphere is centred HIGH above the surface, H = the largest
#     point-light falloff end + the top coverage height + 50 yd (Gilneas: 932 + 300 + 50): its centre is then always
#     farther away than any point light the player is inside, so it is blended first, under them - as Cata blends
#     its zone light first.
#   - reach at the surface: falloff end = depth inside the polygon + 50 yd, falloff start 100 yd shorter (Cata's zone
#     light fades from 50 yd inside to 50 yd outside the polygon). Being centred above, the reach GROWS with height
#     (Gilneas: up to ~370 yd past the edge at 100 yd up): a sphere is not a prism.
#   - greedy cover of sample points (60 yd grid inside the polygon, 50+ yd deep, at surface + 0 / half / full height)
#     by falloff START, from candidate centres on a 100 yd grid; verify with zone_check() (blend_weights).
ZONE_FADE = 50.0
ZONE_REGIONAL = 1000.0              # falloff end of another zone's base light (not ordered under the spheres)


def zone_polygon(zone_id):
    zl = [r for r in _csv(CATA / 'ZoneLight.csv') if r['ID'] == str(zone_id)]
    if not zl:
        raise ValueError('ZoneLight %s not in Cata Classic ZoneLight.csv' % zone_id)
    pts = sorted((int(r['PointOrder']), float(r['Pos_0']), float(r['Pos_1']))
                 for r in _csv(CATA / 'ZoneLightPoint.csv') if r['ZoneLightID'] == str(zone_id))
    light = [r for r in _csv(CATA / 'Light.csv') if r['ID'] == zl[0]['LightID']]
    if not light:
        raise ValueError('ZoneLight %s: Light %s not in Cata Classic Light.csv' % (zone_id, zl[0]['LightID']))
    return zl[0], light[0], [(x, y) for _, x, y in pts]


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5


def poly_depth(poly, x, y):
    """Signed distance to the polygon edge: > 0 inside, < 0 outside."""
    inside = False
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    d = min(_seg_dist(x, y, *poly[i], *poly[(i + 1) % n]) for i in range(n))
    return d if inside else -d


def zone_samples(poly, surface, height, step=60.0):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    out = []
    x = min(xs)
    while x <= max(xs):
        y = min(ys)
        while y <= max(ys):
            if poly_depth(poly, x, y) >= ZONE_FADE:
                g = surface(x, y)
                out += [(x, y, g + v) for v in (0.0, height / 2, height)]
            y += step
        x += step
    return out


def zone_cover(poly, surface, point_lights, height=300.0, grid=100.0, rmax=1500.0):
    """(spheres [(x, y, z, falloff_start, falloff_end)], centre height H, samples, uncovered samples).
    surface(x, y) -> floor height (ground, or 0 over the sea); point_lights = [(id, x, y, z, fs, fe)] in the zone."""
    H = max([p[5] for p in point_lights] + [0.0]) + height + ZONE_FADE
    samples = zone_samples(poly, surface, height)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    cands = []
    x = min(xs)
    while x <= max(xs):
        y = min(ys)
        while y <= max(ys):
            r0 = min(poly_depth(poly, x, y) + ZONE_FADE, rmax)
            if r0 > 100.0:
                cands.append((x, y, surface(x, y) + H, ((r0 - 100.0) ** 2 + H * H) ** 0.5, (r0 * r0 + H * H) ** 0.5))
            y += grid
        x += grid
    cover = [{i for i, (sx, sy, sz) in enumerate(samples) if (sx - cx) ** 2 + (sy - cy) ** 2 + (sz - cz) ** 2 <= fs * fs}
             for cx, cy, cz, fs, fe in cands]
    left, chosen = set(range(len(samples))), []
    while left:
        best = max(range(len(cands)), key=lambda k: len(cover[k] & left))
        gain = cover[best] & left
        if len(gain) < 3:                          # a few stray samples are not worth a light each
            break
        chosen.append(cands[best])
        left -= gain
    return chosen, H, samples, left


def zone_check(samples, surface, point_lights, zone_lights):
    """Simulated blend at the samples: per height above the surface the mean weight still on the default light 1,
    point-light weights the zone spheres reduce (> 2 %), and the most lights in range at one point."""
    by_v, reduced, most = {}, [], 0
    for sx, sy, sz in samples:
        v = round(sz - surface(sx, sy))
        base = blend_weights(point_lights, sx, sy, sz)
        new = blend_weights(point_lights + zone_lights, sx, sy, sz)
        most = max(most, len(new) - 1)
        st = by_v.setdefault(v, [0, 0.0, 0])
        st[0] += 1
        st[1] += new.get(1, 0.0)
        st[2] += new.get(1, 0.0) > 0.01
        for k, w in base.items():
            if k != 1 and w > 0.05 and new.get(k, 0.0) < w - 0.02:
                reduced.append((k, sx, sy, v, w, new.get(k, 0.0)))
    return by_v, reduced, most


def blend_weights(lights, px, py, pz, default=1):
    """The 3.3.5 DoAreaLights / HD LightFog blend at a point: {light id: weight} (default light first, then the area
    lights in range farthest first, ties on one position: larger falloff start first). lights = [(id, x, y, z, fs, fe)]."""
    near = []
    for lid, x, y, z, fs, fe in lights:
        d = ((px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2) ** 0.5
        if d < fe:
            w = 1.0 if d <= fs else max(0.0, 1.0 - (d - fs) / (fe - fs))
            near.append((round(d, 3), -fs, lid, w))
    near.sort(key=lambda n: (-n[0], n[1]))
    out = {default: 1.0}
    for _, _, lid, w in near:
        out = {k: v * (1.0 - w) for k, v in out.items()}
        out[lid] = out.get(lid, 0.0) + w
    return out


def zone_light_sql(spheres, ids, to_map, params):
    out = []
    for (x, y, z, fs, fe), nid in zip(spheres, ids):
        out.append('DELETE FROM `light` WHERE `id` = %d;' % nid)
        out.append('INSERT INTO `light` SET\n  `id` = %d,\n  `map_id` = %d,\n  `pos_x` = %.4f,\n  `pos_y` = %.4f,\n'
                   '  `pos_z` = %.4f,\n  `falloff_start` = %.4f,\n  `falloff_end` = %.4f,\n  `params_clear` = %d,\n'
                   '  `params_clear_underwater` = %d,\n  `params_storm` = %d,\n  `params_storm_underwater` = %d,\n'
                   '  `params_death` = %d,\n  `params_unk_1` = 0,\n  `params_unk_2` = 0,\n  `params_unk_3` = 0;'
                   % (nid, to_map, (ORIGIN - y) * 36, z * 36, (ORIGIN - x) * 36, fs * 36, fe * 36, *params))
    return out


DOME_DEPTH = 400.0      # yd below the ground: behind every small light (drawn under them), before the zone spheres


def dome(x, y, ground, full, fade, depth=DOME_DEPTH):
    """One Light sphere that covers a whole town evenly: (x, y, z, falloff start, falloff end).

    full / fade = horizontal reach on the ground (yd) of weight 1 and weight 0. The centre lies `depth` under the
    ground, so the lights with their centre in the town are nearer and still blend over it, and the reach shrinks with
    height (a centre ON the ground would reach `full` yd up as well)."""
    return (x, y, ground - depth, (full ** 2 + depth ** 2) ** 0.5, (fade ** 2 + depth ** 2) ** 0.5)
