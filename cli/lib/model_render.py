"""ACF-247: model-viewer renders of single models - props (gameobject displays), any M2 path - and labelled sheets.

Each model is drawn by the ACF-216 viewer's pane.html in headless Chromium (lib.rare_render.shoot), using the pane
of the model option that ships (choices/layers.json pick, else the catalog's current option). Every model in
data/v2/catalog.json has a pane. Creature displays go through lib.rare_render.pane_url instead (skins mapped from
the display). Tiles are cropped to the model, so sizes in a sheet are NOT to scale.
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlencode

from lib import rare_render as rr
from lib.display_reach import _q


def model_path(spec: str) -> tuple[str, str]:
    """(label, viewer model path) for 'go:<display id>', 'creature:<display id>' or an M2/MDX path."""
    if spec.startswith('go:'):
        r = _q(f"SELECT id, model_name FROM gameobjectdisplayinfo WHERE id = {int(spec[3:])}", dbc=True)
        if not r:   # _q keeps only rows whose first column is a number: select the id first
            raise LookupError(f'{spec}: no GameObjectDisplayInfo row')
        path = r[0][1]
    else:
        path = spec
    path = path.replace('\\\\', '/').replace('\\', '/').lower()
    if path.endswith('.mdx') or path.endswith('.mdl'):
        path = path[:-4] + '.m2'
    return Path(path).stem, path


def pane_url_for_model(path: str) -> str:
    p = rr._model_pane(path)
    if p is None:
        raise LookupError(f'{path}: no viewer pane - run `zep model viewer` (catalog.json has every stock model)')
    prm = dict(src='v2', model=path, map=p['map'], skins=','.join(map(str, p.get('skins', []))),
               scale=p.get('scale') or 1)
    cam = p.get('camera')
    if cam:
        prm['cam'] = ','.join(str(round(v, 3)) for v in cam['target'] + [cam['dist']])
    if p.get('mesh'):
        prm['mesh'] = ','.join(map(str, p['mesh']))
        if not path.startswith('character/'):   # group 0 of a character body = hair (see rare_render.pane_url)
            prm['g0all'] = '1'
    if p.get('items'):
        prm['items'] = json.dumps(p['items'], separators=(',', ':'))
    return rr.VIEWER_URL + 'pane.html?' + urlencode(prm)


def render(specs: list[tuple[str, str]], outdir: Path, log=print) -> list[dict]:
    """specs = [(label or '', spec)] -> [{label, spec, path, png}] (a tile per model, cropped to the model)."""
    outdir.mkdir(parents=True, exist_ok=True)
    jobs, rows = [], []
    for i, (label, spec) in enumerate(specs):
        if spec.startswith('creature:'):
            url, info = rr.pane_url(int(spec[9:]))
            path, auto = info['model'], f'display {spec[9:]}'
        else:
            auto, path = model_path(spec)
            url = pane_url_for_model(path)
        out = outdir / f'{i:02d}.png'
        jobs.append(dict(url=url, out=out))
        rows.append(dict(label=label or auto, spec=spec, path=path, png=str(out)))
    rr.shoot(jobs, log=log)
    for r in rows:
        rr.crop_to_model(r['png']).save(r['png'])
    return rows


def sheet(rows: list[dict], out: Path, tile=300, cols=5) -> Path:
    """Labelled contact sheet (gold label + model file name under each tile)."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    f = ImageFont.truetype(str(qr.FONT), 20)
    f2 = ImageFont.truetype(str(qr.FONT), 13)
    cols = min(cols, len(rows))
    nrows = (len(rows) + cols - 1) // cols
    im = Image.new('RGB', (cols * tile, nrows * (tile + 46)), (24, 24, 28))
    d = ImageDraw.Draw(im)
    for k, r in enumerate(rows):
        x, y = (k % cols) * tile, (k // cols) * (tile + 46)
        im.paste(Image.open(r['png']).convert('RGB').resize((tile, tile), Image.LANCZOS), (x, y))
        d.text((x + 8, y + tile + 3), r['label'], font=f, fill=(255, 209, 0))
        d.text((x + 8, y + tile + 26), r['path'].split('/')[-1], font=f2, fill=(170, 170, 170))
    im.save(out)
    return out
