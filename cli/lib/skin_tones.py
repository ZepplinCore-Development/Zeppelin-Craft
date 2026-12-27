"""New plain skin tones and sub-race copies of existing ones (ACI-457, human).

A sub-race follows from the skin colour, so a tone two sub-races offer needs a colour number in each. Three recipes:
  copy   the same textures under a new number (a plain tone for a sub-race whose paint is a layer)
  blend  halfway between two colours of the same art (fills a gap in a race's range)
  move   one colour moved to a target body tone (median CIE Lab of the body above the feet and face)
`move` touches skin only: the race's lightest and darkest stock colours are the same art, and what does not change between
them is no skin (teeth, mouth, eye, underwear cloth). The painted eyeball always stays the base colour's.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from lib.clean_skin import FOLDERS, lab, rgb_of

# (race, sex) -> [(new colour, recipe, sub-race, note)]. Rows: ids from ID_BASE, ID_SPAN per colour in table order.
# Append only: never renumber or reorder a shipped colour. markings_regroup.py skips this id range when it numbers colours.
ID_BASE, ID_END, ID_SPAN = 115000, 117999, 40
SLOTS = 30                                         # colours per race and sex the id range has room for
TONES = {
    (1, 0): [(28, ('move', 0, (68.5, 8.0, 22.5)), 'Human', 'porcelain'),
             (29, ('move', 3, (53.5, 9.5, 29.0)), 'Human', 'olive'),
             (30, ('blend', 8, 9), 'Human', 'brown between 8 and 9'),
             (31, ('move', 15, (12.5, 9.5, 8.0)), 'Human', 'deep brown, towards retail\'s darkest human skin'),
             (32, ('blend', 26, 27), 'Cultist', 'ashen violet between 26 and 27')]
            + [(33 + n, ('copy', c), 'Cultist', f'plain tone {c}') for n, c in enumerate(range(10))],
    (1, 1): [(34, ('move', 0, (68.3, 8.7, 19.9)), 'Human', "rosy fair, the tone of NPC colour 10"),
             (35, ('move', 6, (58.6, 11.5, 30.5)), 'Human', 'olive'),
             (36, ('move', 7, (50.0, 14.0, 24.5)), 'Human', 'cool brown'),
             (37, ('move', 15, (18.0, 12.0, 11.0)), 'Human', 'deep brown, towards retail\'s darkest human skin'),
             (38, ('blend', 26, 27), 'Cultist', 'ashen violet between 26 and 27')]
            # 0, 5, 7, 9 are Cultist's 30 / 31, 28, 32 / 33 and 29 already
            + [(39 + n, ('copy', c), 'Cultist', f'plain tone {c}') for n, c in enumerate((1, 2, 3, 4, 6, 8))],
}
RANGE = {1: (0, 9)}                                # race -> its lightest and darkest stock colour (same art)
SQL = '[I-457]_charsections_human_tones.sql'


def body_tone(rgb):
    """Median Lab of a 512 atlas above the feet and the face box."""
    return np.median(lab(np.asarray(rgb, np.float32)[:300].reshape(-1, 3)), axis=0)


def move(rgb, old, new):
    """rgb from body tone old to new. Lightness scales, so shadows stay shadows; the hue shift fades with it."""
    src = lab(rgb)
    out = src.copy()
    out[..., 0] = src[..., 0] * new[0] / old[0]
    high = out[..., 0] > 88                            # a lightened highlight must not clip to a white patch
    out[..., 0] = np.where(high, 88 + 11 * np.tanh((out[..., 0] - 88) / 11), out[..., 0])
    fade = np.clip(src[..., 0] / old[0], 0, 1)
    for k in (1, 2):
        out[..., k] += (new[k] - old[k]) * fade
    return rgb_of(out)


def skin_weight(light, dark):
    """0 where the lightest and darkest stock colour agree (cloth, teeth, eye), 1 on skin."""
    d = np.linalg.norm(lab(light) - lab(dark), axis=2)
    return ndimage.gaussian_filter(np.clip((ndimage.median_filter(d, 3) - 5) / 10, 0, 1), 0.7)[..., None]


def _build(job):
    """One colour's textures: [(name, RGBA array)]. Runs in a worker process."""
    from lib.wardrobe.blp import read_blp
    recipe, tasks, tone, eye = job

    def load(f, size=None):
        im = read_blp(f).convert('RGBA')
        return np.asarray(im if size in (None, im.size) else im.resize(size, Image.LANCZOS)).astype(np.float32)

    out = []
    for name, kind, files in tasks:
        a = load(files[0])
        size = (a.shape[1], a.shape[0])
        if recipe[0] == 'blend':
            rgb = (a[..., :3] + load(files[1], size)[..., :3]) / 2
        else:
            w = skin_weight(load(files[1], size)[..., :3], load(files[2], size)[..., :3])
            if kind == 'extra':                        # the eyeball under the head: its white differs a little per colour
                c = lab(load(files[1], size)[..., :3])
                yy = np.arange(size[1])[:, None] > 0.7 * size[1]
                w = w * (1 - ndimage.gaussian_filter((yy & (np.hypot(c[..., 1], c[..., 2]) < 14)).astype(np.float32), 1))[..., None]
            rgb = a[..., :3] + w * (move(a[..., :3], *tone) - a[..., :3])
        if kind in ('upper', 'lower'):
            y0, h = (0, 64) if kind == 'upper' else (64, 128)
            k = Image.fromarray((ndimage.binary_dilation(eye, iterations=2)[y0:y0 + h] * 255).astype(np.uint8))
            k = np.asarray(k.resize(size, Image.BILINEAR)).astype(np.float32)[..., None] / 255
            rgb = rgb + k * (a[..., :3] - rgb)
        out.append((name, np.dstack([rgb, a[..., 3]]).round().clip(0, 255).astype(np.uint8)))
    return out


def run(craft: Path, query, resolver, write_blp, eye_island, write=False, workers=4):
    """Build every TONES entry. Returns (report lines, {texture name: image}); writes textures and SQL when write."""
    from lib.wardrobe.blp import read_blp
    zpak = craft / 'zpaks' / 'zep-skin-expansion'
    src, parsed = zpak / 'mpq' / 'source-assets', zpak / 'mpq' / 'parsed-assets'
    sql = ['-- New plain skin tones and sub-race copies. GENERATED by `zep build skin-tones --write` '
           '(cli/lib/skin_tones.py).', '-- Do not edit, re-run the command.',
           f'DELETE FROM charsections WHERE id BETWEEN {ID_BASE} AND {ID_END};']
    report, jobs = [], []

    def find(p):
        f = resolver.find(p)
        if not f:
            raise FileNotFoundError(p)
        return f

    for slot, ((race, sex), tones) in enumerate(sorted(TONES.items())):
        if len(tones) > SLOTS or ID_BASE + (slot + 1) * SLOTS * ID_SPAN - 1 > ID_END:
            raise SystemExit('the colours overflow the id range')
        sx = ('Male', 'Female')[sex]
        rows = {}
        for r in query(f'SELECT id, color_index, base_section, type, flags, texture_1, texture_2 FROM charsections WHERE '
                       f'race = {race} AND gender = {sex} AND base_section IN (0, 1, 4) '
                       f'AND id NOT BETWEEN {ID_BASE} AND {ID_END} ORDER BY id'):       # highest id wins (ACF-225)
            r = {k: v.replace('\\\\', '\\') if isinstance(v, str) else v for k, v in r.items()}
            rows.setdefault(int(r['color_index']), {})[int(r['base_section']), int(r['type'])] = r
        light, dark = RANGE[race]
        for n, (new, recipe, subrace, note) in enumerate(tones):
            if new in rows:
                raise SystemExit(f'{FOLDERS[race]} {sx} colour {new} is taken')
            base = rows[recipe[1]]
            if len(base) > ID_SPAN:
                raise SystemExit(f'{len(base)} rows, only {ID_SPAN} ids')
            first = ID_BASE + (slot * SLOTS + n) * ID_SPAN
            tasks, names = [], {}

            def texture(key, col, kind):
                path = base[key][col] or ''
                if not path or recipe[0] == 'copy':
                    return path
                if path not in names:
                    folder, file = path.rsplit('\\', 1)
                    extra = '_Extra' if file.lower().endswith('_extra.blp') else ''
                    stem = file[:-4 - len(extra)].rsplit('_', 1)[0]
                    names[path] = f'{folder}\\{stem}_zt{new:02d}{extra}.blp'
                    if list(names.values()).count(names[path]) > 1:
                        raise SystemExit(f'{path}: two textures would share the name {names[path]}')
                    others = [recipe[2]] if recipe[0] == 'blend' else [light, dark]
                    tasks.append((names[path], kind, [find(path)] + [find(rows[c][key][col]) for c in others]))
                return names[path]

            sql += ['', f'-- {FOLDERS[race]} {sx} colour {new}, {subrace}: {note}']
            for i, ((section, typ), r) in enumerate(sorted(base.items())):
                kinds = {0: ('body', 'extra'), 1: ('lower', 'upper'), 4: ('cloth', 'cloth')}[section]
                t1, t2 = (texture((section, typ), c, k).replace('\\', '\\\\')
                          for c, k in zip(('texture_1', 'texture_2'), kinds))
                sql.append('INSERT INTO charsections (id, race, gender, base_section, texture_1, texture_2, texture_3, '
                           f"flags, type, color_index) VALUES ({first + i}, {race}, {sex}, {section}, '{t1}', '{t2}', '', "
                           f"{r['flags']}, {typ}, {new});")
            tone = None
            if recipe[0] == 'move':
                tone = (body_tone(read_blp(find(base[0, 0]['texture_1'])).convert('RGB').resize((512, 512))), recipe[2])
            if tasks:
                jobs.append((recipe, tasks, tone, eye_island(race, sex)))
            report.append(f'{FOLDERS[race]} {sx} {new} ({subrace}, {note}): {len(base)} rows, {len(tasks)} textures')
    images = {}
    with ProcessPoolExecutor(workers) as pool:
        for built in pool.map(_build, jobs):
            images.update((name, Image.fromarray(a, 'RGBA')) for name, a in built)
    if write:
        for name, im in images.items():
            rel = name.replace('\\', '/')
            write_blp(src / rel, im)
            dst = parsed / rel.upper()
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes((src / rel).read_bytes())
        (zpak / 'dbc' / SQL).write_text('\n'.join(sql) + '\n')
    return report, images
