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


def params_sql(param, ref_float_bands, fog_end_ratio, drop_fog_times=()):
    """SQL rows for one LightParams (lightparams, lightintband, lightfloatband). ref_float_bands = {band: [(t, v)]}."""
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
    for b in range(6):
        cols, vals = _band(fbase + b, fl[b])
        cols += ['`float_value_%d` = %s' % (k + 1, ('%.6f' % v).rstrip('0').rstrip('.') or '0') for k, v in enumerate(vals)]
        out['lightfloatband'].append('INSERT INTO `lightfloatband` SET\n  ' + ',\n  '.join(cols) + ';')
    return out
