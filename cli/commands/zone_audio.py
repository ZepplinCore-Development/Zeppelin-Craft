"""zep world zone-audio: per-area and per-WMO music audit from the served MPQs (ACI-567)."""
import collections

import click


@click.command('zone-audio')
@click.argument('zone', type=int, required=False)
@click.option('--map-dir', 'map_dirs', multiple=True, default=('Azeroth',), show_default=True,
              help='Client map directory whose ADTs are scanned for WMOs (repeatable, e.g. '
                   'GilneasPhase1 for a terrain swap).')
@click.option('--no-wmo', is_flag=True, help='Areas only (skip the WMO scan; it extracts every '
                                             'placed WMO group, minutes on a cold cache).')
@click.option('--all-groups', is_flag=True, help='List every WMO group, not only problem ones.')
@click.option('--all-sounds', is_flag=True, help='Instead of a zone: every SoundEntries row in the '
                                               'served DBC whose files resolve in no archive. Exit 1 '
                                               'when one of OURS is broken.')
@click.option('--include-stock', is_flag=True, help='With --all-sounds: also list rows unchanged '
                                                  'from stock 3.3.5a (Blizzard\'s own gaps).')
@click.option('--replaced-wmos', is_flag=True, help='Instead of a zone: served WMOs at a stock path '
                                                  'whose wmoID/groupIDs no longer match the stock '
                                                  'WMOAreaTable rows (HD re-exports).')
@click.option('--fix', is_flag=True, help='With --replaced-wmos: refused (see below); prints the fix route.')
@click.option('--stamp-curated', is_flag=True, help='With --replaced-wmos: stamp the stock WMOAreaTable ids '
              'into zep-hd-curated parsed-assets (what PATCH-Q packs) and refresh curate_manifest.json; '
              'then `zep build patch-mpq -p Q --build`. `zep model curate --apply` does this itself.')
@click.option('--hd-rows', is_flag=True, help='With --replaced-wmos: write WMOAreaTable rows keyed on the '
                                            'HD ids (zep-legacy/dbc/[I-567]_wmoareatable.sql).')
def zone_audio(zone, map_dirs, no_wmo, all_groups, all_sounds, include_stock, replaced_wmos, fix, hd_rows,
               stamp_curated):
    """What zone music / intro / ambience the client plays in ZONE and its subareas,
    and inside every WMO placed on its tiles, decoded from the SERVED MPQs.

    \b
    Rules the client follows (wowdecomp AreaList.cpp / SoundInterface2ZoneSounds.cpp):
      * outdoors: area value, else the PARENT area's (one level); a WMO you stand in
        overrides with a non-zero group/root WMOAreaTable value
      * indoors (group flag 0x2000): WMOAreaTable group row, else root row, NOTHING else:
        a WMO with no rows is silent inside ("music cuts when I walk in")
      * a ZoneMusic id with no row = silence; a SoundEntries '.wav' whose file only
        ships as '.ogg' = silence (3.3.5a opens the exact name)
      * music is intermittent by design: silence_min-max seconds between tracks

    \b
    Problem lines:
      SILENT INSIDE  indoor group resolves to no music; 'cata N' = what 4.3.4 plays there
      NO ROWS        the WMO id has no WMOAreaTable row at all (all interiors silent)

    \b
    Examples:
      zep world zone-audio 4714                       # Gilneas + subareas + WMOs on map 0
      zep world zone-audio 4714 --map-dir GilneasPhase1 --map-dir GilneasPhase2
      zep world zone-audio 4720 --no-wmo              # Lost Isles areas only
      zep world zone-audio --all-sounds               # every broken SoundEntries row we ship
      zep world zone-audio --replaced-wmos [--fix]    # HD WMOs that lost the stock rows

    \b
    --all-sounds: a file counts as shipped when its name (doubled/leading backslashes
    collapsed) is in any archive of the chain. 'try X' = the same name with another audio
    extension DOES ship: fix the row's name (UPDATE in the owning zpak), never rename the
    asset. Stock-identical rows are Blizzard's gaps and are hidden by default.

    \b
    --replaced-wmos: WMOAreaTable keys on (MOHD wmoID, name set, MOGP groupID). An HD
    re-export at a stock path carries retail ids, so the stock rows stop matching: the
    interior goes silent and subzone names ("Splintertree Post") vanish, or the id
    COLLIDES with another stock WMO and plays its rows.
      --hd-rows  writes rows keyed on the HD ids that mirror the stock rows (groups
                 mapped by stock id, else name+indoor bit, else indoor bit in order;
                 root minimap bits 0x19 dropped) for every HD id that is unique and
                 collides with nothing. Re-run after HD curation re-picks a building,
                 then `zep dbc edit modify` the file and build PATCH-Z.
      --fix      REFUSED: a stamped WMO copy in a PATCH-Z zpak trips the Q-SHADOW gate
                 (zpak_yield.json can only say "PATCH-Q wins"). Colliding/shared ids
                 need the stock ids stamped by HD curation while PATCH-Q is built.

    Cache: Zeppelin-Tools/zone-audio-cache (keyed by archive size+mtime; safe to delete).
    """
    from lib.zone_audio import Audit
    if all_sounds:
        return _all_sounds(Audit(), include_stock)
    if replaced_wmos and stamp_curated:
        return _stamp_curated()
    if replaced_wmos:
        return _replaced_wmos(Audit(), fix, hd_rows)
    if zone is None:
        raise click.UsageError('ZONE is required (or use --all-sounds)')
    a = Audit()
    click.echo('== Areas (outdoor resolution) ==')
    for r in a.area_rows(zone):
        click.echo('%5d %-28s music(%-6s) %-40s intro %-28s amb %s%s' % (
            r['id'], r['name'][:28], r['src'], r['music'], r['intro'], r['amb'],
            ('  [%s]' % r['cata']) if r['cata'] else ''))
        for p in r['problems']:
            click.echo('        ! ' + p)
    if no_wmo:
        return
    for md in map_dirs:
        click.echo('\n== WMOs placed on %s tiles of zone %d ==' % (md, zone))
        rows = a.wmo_rows(md, zone)
        per = collections.OrderedDict()
        for g in rows:
            per.setdefault((g['wmo'], g['ns']), []).append(g)
        silent_total = 0
        for (wmo, ns), gs in per.items():
            if 'error' in gs[0]:
                click.echo('  %s: %s' % (wmo, gs[0]['error']))
                continue
            ins = [g for g in gs if g['inside']]
            silent = [g for g in ins if not g['zm'] or g['zm'] not in a.ZM]
            silent_total += len(silent)
            tag = '' if gs[0]['rows'] or not ins else '  NO ROWS'
            if silent or all_groups or tag:
                click.echo('  %s ns%d wmo_id %d (%s, %d placement(s)): %d groups, %d inside, %d silent inside%s' % (
                    wmo.split('\\')[-1], ns, gs[0]['wid'], gs[0]['archive'], len(gs[0]['tiles']),
                    len(gs), len(ins), len(silent), tag))
            for g in gs:
                if all_groups or g in silent:
                    m, _ = a.music(g['zm'])
                    click.echo('      grp %3d id %6d %s %s%s' % (
                        g['group'], g['gid'], 'inside ' if g['inside'] else 'outside', m,
                        ('  cata %s' % g['cata_zm']) if g['cata_zm'] is not None else ''))
        click.echo('  %d WMOs, %d groups, %d indoor groups silent' % (len(per), len(rows), silent_total))


def _all_sounds(a, include_stock):
    rows = a.all_sounds()
    ours = [r for r in rows if not r['stock']]
    for r in rows:
        if r['stock'] and not include_stock:
            continue
        click.echo('%6d %-36s %s  %s' % (r['id'], r['name'][:36], 'STOCK' if r['stock'] else 'OURS ',
                                         ', '.join(r['owner']) or '(no zpak SQL)'))
        for slot, p, alt in r['missing']:
            click.echo('         file_%-2d %s%s' % (slot, p, ('  -> try ' + alt.split('\\')[-1]) if alt else '  (no variant ships)'))
    click.echo('%d rows with unresolved files: %d ours, %d stock-identical%s' % (
        len(rows), len(ours), len(rows) - len(ours), '' if include_stock else ' (hidden, --include-stock)'))
    if ours:
        raise SystemExit(1)


def _replaced_wmos(a, fix, hd_rows):
    import os
    from lib.zone_audio import ReplacedWmos, hd_id_rows
    rw = ReplacedWmos(a)
    plans = rw.find()
    for p in plans:
        click.echo('%s (%s): stock wmoID %d (%d rows) served %d%s' % (
            p['key'], p['archive'], p['stock_wid'], p['stock_rows'], p['served_wid'],
            '  COLLIDES with another WMO\'s rows' if p['collide'] else ''))
        for _kind, _path, what in p['changes']:
            click.echo('    ' + what)
    click.echo('%d served WMOs replace a stock WMO with different area-table ids' % len(plans))
    if fix:
        click.echo('\n--fix refused: WMO copies in a PATCH-Z zpak shadow PATCH-Q files (Q-SHADOW gate; '
                   'zpak_yield.json only records "PATCH-Q wins"). Follow-up: stamp the stock wmoID and '
                   'mapped groupIDs in HD curation (hd_curate_v2) while PATCH-Q is built; until then '
                   'use --hd-rows for the ids a DBC row can fix.')
    if hd_rows:
        rows, skipped = hd_id_rows(rw, plans)
        out = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'zpaks', 'zep-legacy',
                                            'dbc', '[I-567]_wmoareatable.sql'))
        esc = lambda v: "'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'"
        L = ['-- [I-567] WMOAreaTable rows keyed on HD-pack WMO ids (PATCH-Q curated buildings).',
             '-- GENERATED by `zep world zone-audio --replaced-wmos --hd-rows`; re-run it, do not hand-edit.',
             '-- The HD re-export of a stock building carries its retail MOHD wmoID/groupIDs, so the',
             '-- stock rows (music, ambience, subzone names) never matched and the interior was silent.',
             '-- These rows mirror the stock rows onto the HD ids; root rows drop minimap bits 0x19.',
             '-- Not fixable here (HD id collides or is shared): ' + ('; '.join(skipped) or 'none'),
             '-- -> needs the stock ids stamped by HD curation (PATCH-Q).', '',
             'DELETE FROM wmoareatable WHERE id BETWEEN 92500 AND 92699;', '']
        cols = ['id', 'wmo_id', 'name_set_id', 'wmo_group_id', 'sound_provider_pref',
                'sound_provider_pref_underwater', 'ambience_id', 'zone_music', 'intro_sound', 'flags',
                'area_table_id', 'name_enus']
        for r in rows:
            L.append('-- ' + r['src'])
            L.append('INSERT INTO wmoareatable SET\n' + ',\n'.join(
                '  `%s` = %s' % (c, esc(r[c]) if c == 'name_enus' else r[c]) for c in cols)
                + ',\n  `name_flags` = 16712190;')
            L.append('')
        with open(out, 'w') as f:
            f.write('\n'.join(L))
        click.echo('\nwrote %d rows -> %s' % (len(rows), out))
        for s_ in skipped:
            click.echo('  not fixable by a DBC row: ' + s_)


def _stamp_curated():
    """ACI-567: stamp stock WMOAreaTable ids into zep-hd-curated's HD building copies and
    update their sha1 in curate_manifest.json, so PATCH-Q ships them and the Q-SHADOW gate
    compares against the bytes PATCH-Q really packs."""
    import json
    import os
    from pathlib import Path
    from lib.zone_audio import stamp_curated_wmos
    from lib.hd_curate import _sha1
    zdir = Path(os.path.dirname(__file__)).parent.parent / 'zpaks' / 'zep-hd-curated'
    pa = zdir / 'mpq' / 'parsed-assets'
    stamped = stamp_curated_wmos(pa, log=click.echo)
    mf = zdir / 'curate_manifest.json'
    if stamped and mf.is_file():
        m = json.loads(mf.read_text())
        n = 0
        for rel in stamped:
            key = rel.replace(os.sep, '/').upper()
            if key in m['files']:
                m['files'][key][1] = _sha1(pa / rel)
                n += 1
        mf.write_text(json.dumps(m, indent=0, separators=(',', ':')))
        click.echo('curate_manifest.json: %d sha1 updated' % n)
    click.echo('%d file(s) stamped in %s; next: zep build patch-mpq -p Q --build' % (len(stamped), pa))
