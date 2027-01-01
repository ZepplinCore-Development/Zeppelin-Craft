"""F-216 curate from the LAYERED choices (choices/layers.json): mesh -> texture -> bake.

  files  base = today's winners of the pure HD packs (PATCH-Q); then
         - every mesh asset ships its picked option (explicit, migrated, or today's winner)
         - every texture with options ships its pick (explicit, else largest compatible)
         - every character display ships the largest COMPATIBLE NPC bake among the
           sources' own CreatureDisplayInfoExtra rows, and that row's look/texture
         - a Retail mesh ships its converted files; its displays wear the retail skins,
           placed beside the model as retail_<fdid>.blp
  dbc    rows those picks depend on, emitted stock -> curated (lib/hd_curate_dbc.py):
         the picked bake's CDX row, the picked character mesh's race tables
         (hair/facial geosets, CharSections), retail display skins (CDI)
"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib import asset_index as ai
from lib import curate_known as ck
from lib import hd_curate as hc
from lib import hd_curate_dbc as hd
from lib import model_sources as ms
from lib.viewer_v2 import Picks

RACE_DIRS = {'human': 1, 'orc': 2, 'dwarf': 3, 'nightelf': 4, 'scourge': 5, 'tauren': 6, 'gnome': 7,
             'troll': 8, 'goblin': 9, 'bloodelf': 10, 'draenei': 11}



class _Tracked(dict):
    """A dict that remembers WHY a key was written: while `by` is set, every write (or request, setdefault) of a key
    notes it in `why`. curate ships a change to what is live only for a key something asked for (ACI-395)."""
    def __init__(self):
        super().__init__()
        self.by: Optional[str] = None
        self.why: Dict = {}

    def __setitem__(self, k, v):
        if self.by:
            self.why[k] = self.by
        super().__setitem__(k, v)

    def setdefault(self, k, v=None):
        if k not in self or (self.by and self[k] == v):
            self[k] = v
        return self[k]

    def drop_unasked(self) -> int:
        out = [k for k in self if k not in self.why]
        for k in out:
            del self[k]
        return len(out)


def _traced_rows(log) -> '_Tracked':
    """The wanted-rows dict. ZEP_CURATE_TRACE=10918,1454 logs every write of those displays' rows with the
    line that made it (I-478: which stage gave a display its skin names)."""
    import os
    ids = {int(x) for x in os.environ.get('ZEP_CURATE_TRACE', '').replace(' ', '').split(',') if x.isdigit()}
    if not ids:
        return _Tracked()
    import sys

    class Traced(_Tracked):
        def __setitem__(self, k, v):
            if k[0] == 'creaturedisplayinfo' and k[1][0] in ids:
                f = sys._getframe(1)
                log(f"  trace {k[1][0]}: {f.f_code.co_name}:{f.f_lineno} model {(v or {}).get('model_id')} skins "
                    f"{[(v or {}).get(f'texture_variation_{i}') for i in (1, 2, 3)]}")
            super().__setitem__(k, v)
    return Traced()


def _display_option(srcs: dict, did: int, name: str):
    """F-220: (zpak, CreatureDisplayInfoExtra row) of display did's option `name` (lib/wardrobe builder)."""
    import json as _json
    for zp in srcs:
        f = Path('/workspace/project/Zeppelin-Craft/zpaks') / zp / 'display_options.json'
        if f.exists():
            o = (_json.loads(f.read_text()).get(str(did)) or {}).get('options') or {}
            if name in o:
                return zp, o[name]
    return None

def _race_of(path: str) -> Optional[Tuple[int, int]]:
    """character/<race>/<male|female>/... -> (race id, gender)."""
    parts = path.split('/')
    if len(parts) < 4 or parts[0] != 'character':
        return None
    race = RACE_DIRS.get(parts[1])
    gender = {'male': 0, 'female': 1}.get(parts[2])
    return (race, gender) if race and gender is not None else None


_WMO_GROUP = re.compile(r'_\d{3}\.wmo$')


def _wmo_motx(f: Path) -> List[str]:
    """Texture names in a WMO root's MOTX chunk ([] if the file has none or is unreadable)."""
    try:
        b = f.read_bytes()
    except OSError:
        return []
    i = 12  # MVER chunk
    while i + 8 <= len(b):
        tag, n = b[i:i + 4], int.from_bytes(b[i + 4:i + 8], 'little')
        if tag == b'XTOM':
            return [x.decode('latin1') for x in b[i + 8:i + 8 + n].split(b'\0') if x.strip(b'\0 ')]
        i += 8 + n
    return []


def _same_ship(p: str, entry: 'hc.Entry', f: Path, sha1) -> bool:
    """Is f what `entry` (live_manifest) ships at p? But for the area ids sync_parsed stamps into a WMO after copying
    it (ACI-567). sha1 = the index's cached hasher: 90,000 pairs are compared, reading them all took minutes."""
    live = entry.file
    if live.stat().st_size == f.stat().st_size and (sha1(f) == entry.sha or hc._same(live, f)):
        return True
    if not p.endswith('.wmo') or live.stat().st_size != f.stat().st_size:
        return False
    a, b = bytearray(live.read_bytes()), bytearray(f.read_bytes())
    at = {b'DHOM': 20 + 32, b'PGOM': 20 + 56}.get(bytes(b[12:16]))     # MOHD wmoID / MOGP groupID
    if at is None:
        return False
    a[at:at + 4] = b[at:at + 4]
    return a == b


def _model_part(p: str) -> str:
    """The model a file belongs to: x00.skin / x0060-00.anim / x_001.wmo -> x.m2 / x.wmo; anything else itself."""
    if p.endswith('.skin'):
        return p[:-7] + '.m2'
    if p.endswith('.anim'):
        return p[:-12] + '.m2'
    return _WMO_GROUP.sub('.wmo', p)


def resolve(result: dict, ix: ai.AssetIndex, choices: dict, zpaks: List[dict], layers: hd.Layers,
            log=print, live: Optional[Dict[str, 'hc.Entry']] = None) -> dict:
    """live (hd_curate.live_manifest, ACI-395): what PATCH-Q ships today, the starting point. A file or a row then
    changes only when an explicit pick, a display edit or a recorded fix asks for it, or when a model whose file
    changed needs it (textures, bakes, spawned models). New packs, a fresh index and "largest texture wins" no
    longer touch anything nobody picked. Without live (first build) the enabled packs' winners are the base."""
    live = live or {}
    picks = Picks(ix, result, choices, live or None)
    srcs = {s.name: s for s in ix.sources}
    win = hc.winners(zpaks)
    base = hc.base_manifest(win)
    rest = hc.winners_excluding(zpaks, hc.COMMUNITY)
    want: Dict[str, Optional[Path]] = _Tracked()
    wanted_rows: Dict[Tuple[str, tuple], Optional[dict]] = _traced_rows(log)
    report = {'meshes': 0, 'retail_meshes': 0, 'textures': 0, 'textures_unresolved': [], 'bakes': 0,
              'bakes_changed': 0, 'bake_no_compatible': [], 'known': {'textures': 0, 'bakes': 0, 'fixes': 0}}
    known = ck.load(layers.root / 'zpaks' / hc.CURATED_ZPAK)      # leftovers sorted as harmless (ACT-216)
    layers.apply_row_fixes({s.name: s.assets for s in ix.sources})
    base_state = layers.live if live else (lambda t_: layers.state(t_, 'base'))   # the rows nobody asks to change

    def _asked(reason_: Optional[str]) -> None:
        want.by = wanted_rows.by = reason_

    # ---- layer 1: meshes ------------------------------------------------------------
    chosen_mesh: Dict[str, ai.Option] = {}
    for p, a in ix.meshes.items():
        if len(a.options) < 2:
            continue
        o = picks.mesh(p)
        if o is None:
            continue
        chosen_mesh[p] = o
        _asked('mesh pick' if picks.picked(p) else None)
        for x in a.options:
            for k in x.files:
                want.setdefault(k, None)                  # paths only another option has: drop
        for k, f in o.files.items():
            want[k] = f
        report['meshes'] += 1
        if 'retail' in o.sources:
            report['retail_meshes'] += 1
    _asked(None)
    # A character mesh pick may name a "look_option": the option whose race tables (CharSections, hair / facial
    # geosets), skins and NPC bakes ship with it, when that is not the picked file's own pack (I-476: human female, orc and
    # goblin male ship one pack's model with patch-hd-everything's tables; naming the shipped file alone would have
    # re-chosen 1,200 NPC bakes and dropped goblin CharSections rows). A new pick in the picker clears it.
    look: Dict[str, ai.Option] = {}
    for p, c in (choices.get('mesh') or {}).items():
        if c.get('look_option') and p in chosen_mesh:
            lo = next((x for x in ix.meshes[p].options if x.key == c['look_option']), None)
            if lo is None:
                report.setdefault('look_option_missing', []).append(p)
                log(f'  look_option of {p} no longer exists: its tables and bakes follow the picked model')
            else:
                look[p] = lo

    # ---- layer 2: textures ------------------------------------------------------------
    for t, a in ix.textures.items():
        if len(a.options) < 2 or (live and t not in picks.tex_choice):
            continue                                   # what ships stays; a moved model's textures are chosen at "settle"
        o, why = picks.texture(t, look)
        if o is None:
            report['textures_unresolved'].append(t)
            continue
        _asked('texture pick' if o.key == picks.tex_choice.get(t) else None)
        want[t] = o.files[t]
        report['textures'] += 1
    _asked(None)

    # ---- NPC bakes: per character display, the largest compatible bake ----------------
    cdi_eff, cmd_eff = result['effective_dbc']
    bakes_of: Dict[str, List[tuple]] = {}      # character mesh -> its (bake row key, bake file)
    char_sources = ['stock'] + [s.name for s in ix.sources if s.cdx]
    for did, row in cdi_eff.items():
        ext = int(row.get('extended_display_info_id') or 0)
        mrow = cmd_eff.get(int(row.get('model_id') or 0))
        if not ext or not mrow:
            continue
        mesh = ms.norm(str(mrow.get('model_path') or ''))
        if not mesh.startswith('character/'):
            continue
        mo = look.get(mesh) or chosen_mesh.get(mesh) or picks.mesh(mesh)
        # the picker's choice of bake: a Displays-page pick 'bake:<source>' (character displays), or an edit's
        explicit = ((choices.get('custom') or {}).get(str(did)) or {}).get('bake')
        dpk = str(((choices.get('display') or {}).get(str(did)) or {}).get('option') or '')
        if dpk.startswith('bake:'):
            explicit = dpk[5:]
        if dpk.startswith('opt:'):
            # F-220: another LOOK of this display (<zpak>/display_options.json): its row and its bake
            hit = _display_option(srcs, did, dpk[4:])
            if hit is not None:
                zp, x = hit
                bp = 'textures/bakednpctextures/' + str(x['texture']).lower()
                f = srcs[zp].assets.get(bp)
                if f is not None:
                    _asked('display option')
                    want[bp] = f
                    wanted_rows[('creaturedisplayinfoextra', (ext,))] = dict(x, id=ext)
                    _asked(None)
                    report['bakes'] += 1
                    report.setdefault('display_options', []).append(f'{did}: {dpk[4:]}')
                    continue
            report.setdefault('display_option_missing', []).append(f'{did}: {dpk[4:]}')
        cands = []
        for src in char_sources:
            cdx = result['stock_char_dbc'][0] if src == 'stock' else srcs[src].cdx
            x = cdx.get(ext)
            if not x or not x.get('texture'):
                continue
            bp = 'textures/bakednpctextures/' + str(x['texture']).lower()
            f = (ix.stock if src == 'stock' else srcs[src].assets).get(bp)
            if f is None:
                continue
            topt = ai.Option('b', [src], {bp: f}, f.stat().st_size)
            if mo is not None and not ix.compatible(bp, topt, mesh, mo):
                continue
            cands.append((f.stat().st_size, src, bp, f))
        if not cands:
            report['bake_no_compatible'].append(did)
            continue
        if explicit:
            cands = [c for c in cands if c[1] == explicit] or cands
        size, src, bp, f = max(cands)
        _asked('bake pick' if explicit and src == explicit else None)
        want[bp] = f
        row_src = layers.state('creaturedisplayinfoextra', src).get((ext,))
        # a row one of our enabled zpaks ships in its own dbc/ is not written a second time (zep-npc-wardrobe's bakes)
        if row_src is not None and (explicit or src == 'stock' or srcs[src].kind == 'library' or not srcs[src].enabled):
            wanted_rows[('creaturedisplayinfoextra', (ext,))] = row_src
        _asked(None)
        bakes_of.setdefault(mesh, []).append((('creaturedisplayinfoextra', (ext,)), bp))
        report['bakes'] += 1
        cur_x = result['effective_char_dbc'][0].get(ext) or {}
        if str(cur_x.get('texture') or '').lower() != str(row_src.get('texture') if row_src else '').lower():
            report['bakes_changed'] += 1

    # ---- race tables follow the picked character mesh ----------------------------------
    for mesh, o in chosen_mesh.items():
        rg = _race_of(mesh)
        if not rg:
            continue
        _asked('mesh pick' if picks.picked(mesh) else None)
        o = look.get(mesh, o)
        src = next((s for s in o.sources if s != 'stock'), 'stock')
        for t in ('characterfacialhairstyles', 'charhairgeosets', 'charsections'):
            st = layers.state(t, src)
            keys = {k for k, r in st.items() if (r.get('race'), r.get('gender')) == rg}
            keys |= {k for k, r in layers.state(t, 'base').items() if (r.get('race'), r.get('gender')) == rg}
            for k in keys:
                wanted_rows[(t, k)] = st.get(k)

    _asked(None)
    # ---- displays wear the skins of their mesh option's own source ----------------------
    # Packs rename skins in their display rows (697 displays) to textures painted for their
    # mesh; with another option picked, the row's skins come back from that option's source.
    cdi_e, cmd_e = result['effective_dbc']
    by_mesh: Dict[str, List[int]] = {}
    for did, row in cdi_e.items():
        mrow = cmd_e.get(int(row.get('model_id') or 0))
        if mrow:
            by_mesh.setdefault(ms.norm(str(mrow.get('model_path') or '')), []).append(did)
    report.setdefault('skins_restored', 0)
    for mesh, o in chosen_mesh.items():
        if 'retail' in o.sources:
            continue
        _asked('mesh pick' if picks.picked(mesh) else None)
        for did in by_mesh.get(mesh, []):
            # brow, not base: `base` is today's winner manifest, which the manifest step below starts from
            brow = layers.state('creaturedisplayinfo', 'base').get((did,))
            if not brow:
                continue
            # the first of the option's packs whose row names skins that exist (a broken row is skipped)
            fold = mesh.rsplit('/', 1)[0] + '/'
            fls = [ix._src_files(x) for x in o.sources] + [ix.stock]
            ok_row = lambda r_: all(any(f'{fold}{str(r_.get(k) or "").strip().lower()}.blp' in f_ for f_ in fls)
                                    for k in ('texture_variation_1', 'texture_variation_2', 'texture_variation_3')
                                    if str(r_.get(k) or '').strip())
            cands = [x for x in o.sources if x != 'stock' and srcs.get(x) is not None and srcs[x].cdi.get(did)]
            own = next((x for x in cands if ok_row(srcs[x].cdi[did])), cands[0] if cands else None)
            orow = srcs[own].cdi.get(did) if own else result['stock_dbc'][0].get(did)
            # same model FILE (packs book their own CreatureModelData ids, so compare paths)
            ocmd = srcs[own].cmd if own else result['stock_dbc'][1]
            om = ocmd.get(int(orow.get('model_id') or 0)) or cmd_e.get(int(orow.get('model_id') or 0)) if orow else None
            if not om or ms.norm(str(om.get('model_path') or '')) != mesh:
                continue
            # skins AND geosets (wendigo2: patch-hd-everything's 801 hides Spaceslam's face parts)
            ks = [f'texture_variation_{i}' for i in (1, 2, 3)]
            if [str(orow.get(k) or '').lower() for k in ks] == [str(brow.get(k) or '').lower() for k in ks] and \
                    int(orow.get('creature_geoset_data') or 0) == int(brow.get('creature_geoset_data') or 0):
                continue
            new = dict(wanted_rows.get(('creaturedisplayinfo', (did,))) or brow)
            for k in ks:
                new[k] = orow.get(k) or ''
            new['creature_geoset_data'] = int(orow.get('creature_geoset_data') or 0)
            wanted_rows[('creaturedisplayinfo', (did,))] = new
            report['skins_restored'] += 1

    _asked(None)
    # ---- recorded fixes for pack files we ship (zep-hd-curated/curate_transforms.json) ----
    from lib import hd_curate_fixes as hcf
    report.setdefault('fixed', [])
    fixed_src: Dict[str, str] = {}
    fixed_from: Dict[str, Path] = {}     # fixed path -> the pack file the recipe ran on (its owner closes its textures)
    fixed_dir = Path('/workspace/project/logs/curate_fixed')
    # models first: a skin recipe that runs after its model's m2.graft (F-230 facial grafts: island splits of the grafted
    # geosets) needs the GRAFTED model, and the recipe file lists skins before their models
    def _apply_fixes(before=None):
        for fpath in sorted(hcf.recipes(), key=lambda p_: not p_.endswith('.m2')):
            f = want.get(fpath)
            if f is None and fpath not in want and live:
                # nobody picked it: the recipe is for the file of the pack that ships there (a texture several packs
                # have needs no flag, as before). Only the first pass: later, "not in want" means "settled as live"
                e_ = live.get(fpath) if before is None else None
                if e_ is not None and (_recipe_flag(hcf.recipes()[fpath], 'base_winner') or
                                       len(getattr(ix.textures.get(fpath), 'options', ())) > 1):
                    f = ix._src_files(e_.zpak.split('+')[0].strip()).get(fpath)
                    f = f or (base[fpath].file if fpath in base and not hc._is_stock(base[fpath].file) else None)
            elif f is None and fpath not in want and fpath in base and not hc._is_stock(base[fpath].file) and \
                    _recipe_flag(hcf.recipes()[fpath], 'base_winner'):
                # today's winner, which no pick touched (it never enters `want`): a recipe marked base_winner
                # applies to it too (I-490: the Infernal pet's infernalH.m2). Opt-in: a recipe on a winner is tested
                # before it gets the flag. 10 particle-blend ones stay off: our retail conversion ships there (I-395)
                f = base[fpath].file
            if f is None or fixed_dir in f.parents or (before is not None and before.get(fpath) == f):
                continue
            mf = want.get(re.sub(r'\d\d\.skin$', '.m2', fpath)) if fpath.endswith('.skin') else None
            if mf is None and fpath.endswith('.skin') and re.sub(r'\d\d\.skin$', '.m2', fpath) in live:
                mf = live[re.sub(r'\d\d\.skin$', '.m2', fpath)].file        # settled as live: that model, grafts included
            try:
                fx = hcf.fixed(fpath, f.read_bytes(), log, model=mf.read_bytes() if mf else None)
            except Exception as e:
                rs_ = hcf.recipes()[fpath]
                mo_ = chosen_mesh.get(re.sub(r'\d\d\.skin$', '.m2', fpath))
                foreign = fpath.endswith('.skin') and mo_ is not None and not any(
                    r_.get('source') in mo_.sources for r_ in (rs_ if isinstance(rs_, list) else [rs_]))
                if before is None and not foreign:
                    raise
                # the file is paired with a model its recipe was not written for: by a later stage (second pass), or
                # by the mesh pick itself (I-476: Reforged's orcmale01-03.skin are byte-identical to
                # patch-hd-creatures-mounts', whose graft recipe needs that pack's orcmale.m2)
                if ck.fix_known(known, fpath, ck.sha(f)):
                    report['known']['fixes'] += 1
                    continue
                report.setdefault('fix_failed', []).append(f'{fpath}: {e}')
                log(f'  fix skipped (recipe is for another model): {fpath}: {e}')
                continue
            if not fx:
                continue
            out_f = fixed_dir / fpath
            out_f.parent.mkdir(parents=True, exist_ok=True)
            out_f.write_bytes(fx[0])
            fixed_from[fpath] = f
            _asked('recipe')
            want[fpath] = out_f
            o = chosen_mesh.get(fpath)
            for t in fx[1].get('ship') or []:
                src = next((x for x in (o.sources if o else []) if t in ix._src_files(x)), None)
                if src and want.get(t) is None and t not in live:
                    want[t] = ix._src_files(src)[t]
            _asked(None)
            if fpath not in report['fixed']:
                report['fixed'].append(fpath)
            fixed_src[fpath] = fx[1].get('source', '?')
    _apply_fixes()
    want_after_fixes = dict(want)

    # ---- displays a pack left without skins on a model that needs them (lib/skin_fill) ---
    from lib import skin_fill as sf
    report.setdefault('skins_filled', 0)
    for mesh, o in chosen_mesh.items():
        f = o.files.get(mesh)
        if 'retail' in o.sources or f is None or not mesh.endswith('.m2'):
            continue
        _asked('mesh pick' if picks.picked(mesh) else None)
        table = sf.texture_table(f.read_bytes())
        need = sf.needed(table)
        if not need:
            continue
        dids = by_mesh.get(mesh, [])
        rows = {d: dict(wanted_rows.get(('creaturedisplayinfo', (d,))) or layers.state('creaturedisplayinfo', 'base').get((d,)) or {})
                for d in dids}
        names = lambda r: tuple(str(r.get(f'texture_variation_{i}') or '') for i in (1, 2, 3))
        blank = [d for d, r in rows.items() if r and sf.is_blank(names(r), need)]
        if not blank:
            continue
        st = ix.stock.get(mesh)
        files = [ix._src_files(x) for x in o.sources] + [ix.stock]
        got = sf.fill(mesh, table, sf.texture_table(st.read_bytes()) if st else [],
                      lambda h: any(h in fs for fs in files), [names(r) for r in rows.values() if r])
        if not got:
            continue
        for d in blank:
            r = rows[d]
            for i, n in enumerate(got):
                r[f'texture_variation_{i + 1}'] = n
            wanted_rows[('creaturedisplayinfo', (d,))] = r
            report['skins_filled'] += 1

    _asked('mesh pick')                                # a retail mesh is always a pick
    # ---- Retail meshes: their displays wear the retail skins -----------------------------
    for mesh, o in chosen_mesh.items():
        if 'retail' not in o.sources:
            continue
        from lib import retail
        mdir = mesh.rsplit('/', 1)[0]
        rfd = retail.remasters(cdi_eff, cmd_eff, [mesh]).get(mesh, 0)
        for did, row in cdi_eff.items():
            mrow = cmd_eff.get(int(row.get('model_id') or 0))
            if not mrow or ms.norm(str(mrow.get('model_path') or '')) != mesh:
                continue
            mesh_dids = by_mesh.get(mesh, [])
            fds = retail.sibling_textures(did, rfd, mesh_dids, lambda d: tuple(
                str((cdi_eff.get(int(d)) or {}).get(f'texture_variation_{k}') or '').lower() for k in (1, 2, 3)))
            if not any(fds):
                continue
            new = dict(layers.state('creaturedisplayinfo', 'base').get((did,)) or {})
            if not new:
                continue
            for i, fd in enumerate(fds):
                f = retail.texture_file(fd)
                if f is None:
                    continue
                name = f'retail_{fd}'
                want[f'{mdir}/{name}.blp'] = f
                new[f'texture_variation_{i + 1}'] = name
            # the classic row's geoset data means nothing on the retail mesh: use retail's for this skin set
            new['creature_geoset_data'] = retail.pack_nibbles(retail.set_nibbles(rfd, fds))
            wanted_rows[('creaturedisplayinfo', (did,))] = new

    _asked('display pick')
    # ---- display-level picks: the chosen pack's display rows + its model files -------------
    # model-level picks decide every display of their model; explicit display picks override
    display_picks: Dict[str, dict] = {}
    for mc in (choices.get('mesh') or {}).values():
        for did_s, dp in ((mc or {}).get('displays') or {}).items():
            display_picks[str(did_s)] = dp
    display_picks.update({k: v for k, v in (choices.get('display') or {}).items() if v})
    report['display_picks'] = len(display_picks)
    from lib import repoint_complete as rc
    comp = rc.completions(result)
    rem = rc.remaster_options(result)                  # remaster options picked per display (+ modular)
    report.setdefault('retail_displays', [])
    report.setdefault('retail_display_failed', [])
    customs = choices.get('custom') or {}
    alt_models: Dict[Tuple[str, str], Tuple[int, str]] = {}   # (mesh path, source) -> (new model id, new path)
    alt_paths: set = set()                                     # their files: ship even when stock (not at stock's path)
    custom_geo: set = set()          # displays whose geoset data is an edit (incl. "none (hidden)" groups)
    for did_s, dp in display_picks.items():
        if not did_s.isdigit() or not dp:
            continue
        pick_at = str(dp.get('at') or ((customs.get(did_s) or {}).get('at')) or '')
        if str(dp.get('option') or '').startswith(('bake:', 'opt:')):
            continue                                   # a character display's bake pick: the NPC bakes pass above
        if dp.get('option') == 'fused':
            continue                                   # F-220: keep the fused rider (the mount ship step reads it)
        if dp.get('option') == 'custom' and (customs.get(did_s) or {}).get('new'):
            continue                                   # a display we created: layer 3 builds its row
        if dp.get('option') == 'custom':
            # our own option: ship the panel it was built on; layer 3 below applies the edits to it
            b_ = (customs.get(did_s) or {}).get('base') or {}
            dp = {'option': b_.get('option'), 'sources': b_.get('sources') or ['stock']}
            if 'retail' in dp['sources']:
                # a retail remaster (by name) picked in the Display editor: the per-display retail path
                dp.update({'fdid': b_.get('fdid'), 'skins': b_.get('skins'), 'remaster_of': b_.get('remaster_of')})
        did, src = int(did_s), (dp.get('sources') or ['stock'])[0]
        if src == 'retail' and not dp.get('fdid'):
            # the picker's option-key collision (before 2026-10-10): a pack card on the same path as a
            # retail remaster was saved as ['retail']. A real retail pick carries its fdid; without one,
            # the pick is the pack that ships that path
            tp_ = ms.norm(str(dp.get('option') or ''))
            r_ = base_state('creaturedisplayinfo').get((did,)) or {}
            if live and ms.norm(str((base_state('creaturemodeldata').get((int(r_.get('model_id') or 0),)) or {}).get(
                    'model_path') or '')).replace('.mdx', '.m2') == tp_:
                continue                                       # the display ships on that model already
            # of the packs that ship it: one whose own row puts this display on that model, then the model's picked
            # pack, a picker-only pack last (18921 Khadgar: the first pack in the list had no such row, so the
            # display fell back to stock, ACI-395)
            mc_ = (choices.get('mesh') or {}).get(tp_) or {}
            def _rank(n_):
                r_ = srcs[n_].cdi.get(did) or {}
                m_ = srcs[n_].cmd.get(int(r_.get('model_id') or 0)) or {}
                return (ms.norm(str(m_.get('model_path') or '')).replace('.mdx', '.m2') != tp_,
                        n_ not in (mc_.get('sources') or []), srcs[n_].kind == 'library' and not srcs[n_].enabled)
            own = min((n for n in srcs if tp_ in ix._src_files(n)), key=_rank, default=None)
            if own:
                dp = {**dp, 'sources': [own]}
                src = own
                report.setdefault('retail_collision_repaired', []).append(did)
        if src == 'retail':
            # a retail remaster found BY NAME, picked for this display (picker: model card panel)
            why = _retail_display(did, dp, layers, result, srcs, want, wanted_rows, log)
            (report['retail_display_failed'] if why else report['retail_displays']).append(
                f'{did}: {why}' if why else did)
            continue
        row = layers.state('creaturedisplayinfo', src).get((did,))
        stock_row = layers.stock('creaturedisplayinfo').get((did,))
        # (a source that leaves the display row alone but repoints its MODEL row in place - patch-hd-creatures-
        # mounts' drake2 / ent2 - does serve the pick: only a source touching neither row is skipped)
        _mid0 = int((row or {}).get('model_id') or 0)
        if src != 'stock' and row == stock_row and layers.state('creaturemodeldata', src).get((_mid0,)) == \
                layers.stock('creaturemodeldata').get((_mid0,)):
            # the pick lists every pack serving that option, and a source's state is stock + its files, so a
            # source that no longer touches the display hands back the STOCK row (I-379: 2346's sources led with
            # zep-models, whose override was retired -> stock skins on the repointed NightmareNew model = green
            # Felsteed). Take the first listed source that actually changes the display.
            alt = next((x for x in (dp.get('sources') or [])[1:] if x not in ('retail', 'stock')
                        and layers.state('creaturedisplayinfo', x).get((did,)) not in (None, stock_row)), None)
            if alt:
                src, row = alt, layers.state('creaturedisplayinfo', alt).get((did,))
        # a display the pack stranded on the old model: its completed row (lib/repoint_complete)
        over = next((comp[x][did] for x in (dp.get('sources') or []) if did in comp.get(x, {})), None)
        if over:
            src = next(x for x in dp['sources'] if did in comp.get(x, {}))
            row = dict(row or layers.state('creaturedisplayinfo', 'base').get((did,)) or {})
            row.update(over)
        else:
            # a community remaster offered to a display its pack did not move (picker: "remaster")
            ro = next(((x, rem[x][did][ms.norm(str(dp.get('option') or ''))]) for x in (dp.get('sources') or [])
                       if ms.norm(str(dp.get('option') or '')) in (rem.get(x, {}).get(did) or {})), None)
            if ro:
                src = ro[0]
                row = dict(row or layers.state('creaturedisplayinfo', 'base').get((did,)) or {})
                row.update({k: v for k, v in ro[1].items() if not k.startswith('_')})
        if not row:
            continue
        mid = int(row.get('model_id') or 0)
        mrow = layers.state('creaturemodeldata', src).get((mid,))
        if mrow:
            mp = ms.norm(str(mrow.get('model_path') or '')).replace('.mdx', '.m2')
            a = ix.meshes.get(mp)
            o = a.option_of(src) if a else None
            if o is None and src != 'stock' and src in srcs and mp in srcs[src].assets:
                o = ai.Option('d', [src], {k: v for k, v in srcs[src].assets.items()
                                          if k == mp or (k.startswith(mp[:-3]) and k.endswith(('.skin', '.anim')))})
            # One path ships one file. A display pick for another option of a mesh the mesh layer already
            # picked used to overwrite that mesh for EVERY display of it (I-476: display 371/373 picks of
            # patch-hd-everything's kobold.m2 replaced the picked Reforged mesh, whose rows then named
            # koboldmale_* skins on a model without those slots -> green Northshire kobolds). Now the display
            # pick ships as its OWN model: the picked file + its skins/anims copied to <model>_<pack>.m2 under
            # a new CreatureModelData row that only this display uses. Character models are left as they were.
            cm = chosen_mesh.get(mp)
            mine, picked = (o.files.get(mp) if o else None), (cm.files.get(mp) if cm else None)
            if mine is not None and picked is not None and not hc._same(mine, picked) and mp.startswith('character/'):
                # character models cannot be split per display (race model, bakes, hair geosets) and a swap here
                # changes the PLAYABLE race for everyone: keep shipping what the display pick ships (behaviour before
                # I-476) and list it so the picker can settle it
                # (no conflict when the mesh pick is our own zpak's art, which ships whatever PATCH-Q picks: mod-worgoblin's
                # goblinmale.m2. The display pick then only points its display at the race model)
                own_ = rest.get(mp)
                if own_ is None or not hc._same(own_.file, picked) or not _ours_custom(mp, own_):
                    report.setdefault('character_pick_conflicts', []).append(
                        f'{did}: display pick {src} ({pick_at[:10] or "undated"}) ships {mp} over the mesh pick '
                        f'{"+".join(cm.sources)} - settle in the picker')
            elif mine is not None and picked is not None and not hc._same(mine, picked) and \
                    ((choices.get('mesh') or {}).get(mp) or {}).get('option'):
                # only against an EXPLICIT model pick: a mesh the picker never decided is just today's winner, and the
                # display pick keeps the path as before (amanitrollmale 665 lost its 3 skins to that default)
                # the LATER pick is the intent: a display pick made before the model was re-picked is superseded
                # by that model pick (all kobolds follow the 2026-10-31 Reforged pick over 2026-10-10 display
                # picks); one made after it is a deliberate per-display swap and gets its own model
                mesh_at = str(((choices.get('mesh') or {}).get(mp) or {}).get('at') or '')
                disp_at = pick_at
                if disp_at <= mesh_at:
                    report.setdefault('display_pick_vs_mesh_pick', []).append(
                        f'{did}: display pick {src} ({disp_at[:10] or "undated"}) superseded (older than the mesh pick) - '
                        f'mesh {mp} is picked as {"+".join(cm.sources)} ({mesh_at[:10] or "undated"})')
                    continue
                new_id = _alt_model(mp, src, o, mrow, alt_models, alt_paths, want, wanted_rows, layers, srcs, result)
                row = dict(row)
                row['model_id'] = new_id
                wanted_rows[('creaturedisplayinfo', (did,))] = row
                ext = int(row.get('extended_display_info_id') or 0)
                x = layers.state('creaturedisplayinfoextra', src).get((ext,)) if ext else None
                if x:
                    wanted_rows[('creaturedisplayinfoextra', (ext,))] = x
                report.setdefault('display_own_model', []).append(
                    f'{did}: {src} file of {mp} ships as {alt_models[(mp, src)][1]} (model {new_id}); '
                    f'the mesh pick {"+".join(cm.sources)} keeps the path')
                report['display_picks'] = report.get('display_picks', 0) + 1
                continue
        wanted_rows[('creaturedisplayinfo', (did,))] = row
        if mrow:
            wanted_rows[('creaturemodeldata', (mid,))] = mrow
            if o is not None:
                for k, f in o.files.items():
                    want[k] = f
            # the pack left this display's skins blank on a model that needs them (lib/skin_fill;
            # zombie2/zombiesword: display 21434) - the picker's pane fills it the same way
            mf = want.get(mp)
            if mf is not None and mp.endswith('.m2') and src in srcs:
                table = sf.texture_table(mf.read_bytes())
                need = sf.needed(table)
                names = lambda r: tuple(str(r.get(f'texture_variation_{i}') or '') for i in (1, 2, 3))
                if sf.is_blank(names(row), need):
                    cdi_s, cmd_s = srcs[src].cdi, srcs[src].cmd
                    sibs = [names(r) for r in cdi_s.values()
                            if ms.norm(str((cmd_s.get(int(r.get('model_id') or 0)) or {}).get('model_path') or '')) == mp]
                    st = ix.stock.get(mp)
                    fls = [ix._src_files(src), ix.stock]
                    got = sf.fill(mp, table, sf.texture_table(st.read_bytes()) if st else [],
                                  lambda h: any(h in fs for fs in fls), sibs)
                    if got:
                        row = dict(row)
                        for i, n in enumerate(got):
                            row[f'texture_variation_{i + 1}'] = n
                        wanted_rows[('creaturedisplayinfo', (did,))] = row
                        report['skins_filled'] = report.get('skins_filled', 0) + 1
        ext = int(row.get('extended_display_info_id') or 0)
        if ext:
            x = layers.state('creaturedisplayinfoextra', src).get((ext,))
            if x:
                wanted_rows[('creaturedisplayinfoextra', (ext,))] = x
        report['display_picks'] = report.get('display_picks', 0) + 1

    # ---- layer 3: per-display customisation --------------------------------------------
    # AFTER the display picks: a customisation edits the row its display ships (the picked option's)
    if live:                                           # an edit starts from the row that ships, not from a default nobody asked for
        for k_ in [k_ for k_ in wanted_rows if k_[0] == 'creaturedisplayinfo' and k_ not in wanted_rows.why]:
            del wanted_rows[k_]
    outfits = {}
    for did_s, cu in sorted((choices.get('custom') or {}).items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
        if not did_s.isdigit() or not cu:
            continue
        did = int(did_s)
        if cu.get('new'):
            # a display the picker CREATED (Display editor's "New display"): no stock option to pick
            # against, it always ships - its row is a copy of the row the model was shown with
            why = _new_display(did, cu, layers, result, srcs, want, wanted_rows, ix, log)
            report.setdefault('new_displays' if not why else 'new_display_failed', []).append(f'{did}: {why}' if why else did)
            if why:
                continue
            custom_geo.add(did)
        # a customisation is its own option on the display: it ships only once the display's pick is it
        elif (display_picks.get(did_s) or {}).get('option') != 'custom':
            continue
        else:
            # an edit on ANOTHER model (Display editor "Search all models": a stock / pack model the display
            # never wore): the display is repointed to that model's CreatureModelData row, its files shipped
            why = _repoint_model(did, cu, layers, srcs, want, wanted_rows, ix)
            if why is not None:
                report.setdefault('repointed' if not why else 'repoint_failed', []).append(f'{did}: {why}' if why else did)
                if why:
                    continue
        if cu.get('geosets'):
            row = dict(wanted_rows.get(('creaturedisplayinfo', (did,))) or
                       base_state('creaturedisplayinfo').get((did,)) or {})
            if row:
                row['creature_geoset_data'] = sum((int(v) & 0xF) << (4 * k) for k, v in enumerate(cu['geosets'][:8]))
                custom_geo.add(did)                    # deliberate: the geoset fix below leaves it alone
                wanted_rows[('creaturedisplayinfo', (did,))] = row
        if cu.get('skins') and cu.get('path'):
            # display skin slots picked in Customise (texture stems in the model's folder)
            row = dict(wanted_rows.get(('creaturedisplayinfo', (did,))) or
                       base_state('creaturedisplayinfo').get((did,)) or {})
            if row:
                folder = ms.norm(cu['path']).rsplit('/', 1)[0]
                o_c = chosen_mesh.get(ms.norm(cu['path']))
                src_l = list(o_c.sources) if o_c else list(((cu.get('base') or {}).get('sources')) or [])
                for k, stem in enumerate(cu['skins'][:3]):
                    if stem is None:
                        continue
                    row[f'texture_variation_{k + 1}'] = stem
                    tp = f'{folder}/{str(stem).lower()}.blp'
                    if stem and want.get(tp) is None and tp not in ix.stock:
                        f = next((ix._src_files(x)[tp] for x in src_l if x not in ('stock', 'retail') and tp in ix._src_files(x)), None)
                        if f is not None:
                            want[tp] = f              # a pack texture nothing else ships
                wanted_rows[('creaturedisplayinfo', (did,))] = row
        if 'hair_style' in cu or 'facial_hair' in cu:
            ext = int((wanted_rows.get(('creaturedisplayinfo', (did,))) or cdi_eff.get(did) or {}).get('extended_display_info_id') or 0)
            row = dict(wanted_rows.get(('creaturedisplayinfoextra', (ext,))) or
                       base_state('creaturedisplayinfoextra').get((ext,)) or {}) if ext else {}
            if row:
                for k in ('hair_style', 'facial_hair'):
                    if k in cu:
                        row[k] = int(cu[k])
                wanted_rows[('creaturedisplayinfoextra', (ext,))] = row
        if cu.get('outfit'):
            outfits[did] = cu['outfit']
    report['customised'] = len(choices.get('custom') or {})
    report['outfits'] = {str(k): v for k, v in outfits.items()}

    _asked(None)

    # ---- settle: what nobody asked for stays as it ships today (ACI-395) ------------------
    from lib import retroport as rp
    stock_dbc = ({k[0]: v for k, v in layers.state('creaturedisplayinfo', 'stock').items()},
                 {k[0]: v for k, v in layers.state('creaturemodeldata', 'stock').items()})
    rps = rp.retroports(ix.sources, log, stock_dbc=stock_dbc)
    owner_of = lambda p_: live[p_].zpak.split('+')[0].strip()

    def _source_of(p_, f_) -> str:                     # the pack a file comes from, through a recipe's output
        orig = fixed_from.get(p_, f_) if fixed_dir in f_.parents else f_
        return 'retail' if '/retail_cache/' in str(orig) else ai_owner(orig)

    def _is_live(p_, f_) -> bool:
        """Does wanted file f_ mean what already ships at p_? A pack's retroport ships as our conversion of retail's
        model: the pick is unchanged while that pack is still one the conversion stands for."""
        m_ = _model_part(p_)
        if m_ in live and owner_of(m_) == 'retail-retroport' and _source_of(p_, f_) in (rps.get(m_) or {}).get('sources', ()):
            return True
        if p_ not in live:
            return False
        if _same_ship(p_, live[p_], f_, ix.hash):
            return True
        # one option, several packs that draw the same: what ships is another of them (the index leads with the first
        # pack by name, so a newly imported pack took over the picked water lilies)
        o_, own_ = chosen_mesh.get(m_), owner_of(p_)
        g_ = ix._src_files(own_).get(p_) if o_ is not None and own_ in o_.sources and o_.files.get(p_) == f_ else None
        return g_ is not None and _same_ship(p_, live[p_], g_, ix.hash)

    kept_skin: Dict[str, Path] = {}      # model whose live conversion stays -> the picked pack's 00.skin
    if live:
        # a display pick may have put a pack's plain file back over its recipe's output: fix it again first, or the
        # model looks moved and its textures and bakes are chosen anew
        _apply_fixes(want_after_fixes)
        want_after_fixes = dict(want)
        moved = {p_ for p_, f_ in want.items() if f_ is not None and p_.endswith(('.m2', '.wmo')) and p_ in want.why
                 and not hc._is_stock(f_) and not _is_live(p_, f_)
                 and not (p_ in rest and (hc._same(rest[p_].file, f_) or _ours_custom(p_, rest[p_])))}   # our zpak ships it
        moved |= {p_ for p_, f_ in want.items() if p_ in want.why and p_ in live and p_.endswith(('.m2', '.wmo'))
                  and (f_ is None or hc._is_stock(f_))}          # a pick back to stock moves the model too
        moved = {_WMO_GROUP.sub('.wmo', p_) for p_ in moved}
        for m_ in moved:
            fold_ = m_.rsplit('/', 1)[0] + '/'
            race_ = [t_ for t_, refs_ in ix.tex_refs.items() if t_.startswith(fold_) and any(k_ == 'race' for k_, _ in refs_)] \
                if m_.startswith('character/') else []
            for t_ in [*ix.asset_tex.get(('mesh', m_), ()), *race_]:
                if t_ in want or len(getattr(ix.textures.get(t_), 'options', ())) < 2:
                    continue
                o_, _ = picks.texture(t_, look)
                if o_ is None:
                    report['textures_unresolved'].append(t_)
                else:
                    want[t_] = o_.files[t_]
                    want.why[t_] = f'texture of {m_}'
                    report['textures'] += 1
            for key_, bp_ in bakes_of.get(m_, ()):
                want.why.setdefault(bp_, f'bake of {m_}')
                wanted_rows.why.setdefault(key_, f'bake of {m_}')
        report['models_moved'] = {m_: f'{live[m_].zpak if m_ in live else None} -> {want.get(m_)}' for m_ in sorted(moved)}
        # a mesh pick drops the other options' extra files only when it moved the model: what is live is already the
        # picked set (retail's LOD skins / anims beside a conversion are no pack's: they looked like leftovers)
        for p_ in [p_ for p_, f_ in want.items() if f_ is None and want.why.get(p_) == 'mesh pick' and _model_part(p_) not in moved]:
            del want[p_]
        report['kept_live'] = {'files': want.drop_unasked(), 'rows': wanted_rows.drop_unasked()}
        # a pack's own LOD skins / anims beside a conversion that stays: retail's set replaced them
        for p_ in [p_ for p_, f_ in want.items() if f_ is not None and _is_live(p_, f_)]:
            if p_.endswith('00.skin') and owner_of(_model_part(p_)) == 'retail-retroport':
                kept_skin[_model_part(p_)] = want[p_]
            del want[p_]

    def _ships(p_) -> Optional[Path]:                  # what PATCH-Q will hold at a path (None: nothing)
        return want[p_] if p_ in want else live[p_].file if p_ in live else None

    def _shipped(ext_) -> list:
        return [(p_, _ships(p_)) for p_ in dict.fromkeys([*live, *want]) if p_.endswith(ext_)]

    # ---- geoset data naming geosets the shipped mesh lacks (lib/geoset_fix) -------------
    from lib import geoset_fix as gf
    report['geosets_fixed'] = 0
    base_cdi = base_state('creaturedisplayinfo')
    base_cmd = base_state('creaturemodeldata')
    gs_cache: Dict[str, set] = {}
    _asked('geoset fix')
    for key in ({k for t, k in wanted_rows if t == 'creaturedisplayinfo'} | (set() if live else set(base_cdi))):
        if key[0] in custom_geo:
            continue                                   # an edit may hide a group on purpose (an absent variant)
        row = wanted_rows.get(('creaturedisplayinfo', key)) or base_cdi.get(key)
        cg = int((row or {}).get('creature_geoset_data') or 0)
        if not cg:
            continue
        mid = (int(row.get('model_id') or 0),)
        mrow = wanted_rows.get(('creaturemodeldata', mid)) or base_cmd.get(mid)
        mp = ms.norm(str((mrow or {}).get('model_path') or '')).replace('.mdx', '.m2')
        sk = (kept_skin.get(mp) or _ships(mp[:-3] + '00.skin')) if mp.endswith('.m2') else None
        if sk is None:
            continue
        if mp not in gs_cache:
            gs_cache[mp] = gf.mesh_geosets(sk.read_bytes())
        fx = gf.fixed(cg, gs_cache[mp])
        if fx is None:
            continue
        new = dict(row)
        new['creature_geoset_data'] = fx
        wanted_rows[('creaturedisplayinfo', key)] = new
        report['geosets_fixed'] += 1

    # ---- dependency closure: models a shipped pack model's particles spawn ship with it -----
    # A particle emitter can spawn a MODEL (geometry / recursion filename). The pick ships the emitting model
    # with its own skins / anims only, so a spawned model only that pack has shipped nowhere: the HD blood
    # spurts (particles/bloodspurts/bloodspurt*.m2) spawn splats/bloodsplat*01.m2 and every hit drew blue
    # missing-model cubes (I-464). Pull each spawned model (m2 + its skins / anims) from the emitter's own
    # pack unless it already ships, is stock or comes from another enabled zpak. Runs to a fixed point (a
    # spawned model may spawn more), and BEFORE the texture closure so the pulled models' textures close too.
    _asked('needed by a shipped model')
    report['models_closed'] = []
    report['models_missing'] = []
    def _pack_of(p_, f_) -> Tuple[str, Path]:
        """(pack, original file) of a shipped file. A recipe's output (logs/curate_fixed) belongs to the pack file it
        was made from, a live file to the manifest's pack; our retail conversions count as 'retail'."""
        if p_ not in want:
            o_ = owner_of(p_)
            return ('retail' if o_ in ('retail', 'retail-retroport') else o_), f_
        return _source_of(p_, f_), fixed_from.get(p_, f_) if fixed_dir in f_.parents else f_

    infos: Dict[Path, object] = {}

    def _info(f_):                                     # both closures read every shipped model: decode each once
        if f_ not in infos:
            infos[f_] = ms.decode_m2(f_)
        return infos[f_]

    seen_ = set()
    while True:
        todo_ = [(p_, f_) for p_, f_ in _shipped('.m2') if p_ not in seen_ and f_ is not None and not hc._is_stock(f_)
                 and _pack_of(p_, f_)[0] != 'retail']
        if not todo_:
            break
        for mp_, f_ in todo_:
            seen_.add(mp_)
            try:
                info_ = _info(f_)
            except Exception:
                continue
            owner_ = _pack_of(mp_, f_)[0]
            files_ = ix._src_files(owner_) if owner_ in srcs else {}
            for n_ in getattr(info_, 'spawned_models', None) or ():
                sp_ = ms.norm(n_)
                for ext_ in ('.mdx', '.mdl'):
                    if sp_.endswith(ext_):
                        sp_ = sp_[:-4] + '.m2'
                if _ships(sp_) is not None or sp_ in ix.stock or sp_ in rest:
                    continue
                if sp_ not in files_:
                    report['models_missing'].append(f'{mp_}: {sp_}')
                    continue
                stem_ = sp_[:-3]
                for k_, kf_ in files_.items():
                    if k_ == sp_ or (k_.startswith(stem_) and k_.endswith(('.skin', '.anim'))):
                        if _ships(k_) is None:
                            want[k_] = kf_
                report['models_closed'].append(sp_)

    # ---- dependency closure: a shipped pack model's textures ship with it ------------------
    # A display pick or model swap ships the pack MODEL (m2 / skins / anims); the textures it reads were
    # left to the texture layer, which only weighs paths several sources ship. A texture only that pack has
    # (creature/cow2/cow.blp: cow 2442 on patch-hd-creatures-mounts' cow2.m2) shipped nowhere: missing-
    # texture green in game. Every texture a shipped non-stock model reads - its own type-0 names and the
    # skin names of the displays shipped on it - must ship, be stock, or come from another enabled zpak;
    # else it is taken from the model's own pack.
    report['textures_closed'] = []
    report['textures_missing'] = []
    cdi_now, cmd_now = dict(base_cdi), dict(base_cmd)
    for (t_, k_), r_ in wanted_rows.items():
        if t_ == 'creaturedisplayinfo':
            cdi_now[k_] = r_
        elif t_ == 'creaturemodeldata':
            cmd_now[k_] = r_
    # our hand-written rows apply last in the client: a skin only they name is needed too (ACI-604)
    cdi_now = layers.own_fixes('creaturedisplayinfo', {k_: r_ for k_, r_ in cdi_now.items() if r_})
    cmd_now = layers.own_fixes('creaturemodeldata', {k_: r_ for k_, r_ in cmd_now.items() if r_})
    skins_of: Dict[str, set] = {}
    uses_of: Dict[Tuple[str, str], list] = {}            # (model, skin name) -> (display, slot, geoset data)
    for k_, r_ in cdi_now.items():
        if not r_:
            continue
        mr_ = cmd_now.get((int(r_.get('model_id') or 0),))
        mp_ = ms.norm(str((mr_ or {}).get('model_path') or '')).replace('.mdx', '.m2')
        # any model path, not only creature/: packs repoint creature displays onto character-folder models
        # with creature skin slots (model 912 -> character/skeleton/male/skeletonmale.m2, skins skeleton2_*:
        # skeleton 6412 drew green). The type 11-13 check below keeps it to models that read display skins
        if mp_:
            skins_of.setdefault(mp_, set()).update(
                str(r_.get(f'texture_variation_{i}') or '').lower() for i in (1, 2, 3))
            for i in (1, 2, 3):
                uses_of.setdefault((mp_, str(r_.get(f'texture_variation_{i}') or '').lower()), []).append(
                    (k_[0], i, int(r_.get('creature_geoset_data') or 0)))
    from lib.model_viewer_deploy import client_texture_name
    from lib.retail import CACHE as _RETAIL_CACHE
    for mp_, f_ in _shipped(('.m2', '.wmo')):
        if f_ is None or hc._is_stock(f_):
            continue
        # a fixed file (logs/curate_fixed) has no owner of its own: its pack file's owner closes its textures
        # (I-490: the 47 portrait-camera recipes dropped 14 pack-only textures, frostwurm_body_full.blp ...)
        owner_, orig_ = _pack_of(mp_, f_)
        # our retail conversions close from the converter's own output (logs/retail_cache/out/<path>): the same
        # retail model's textures, never another model's. Skipped before, so their hardcoded textures shipped
        # nowhere: void terror solid green, darkhound / naga lord / prairie dog without reflection maps (I-438)
        retail_ = owner_ == 'retail'
        if retail_ and not mp_.endswith('.m2'):
            continue
        if mp_.endswith('.wmo'):
            # WMO roots read their textures from MOTX. The closure used to skip WMOs entirely, so a pack
            # building on new texture paths shipped bare: PR human_barn_silo/silo.wmo -> 25 x
            # dungeons/textures/12hu_human/*.blp, solid green in Elwynn (I-438 L). Group files carry no MOTX.
            if _WMO_GROUP.search(mp_):
                continue
            needed_ = {client_texture_name(ms.norm(n_)) for n_ in _wmo_motx(f_)}
        elif mp_.endswith('.m2'):
            try:
                info_ = _info(f_)
            except Exception:
                continue
            if not info_ or getattr(info_, 'error', None):
                continue
            folder_ = mp_.rsplit('/', 1)[0]
            # the client loads <name minus extension>.blp whatever the M2 says (TextureLoadBlpMips), and some
            # pack models name textures with no extension at all (Reforged elwynntreestump01/02.m2 ->
            # .../stumps/elwynnstump02_trunk): match those as .blp or they are never closed (green stump, I-438 D)
            needed_ = {client_texture_name(ms.norm(n_)) for t_, n_ in info_.textures if t_ == 0 and n_}
            if any(t_ in (11, 12, 13) for t_, _ in info_.textures):
                needed_ |= {f'{folder_}/{n_}.blp' for n_ in skins_of.get(mp_, ()) if n_}
        else:
            continue
        for tp_ in sorted(needed_):
            if _ships(tp_) is not None or tp_ in ix.stock or tp_ in rest:
                continue
            if retail_:
                src_f = _RETAIL_CACHE / 'out' / tp_
                src_f = src_f if src_f.is_file() else None
                if src_f is None and not tp_.rsplit('/', 1)[-1].startswith('retail_'):
                    # a display skin name retail does not have: the displays were picked onto a PACK's model at this
                    # same path (its retroport of the retail model) and a retail edit (a custom display) now ships
                    # retail's conversion there. The pack's skins sit beside its model and fit retail's UVs:
                    # madscientist2 16063/16176 (Valnov the Mad) read MadScientist / madscientisttank, which only
                    # patch-hd-creatures-mounts ships - solid green before (ACI-499)
                    src_f = next((ix._src_files(s_.name)[tp_] for s_ in ix.sources
                                  if s_.name != 'retail' and tp_ in ix._src_files(s_.name)), None)
            else:
                src_f = ix._src_files(owner_).get(tp_) if owner_ in srcs else None
            if src_f is not None:
                want[tp_] = src_f
                report['textures_closed'].append(tp_)
            elif ck.texture_known(known, mp_, tp_, lambda: ck.sha(f_, _ships(mp_[:-3] + '00.skin')),
                                  uses_of.get((mp_, tp_.rsplit('/', 1)[-1][:-4]), [])):
                report['known']['textures'] += 1
            else:
                report['textures_missing'].append(f'{mp_}: {tp_}')
    # the bake a listed display draws today; our hand-written rows are in the live DBC state, not in the pack scan
    xtr_ = result['effective_char_dbc'][0]

    def _bake_ships(n_):
        b_ = 'textures/bakednpctextures/' + n_.lower()
        return _ships(b_) is not None or b_ in rest or b_ in ix.stock

    open_ = []
    for d_ in report['bake_no_compatible']:
        x_ = xtr_.get(int((cdi_now.get((d_,)) or cdi_eff.get(d_) or {}).get('extended_display_info_id') or 0)) or {}
        if ck.bake_known(known, d_, str(x_.get('texture') or ''), _bake_ships):
            report['known']['bakes'] += 1
        else:
            open_.append(d_)
    report['bake_no_compatible'] = open_

    # ---- recorded fixes, again: a later stage (display picks, alt models, closures) may have put a different pack
    # file at a fixed path. I-470: displays 240/496/517/553 pick the Reforged orcmale.m2 over the mesh pick AFTER the
    # first pass, so the Reforged file shipped without its ankle-label swap and retail boots slipped off again.
    # Only paths a later stage changed are redone.
    _apply_fixes(want_after_fixes)
    _asked(None)
    if live:                                           # ... which may give the file that ships already
        for p_ in [p_ for p_, f_ in want.items() if f_ is not None and _is_live(p_, f_)]:
            del want[p_]

    # ---- the manifest ------------------------------------------------------------------
    manifest = dict(live) if live else dict(base)
    dropped = stock_copies = 0
    # ACI-490 zpak overrides: where one of OUR enabled zpaks ships a path PATCH-Q also ships, one of them wins.
    # - our OWN art (not a byte copy of stock): ours wins by default (patch-modern-login's green glue buttons came
    #   out blue from a stock copy in PATCH-Q-15); an explicit model-viewer texture pick of another option makes
    #   PATCH-Q's file win instead (case by case: zep-gilneas-start's stock-layout Ogre02SkinYellow512 on the HD
    #   ogre mesh). Every such path is listed in report['zone_art'] and flagged on its picker card.
    # - a byte copy of stock (the resource parser copies the stock files a zpak references): PATCH-Q's HD file wins.
    # A zpak in a patch lettered AFTER Q (T, V, X, Z) would still hide PATCH-Q's file, so where PATCH-Q wins its
    # copy is recorded in zpak_yield (zep-hd-curated/zpak_yield.json) and `zep build patch-mpq` leaves it out of
    # that patch; the build refuses any other file that would hide a different PATCH-Q file.
    zpak_yield: Dict[str, Dict[str, str]] = {}
    zone_art: List[dict] = []
    # zpak.json "q_shadow_keep": archive-path prefixes where that zpak's copy always wins, byte copy of stock or
    # not (zep-vulkan-shaders' XTEXTURES/: the Vulkan renderer's liquids, decided on their own)
    keep_ = {z['name']: tuple(x.upper() for x in ((ms.load_manifest(z['path'] / 'zpak.json') or {}).get('q_shadow_keep') or []))
             for z in zpaks if z.get('path') is not None and (z['path'] / 'zpak.json').is_file()}
    packs_ = {s.name for s in ix.sources if s.kind == 'library'}

    yf_ = layers.root / 'zpaks' / hc.CURATED_ZPAK / hc.YIELD_FILE
    yields_now = json.loads(yf_.read_text()) if live and yf_.is_file() else {}

    def _custom(p_, under_):
        return hc._arc(p_).startswith(keep_.get(under_.zpak) or ('\0',)) or _ours_custom(p_, under_)

    def _card(p_):                                                 # a texture with a community pack option
        a_ = ix.textures.get(p_)
        return bool(a_) and any(x_ in packs_ for o_ in a_.options for x_ in o_.sources)

    # every zpak in a later letter that ships a path, not only the top one (zep-gilneas-start and zep-goblin-start
    # both ship 19 of the same item textures: the lower copy packs into PATCH-Z too)
    late_ = {z['name']: hc._index(z['parsed']) for z in zpaks
             if z['letter'] > 'Q' and z.get('parsed') is not None and z['parsed'].is_dir()}

    def _yield(p_, under_, f_=None):
        for zn_, files_ in late_.items():
            zf_ = files_.get(p_)
            if zf_ is None or (f_ is not None and hc._same(zf_, f_)):
                continue
            if hc._arc(p_).startswith(keep_.get(zn_) or ('\0',)):
                continue
            zpak_yield.setdefault(zn_, {})[hc._arc(p_)] = hc._sha1(zf_)

    def _explicit(p_):                                             # a texture pick whose option still exists
        k_, a_ = picks.tex_choice.get(p_), ix.textures.get(p_)
        return bool(k_ and a_ and any(o_.key == k_ for o_ in a_.options))

    def _zone(p_, under_, ships):
        if _card(p_):
            zone_art.append({'path': hc._arc(p_), 'zpak': under_.zpak, 'patch': under_.letter, 'ships': ships})

    for p, f in want.items():
        under = rest.get(p)
        # A stock file never needs shipping: the client has it.
        if f is None or (p not in alt_paths and hc._is_stock(f)):
            if manifest.pop(p, None) is not None:
                dropped += 1
            continue
        if p not in alt_paths and under is not None:
            custom_ = _custom(p, under)
            if hc._same(under.file, f):                            # our zpak ships this exact file already
                if custom_:
                    _zone(p, under, f'{under.zpak} (picked)' if _explicit(p) else under.zpak)
                if manifest.pop(p, None) is not None:
                    dropped += 1
                continue
            if custom_ and not _explicit(p):
                _zone(p, under, under.zpak)
                if manifest.pop(p, None) is not None:
                    dropped += 1
                continue
            if custom_:
                _zone(p, under, 'PATCH-Q (picked)')
            _yield(p, under, f)
        owner = ('stock' if hc._is_stock(f) else 'retail' if '/retail_cache/' in str(f)
                 else f"{fixed_src.get(p, '?')}+fixed" if '/curate_fixed/' in str(f) else ai_owner(f))
        manifest[p] = hc.Entry(owner, 'Q', 0, f)
        if owner == 'stock':
            stock_copies += 1
    for p in [p for p in manifest if p not in want]:               # base winners nobody picked
        under = rest.get(p)
        if under is None or hc._same(under.file, manifest[p].file):
            continue
        if p in live and _custom(p, under) and not _explicit(p) and \
                (under.letter < 'Q' or hc._arc(p) in (yields_now.get(under.zpak) or {})):
            # both ship and PATCH-Q's file is the one players see today: that stays (28 HD helmet textures left
            # PATCH-Q for mod-worgoblin's smaller PATCH-G copies). Only new art in a LATER patch wins by default
            _zone(p, under, 'PATCH-Q (live)')
            _yield(p, under, manifest[p].file)
        elif _custom(p, under):
            if _explicit(p):
                _zone(p, under, 'PATCH-Q (picked)')
                _yield(p, under, manifest[p].file)
            else:                                                  # our own art: ours wins
                _zone(p, under, under.zpak)
                manifest.pop(p)
                dropped += 1
        else:
            _yield(p, under, manifest[p].file)
    report['zpak_yield'] = zpak_yield
    report['zone_art'] = zone_art
    # ---- retroports: a pack model that is retail's downported ships OUR conversion of retail's ----------
    _retroport_swap(manifest, wanted_rows, base_cdi, base_cmd, ix, report, log, rps, live, kept_skin)
    # ---- item fits (F-165 transform; borrow = another race's model for this variant) ---------
    fits_done, fits_skipped = 0, []
    fit_dir = Path('/workspace/project/logs/fit_cache')
    _asked('fit')
    for path, fit in (choices.get('fit') or {}).items():
        a = ix.meshes.get(path)
        cur = picks.mesh(path) if a else None
        if a is not None and cur is not None and fit.get('option') and fit['option'] != cur.key:
            fits_skipped.append(f'{path}: fit made for option {fit["option"]}, shipping {cur.key}')
            continue
        src_path = fit.get('borrow') or path
        base_opt = (ix.meshes.get(src_path).option_of(cur.sources[0]) if cur and ix.meshes.get(src_path) else None)
        f = (base_opt.files.get(src_path) if base_opt else None) or (manifest.get(src_path).file if manifest.get(src_path) else None) \
            or ms.stock_asset(src_path)
        sk = (base_opt.files.get(src_path[:-3] + '00.skin') if base_opt else None) or ms.stock_asset(src_path[:-3] + '00.skin')
        if f is None:
            fits_skipped.append(f'{path}: no file for {src_path}')
            continue
        import hashlib
        data = f.read_bytes()
        key = hashlib.sha1(data + repr(sorted((k, v) for k, v in fit.items() if k in ('dx', 'dy', 'dz', 'scale'))).encode()).hexdigest()[:16]
        fit_dir.mkdir(parents=True, exist_ok=True)
        out_m2 = fit_dir / f'{key}.m2'
        skin_out = None
        if not out_m2.exists():
            from lib import m2_vertex_shifter as shifter
            if 256 <= int.from_bytes(data[4:8], 'little') < 264:
                from lib import m2_tbc
                m2b, skins, _ = m2_tbc.convert(data)            # the shifter reads v264 headers
                tmp = fit_dir / f'{key}.v264.m2'
                tmp.write_bytes(m2b)
                (fit_dir / f'{key}00.skin').write_bytes(skins[0])
                shifter.transform_vertices(tmp, fit.get('dx', 0), fit.get('dy', 0), fit.get('dz', 0), fit.get('scale', 1),
                                           backup=False, output_path=out_m2)
                tmp.unlink()
            else:
                shifter.transform_vertices(f, fit.get('dx', 0), fit.get('dy', 0), fit.get('dz', 0), fit.get('scale', 1),
                                           backup=False, output_path=out_m2)
        if (fit_dir / f'{key}00.skin').exists():
            skin_out = fit_dir / f'{key}00.skin'
        manifest[path] = hc.Entry('fit', 'Q', 0, out_m2)
        sk_final = skin_out or sk
        if sk_final is not None:
            manifest[path[:-3] + '00.skin'] = hc.Entry('fit', 'Q', 0, sk_final)
        fits_done += 1
    report['fits'] = fits_done
    report['fits_skipped'] = fits_skipped
    report.update({'files': len(manifest), 'dropped': dropped, 'stock_copies': stock_copies,
                   'rows': len(wanted_rows)})
    return {'manifest': manifest, 'wanted_rows': wanted_rows, 'report': report,
            'why': {'files': {hc._arc(k): v for k, v in want.why.items()},
                    'rows': {f'{t} {" ".join(map(str, k))}': v for (t, k), v in wanted_rows.why.items()}}}


_MODEL_FILE_SUFFIX = re.compile(r'\d\d\.skin|\d{4}-\d\d\.anim')
_ALT_MODEL_BASE = 950000              # CreatureModelData ids of curate's per-display model copies (I-476)


def _alt_model(mp: str, src: str, o, mrow: dict, alt_models: dict, alt_paths: set, want: dict,
               wanted_rows: dict, layers: 'hd.Layers', srcs: dict, result: dict) -> int:
    """A display's own copy of the `src` option of mesh `mp` (I-476): the M2 + its skins/anims at
    <stem>_<src>.m2 (the client derives skin and anim names from the M2 path; type 0 textures are full
    paths and skins 11-13 resolve in the same folder, so nothing inside the file changes), and a
    CreatureModelData row copied from `mrow` naming it, on the next free id. One copy per (mesh, source)."""
    key = (mp, src)
    if key in alt_models:
        return alt_models[key][0]
    tag = re.sub(r'[^a-z0-9]', '', src.lower())
    stem = mp[:-3]
    new_mp = f'{stem}_{tag}.m2'
    for k, f in o.files.items():
        if k == mp:
            nk = new_mp
        elif k.startswith(stem) and _MODEL_FILE_SUFFIX.fullmatch(k[len(stem):]):
            nk = f'{stem}_{tag}{k[len(stem):]}'
        else:
            continue
        want[nk] = f
        alt_paths.add(nk)
    used = set()
    for name in ['stock', 'base']:
        used |= {k[0] for k in layers.state('creaturemodeldata', name)}
    used |= set(result['effective_dbc'][1])
    for s_ in srcs.values():
        used |= set(getattr(s_, 'cmd', None) or {})
    used |= {k[1][0] for k in wanted_rows if k[0] == 'creaturemodeldata'}
    # own block (950000+), clear of zep-models' hand-booked 900xxx sequence, so neither can take the other's next id
    new_id = max([int(u) for u in used if int(u) >= _ALT_MODEL_BASE] + [_ALT_MODEL_BASE - 1]) + 1
    nm = dict(mrow)
    nm['id'] = new_id
    nm['model_path'] = re.sub(r'(?i)(\.(?:mdx|m2))$', lambda m_: f'_{tag}{m_.group(1)}', str(mrow.get('model_path') or ''))
    wanted_rows[('creaturemodeldata', (new_id,))] = nm
    alt_models[key] = (new_id, new_mp)
    return new_id


def _repoint_model(did: int, cu: dict, layers: 'hd.Layers', srcs: dict, want: dict, wanted_rows: dict, ix):
    """An existing display's edit made on a model at another path (cu['path']): repoint the row the display
    ships to a CreatureModelData row naming that path (base / stock first, else the edit's source pack, whose
    row and files then ship too). None when the edit keeps the display's own model (or is a retail edit,
    which _retail_display handles), '' when repointed, else why not."""
    path = ms.norm(str(cu.get('path') or '')).replace('.mdx', '.m2')
    b = cu.get('base') or {}
    if not path or 'retail' in (b.get('sources') or []):
        return None
    row = wanted_rows.get(('creaturedisplayinfo', (did,))) or layers.state('creaturedisplayinfo', 'base').get((did,))
    if not row:
        return None
    mid = int(row.get('model_id') or 0)
    cur = next((r_ for r_ in [wanted_rows.get(('creaturemodeldata', (mid,)))] +
                [layers.state('creaturemodeldata', x).get((mid,)) for x in ['base', 'stock'] + list(srcs)] if r_), None)
    if cur and ms.norm(str(cur.get('model_path') or '')).replace('.mdx', '.m2') == path:
        return None
    sources = [x for x in (b.get('sources') or ['stock']) if x != 'retail'] or ['stock']
    mrow, msrc = None, None
    for x in ['base', 'stock'] + sources:
        mrow = next((r_ for r_ in layers.state('creaturemodeldata', x).values()
                     if ms.norm(str(r_.get('model_path') or '')).replace('.mdx', '.m2') == path), None)
        if mrow:
            msrc = x
            break
    if mrow is None:
        return f'no CreatureModelData row names {path}'
    if msrc not in ('base', 'stock'):
        wanted_rows[('creaturemodeldata', (int(mrow['id']),))] = dict(mrow)
    if path not in ix.stock and want.get(path) is None:
        files = next((ix._src_files(x) for x in sources if x != 'stock' and path in ix._src_files(x)), None)
        if files is None:
            return f'no source ships {path}'
        stem = path[:-3]
        for k, f in files.items():
            if k == path or (k.startswith(stem) and k.endswith(('.skin', '.anim'))):
                want.setdefault(k, f)
    row = dict(row)
    row['model_id'] = int(mrow['id'])
    wanted_rows[('creaturedisplayinfo', (did,))] = row
    return ''


# The picker's own CreatureDisplayInfo id block for displays it creates (layers.html NEW_DISPLAY_FIRST/LAST,
# ACI-407). Other tools take the live DBC's highest id + 1, so they never land below it; a character clone's
# bake row (CreatureDisplayInfoExtra) takes the display's own id when free, so it stays put between applies.
NEW_DISPLAY_IDS = range(800000, 900000)


def _new_display(did: int, cu: dict, layers: 'hd.Layers', result: dict, srcs: dict, want: dict,
                 wanted_rows: dict, ix, log) -> str:
    """A new CreatureDisplayInfo row for a display the picker created: a copy of the row its model was
    shown with (cu['base']['display'] - size, sound, scale, blood), on the new id, wearing the edit's
    skins / geosets (layer 3 applies those). A pack-only model brings its CreatureModelData row and
    files. '' when done, else why not."""
    path = ms.norm(str(cu.get('path') or ''))
    b = cu.get('base') or {}
    sources = [x for x in (b.get('sources') or ['stock']) if x != 'retail'] or ['stock']
    for name, rows in [('stock', layers.state('creaturedisplayinfo', 'stock')), ('base', layers.state('creaturedisplayinfo', 'base')),
                       ('live', result['effective_dbc'][0])] + [(n, s.cdi) for n, s in srcs.items()]:
        if (rows.get((did,)) if name in ('stock', 'base') else rows.get(did)):
            return f'display id {did} is already used by {name}'
    def blank():
        t = next(iter(layers.state('creaturedisplayinfo', 'stock').values()))
        t = {k: (0 if isinstance(v, (int, float)) else '') for k, v in t.items()}
        t.update({'id': did, 'creature_model_scale': 1.0, 'creature_model_alpha': 255})
        return t
    if 'retail' in (b.get('sources') or []):
        # a display created on a retail-only model (creature card "New display", or the creator's retail
        # rows): no stock display or model row to copy - a blank row and retail's own CreatureModelData
        from lib import retail
        fd = int(b.get('fdid') or 0)
        mrow = retail.model_data_row(fd) if fd else None
        if mrow is None:
            return f'retail has no CreatureModelData row for {path} (fdid {fd})'
        dp = {'option': b.get('option') or path, 'fdid': fd, 'skins': b.get('skins'), 'geosets': 0, 'scale': b.get('scale')}
        return _retail_display(did, dp, layers, result, srcs, want, wanted_rows, log, row=blank(), smodel=mrow)
    tpl_id = int(b.get('display') or 0)
    tpl, src = None, None
    for x in sources + ['base', 'stock']:
        r_ = layers.state('creaturedisplayinfo', x).get((tpl_id,)) if tpl_id else None
        if r_:
            tpl, src = r_, x
            break
    def model_row(rows_, mid_):
        r_ = rows_.get((mid_,))
        return r_ if r_ and ms.norm(str(r_.get('model_path') or '')).replace('.mdx', '.m2') == path else None
    mrow, msrc = None, None
    if tpl:
        mid = int(tpl.get('model_id') or 0)
        for x in ['base', src, 'stock']:
            mrow = model_row(layers.state('creaturemodeldata', x), mid)
            if mrow:
                msrc = x
                break
    if mrow is None:                                   # any row naming the model path
        for x in ['base', 'stock'] + sources:
            mrow = next((r_ for r_ in layers.state('creaturemodeldata', x).values()
                         if ms.norm(str(r_.get('model_path') or '')).replace('.mdx', '.m2') == path), None)
            if mrow:
                msrc = x
                break
    if mrow is None:
        return f'no CreatureModelData row names {path}'
    if tpl is None:
        tpl = blank()
    if msrc not in ('base', 'stock'):
        wanted_rows[('creaturemodeldata', (int(mrow['id']),))] = dict(mrow)
    if path not in ix.stock and want.get(path) is None:
        files = next((ix._src_files(x) for x in sources if x != 'stock' and path in ix._src_files(x)), None)
        if files is None:
            return f'no source ships {path}'
        stem = path[:-3]
        for k, f in files.items():
            if k == path or (k.startswith(stem) and k.endswith(('.skin', '.anim'))):
                want.setdefault(k, f)
    row = dict(tpl)
    row['id'] = did
    row['model_id'] = int(mrow['id'])
    ext = int(tpl.get('extended_display_info_id') or 0)
    row['extended_display_info_id'] = 0
    if ext:
        # a character model draws its bake row: the clone gets its OWN copy (a later edit to the original's
        # hair / outfit must not reach it), on the display's own id when free (picker block), else the
        # highest CreatureDisplayInfoExtra id + 1
        x = None
        for name in [src, 'base', 'stock']:
            x = layers.state('creaturedisplayinfoextra', name).get((ext,)) if name else None
            if x:
                break
        if x is None:
            return f'display {tpl_id} names bake row {ext}, which no source has'
        used = set()
        for name in ['stock', 'base']:
            used |= {k[0] for k in layers.state('creaturedisplayinfoextra', name)}
        used |= set(result.get('effective_char_dbc', ({},))[0])
        used |= {k[1][0] for k in wanted_rows if k[0] == 'creaturedisplayinfoextra'}
        for s_ in srcs.values():
            used |= set(getattr(s_, 'cdx', None) or {})
        nx = did if did in NEW_DISPLAY_IDS and did not in used else max(used) + 1
        x = dict(x)
        x['id'] = nx
        wanted_rows[('creaturedisplayinfoextra', (nx,))] = x
        row['extended_display_info_id'] = nx
    wanted_rows[('creaturedisplayinfo', (did,))] = row
    return ''


def _recipe_flag(rec, flag: str) -> bool:
    return any(r.get(flag) for r in (rec if isinstance(rec, list) else [rec]))


def _retroport_swap(manifest: dict, wanted_rows: dict, base_cdi: dict, base_cmd: dict, ix, report: dict,
                    log=print, rps: Optional[dict] = None, live: Optional[dict] = None,
                    kept_skin: Optional[Dict[str, Path]] = None) -> None:
    """lib/retroport: where the shipped .m2 is a pack's RETROPORT of the current retail model (same vertices,
    no added animations), ship our WXL conversion of retail's model instead (.m2 / .skin / .anim at the
    same path: retail's particle blends and gravity, every LOD) and keep the pack's skins and display rows.
    Each display on that model gets geosets that draw on retail's full mesh what the pack's trimmed mesh
    drew (retroport.retroport_nibbles)."""
    from lib import retroport as rp, retail
    from lib import hd_curate_fixes as hcf
    rps, live = rps or {}, live or {}
    def _translate(path, info, pack_skin, rows_too) -> int:
        """The pack's rows were written for its trimmed mesh: give every display on `path` (the wanted rows and
        rows_too) geosets that draw the same on retail's full mesh. -> rows changed"""
        pmesh = rp.mesh_variants(pack_skin.read_bytes()) if pack_skin is not None else {}
        rmesh = retail.mesh_geosets(info['fdid'])
        mids = {k for k, r in base_cmd.items() if ms.norm(str(r.get('model_path') or '')).replace('.mdx', '.m2') == path}
        mids |= {k for (t, k), r in wanted_rows.items() if t == 'creaturemodeldata' and r and
                 ms.norm(str(r.get('model_path') or '')).replace('.mdx', '.m2') == path}
        n = 0
        for key in (set(rows_too) | {k for t, k in wanted_rows if t == 'creaturedisplayinfo'}) if rmesh else ():
            row = wanted_rows.get(('creaturedisplayinfo', key)) or base_cdi.get(key)
            if not row or (int(row.get('model_id') or 0),) not in mids:
                continue
            cg = int(row.get('creature_geoset_data') or 0)
            new_cg = retail.pack_nibbles(rp.retroport_nibbles(cg, pmesh, rmesh))
            if new_cg != cg:
                wanted_rows[('creaturedisplayinfo', key)] = dict(row, creature_geoset_data=new_cg)
                n += 1
        return n

    # a conversion that ships already stays; rows a pick wrote again for its pack still need the translation
    for path, sk in sorted((kept_skin or {}).items()):
        _translate(path, rps[path], sk, ())
    # ... and a recipe written for it since then (or changed) is applied
    for path in sorted(hcf.recipes()):
        e = manifest.get(path)
        if e is None or e is not live.get(path) or e.zpak.split('+')[0] != 'retail-retroport' or path not in rps:
            continue
        try:
            conv = retail.convert(path, log=lambda *a: None, fdid=rps[path]['fdid'] if rps[path].get('retail_path') else None)
            fx = hcf.fixed(path, conv[path].read_bytes(), log) if conv and path in conv else None
        except Exception as ex:
            log(f'  {path}: the live conversion stays, its recipe could not run: {str(ex)[:120]}')
            continue
        if fx and fx[0] != e.file.read_bytes():
            out_f = Path('/workspace/project/logs/curate_fixed') / path
            out_f.parent.mkdir(parents=True, exist_ok=True)
            out_f.write_bytes(fx[0])
            manifest[path] = hc.Entry('retail-retroport+fixed', 'Q', 0, out_f)
            report.setdefault('fixed', []).append(path)
    report['retroports'], report['retroport_failed'] = [], {}
    for path, info in sorted(rps.items()):
        e = manifest.get(path)
        if e is None or e is live.get(path) or e.zpak.split('+')[0] not in info['sources']:      # '<pack>+fixed': a particle recipe's output
            continue                                   # the shipped file is stock / another pack / ours
        stem = path[:-3]
        old_skin = manifest.get(stem + '00.skin')
        try:
            files = retail.convert(path, log=lambda *a: None, fdid=info['fdid'] if info.get('retail_path') else None)
        except Exception as ex:                        # never lose the pack's working file over it
            files, why = None, str(ex)[:120]
        if not files or path not in files:
            report['retroport_failed'][path] = 'convert failed' if files is None else 'no model in conversion'
            continue
        ov = retail.skin00_overflow(files, path)
        if ov:
            report['retroport_failed'][path] = f'conversion skin00 has {ov:,} indices > 65,535 (I-392: later parts empty in game); the pack file ships'
            continue
        for k in [k for k in manifest if k.startswith(stem) and k.endswith(('.skin', '.anim'))
                  and k[len(stem):len(stem) + 1].isdigit() and k not in files]:
            manifest.pop(k)                            # the pack's LOD / anim files retail's conversion replaces
        from lib import hd_curate_fixes as hcf
        for k, f in files.items():
            if k.endswith(('.m2', '.skin', '.anim')):
                manifest[k] = hc.Entry('retail-retroport', 'Q', 0, f)
                # a recipe written for OUR conversion (its base_sha256 is the converted file) applies to it:
                # recipes on the pack file never reach it (I-490 portrait cameras: tyrande, snakeloa)
                fx = hcf.fixed(k, f.read_bytes(), log) if k.endswith('.m2') else None
                if fx:
                    out_f = Path('/workspace/project/logs/curate_fixed') / k
                    out_f.parent.mkdir(parents=True, exist_ok=True)
                    out_f.write_bytes(fx[0])
                    manifest[k] = hc.Entry('retail-retroport+fixed', 'Q', 0, out_f)
                    if k not in report.setdefault('fixed', []):
                        report['fixed'].append(k)
            elif k.endswith('.blp') and k not in manifest and k not in ix.stock:
                # retail's hardcoded textures (particle / FX, named in TXID) - without them the emitters
                # draw untextured quads (creature/imp2 fel fire); the pack's same-named skins still win
                manifest[k] = hc.Entry('retail-retroport', 'Q', 0, f)
        nfix = _translate(path, info, old_skin.file if old_skin is not None else None, base_cdi)
        src = e.zpak.split('+')[0]
        report['retroports'].append([path, src, nfix, info.get('extra_verts', {}).get(src, 0),
                                     info.get('added_anims', {}).get(src, [])])
    log(f"  retroports: {len(report['retroports']):,} pack models ship retail's conversion "
        f"({sum(x[2] for x in report['retroports']):,} display geosets translated, "
        f"{len(report['retroport_failed']):,} kept the pack file)")


RETAIL_SIZES = Path(__file__).resolve().parents[2] / 'zpaks' / 'zep-hd-curated' / 'retail_model_sizes.json'


def _sized_row(tp: str, fd: int, smodel: dict) -> dict:
    """The stock model row a retail remaster copies, corrected for a mesh retail built at another size (retail then
    evens it out in its own display scales, which we do not take). retail_model_sizes.json: {path: {scale}} = classic
    height / retail height in Stand. The client and the server multiply the box, collision, mount height, footprint and
    attached effects by model_scale, so those are divided by it (the box is retail's own) and stay as they were."""
    s = float(((json.loads(RETAIL_SIZES.read_text()) if RETAIL_SIZES.exists() else {}).get(tp) or {}).get('scale') or 0)
    row = dict(smodel)
    if not s:
        return row
    from lib import retail
    own = retail.model_data_row(fd) or {}
    row['model_scale'] = round(float(row.get('model_scale') or 1) * s, 4)
    for k in ('collision_width', 'collision_height', 'mount_height', 'footprint_texture_length',
              'footprint_texture_width', 'attached_effect_scale'):
        row[k] = round(float(row.get(k) or 0) / s, 4)
    row.update({k: round(v, 6) for k, v in own.items() if k.startswith('geo_box_')})
    return row


def _retail_display(did: int, dp: dict, layers: hd.Layers, result: dict, srcs: dict,
                    want: Dict[str, Optional[Path]], wanted_rows: dict, log=print,
                    row: Optional[dict] = None, smodel: Optional[dict] = None) -> str:
    """Display `did` -> the retail model dp['option'] (converted the WXL way at its OWN path) as
    a new CreatureModelData row on the retail id (a copy of the display's stock model row: a
    remaster keeps the classic size and collision, _sized_row), wearing the picked retail skins dp['skins']
    as retail_<fdid>.blp beside the model. A display we create passes its own `row` and `smodel`
    (retail's model row) instead of the stock ones. '' when done, else why not."""
    from lib import retail
    tp = ms.norm(str(dp.get('option') or ''))
    by_path, _ = retail.listfile()
    fd = by_path.get(tp, 0)
    if not fd or (dp.get('fdid') and int(dp['fdid']) != fd):
        return f'{tp} is not a retail model file (fdid {dp.get("fdid")})'
    srow = row or layers.state('creaturedisplayinfo', 'stock').get((did,))
    if not srow:
        return 'not a stock display'
    smodel = smodel or layers.state('creaturemodeldata', 'stock').get((int(srow.get('model_id') or 0),))
    if not smodel:
        return 'stock display has no model row'
    mid = retail.model_data_id(fd)
    if not mid:
        return f'retail has no CreatureModelData row for {fd}'
    # the retail id must be free: any row already there must be this same model. A picker-only pack's rows do not
    # ship, so they hold no id (wotlkhdclient-2026-10 has a warhorse on 4011, retail's moltengiant: ACI-395); a
    # row of one that a pick did ship is in wanted_rows
    for name, rows in [('stock', layers.state('creaturemodeldata', 'stock')), ('base', layers.state('creaturemodeldata', 'base')),
                       ('live', result['effective_dbc'][1]), ('another pick', wanted_rows)] + \
                      [(n, s.cmd) for n, s in srcs.items() if s.kind != 'library' or s.enabled]:
        r_ = rows.get(('creaturemodeldata', (mid,))) if rows is wanted_rows else \
            rows.get((mid,)) if name in ('stock', 'base') else rows.get(mid)
        if r_ and ms.norm(str(r_.get('model_path') or '')).replace('.mdx', '.m2') != tp:
            return f'CreatureModelData {mid} is taken by {name} ({r_.get("model_path")})'
    files = retail.convert(tp, log)
    if not files or tp not in files:
        return f'convert failed for {tp}'
    for k, f in files.items():
        want[k] = f
    mrow = dict(wanted_rows.get(('creaturemodeldata', (mid,))) or _sized_row(tp, fd, smodel))
    mrow['id'] = mid
    mrow['model_path'] = tp[:-3].replace('/', '\\') + '.mdx'
    wanted_rows[('creaturemodeldata', (mid,))] = mrow
    row = dict(srow if row else wanted_rows.get(('creaturedisplayinfo', (did,))) or layers.state('creaturedisplayinfo', 'base').get((did,)) or srow)
    row['model_id'] = mid
    mdir = tp.rsplit('/', 1)[0]
    raw = list(dp.get('skins') or [])[:3] + [0, 0, 0]
    # a retroport pack's skin ('pack:<source>:<path>', lib/retroport): it fits retail's model as it is and
    # ships under its own name beside the converted model
    skins = [0 if isinstance(x, str) else int(x or 0) for x in raw]
    for i in range(3):
        name = ''
        if isinstance(raw[i], str) and raw[i].startswith('pack:'):
            _, src, ppath = raw[i].split(':', 2)
            f = srcs[src].assets.get(ppath) if src in srcs else None
            if f is None:
                return f'pack skin {raw[i]} not available'
            name = ppath.rsplit('/', 1)[-1][:-4]
            want[f'{mdir}/{name}.blp'] = f
            row[f'texture_variation_{i + 1}'] = name
            continue
        if skins[i]:
            f = retail.texture_file(skins[i])
            if f is None:
                return f'retail skin {skins[i]} not available'
            name = f'retail_{skins[i]}'
            want[f'{mdir}/{name}.blp'] = f
        row[f'texture_variation_{i + 1}'] = name
    # no explicit geosets: what retail's displays wearing this skin set draw (retail hides an unset group,
    # 3.3.5 would draw every variant - retail.to_335_nibbles)
    row['creature_geoset_data'] = int(dp.get('geosets') or 0) or retail.pack_nibbles(retail.set_nibbles(fd, skins[:3]))
    if dp.get('scale'):
        row['creature_model_scale'] = float(dp['scale'])
    wanted_rows[('creaturedisplayinfo', (did,))] = row
    return ''


_custom_memo: Dict[str, bool] = {}


def _ours_custom(path: str, under) -> bool:
    """Does one of our enabled zpaks ship its own art at `path` (not a byte copy of the stock file)?"""
    if under is None:
        return False
    k = str(under.file)
    if k not in _custom_memo:
        st = ms.stock_asset(path.lower())
        _custom_memo[k] = st is None or not hc._same(under.file, st)
    return _custom_memo[k]


def ai_owner(f: Path) -> str:
    sp = str(f)
    if '/zpaks/' in sp:
        return sp.split('/zpaks/', 1)[1].split('/', 1)[0]
    if '/Asset Library/COMMUNITY/' in sp:
        import json as _j
        d = sp.split('/Asset Library/COMMUNITY/', 1)[1].split('/', 1)[0]
        try:
            return _j.loads((ms.COMMUNITY_LIBRARY / d / 'source.json').read_text()).get('name', d)
        except (OSError, ValueError):
            return d
    return 'unknown'
