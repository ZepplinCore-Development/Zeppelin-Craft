"""zep world zone-audio: per-area and per-WMO music audit from the served MPQs (ACI-567)."""
import collections

import click


@click.command('zone-audio')
@click.argument('zone', type=int)
@click.option('--map-dir', 'map_dirs', multiple=True, default=('Azeroth',), show_default=True,
              help='Client map directory whose ADTs are scanned for WMOs (repeatable, e.g. '
                   'GilneasPhase1 for a terrain swap).')
@click.option('--no-wmo', is_flag=True, help='Areas only (skip the WMO scan; it extracts every '
                                             'placed WMO group, minutes on a cold cache).')
@click.option('--all-groups', is_flag=True, help='List every WMO group, not only problem ones.')
def zone_audio(zone, map_dirs, no_wmo, all_groups):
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

    Cache: Zeppelin-Tools/zone-audio-cache (keyed by archive size+mtime; safe to delete).
    """
    from lib.zone_audio import Audit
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
