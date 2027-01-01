"""
Terrain validation commands for Zeppelin-Craft CLI.

Detects creature and gameobject spawns that are underground or
inaccessible due to terrain height changes.

Commands:
    zep world terrain check    Scan spawns against terrain heightmaps
    zep world terrain fix      Generate SQL to fix underground spawns
"""

import json
import math
import re
import shlex
import sys
from pathlib import Path

import click

from commands.sql import run_mysql_query
from lib.terrain_reader import MapHeightReader, INVALID_HEIGHT
from lib.dbc_utils import run_sql as run_dbc_query, DBCConfig


# Default maps directory
MAPS_DIR = Path('/workspace/project/data/maps')
MMAPS_DIR = Path('/workspace/project/data/mmaps')
MMAP_QUERY_BIN = Path(__file__).parent.parent / 'lib' / 'navmesh_checker' / 'mmap_query'

# Issue ID for all terrain/off-mesh fix SQL files
TERRAIN_ISSUE_ID = 'I-170'


def _run_navmesh_check(results: list, mmaps_dir: str) -> None:
    """Batch-check results against navmesh via mmap_query subprocess.

    Adds 'navmesh' key to each result dict: 'ON_MESH', 'OFF_MESH', or 'N/A'.
    """
    import subprocess

    if not MMAP_QUERY_BIN.exists():
        raise click.ClickException(
            f"mmap_query not found at {MMAP_QUERY_BIN}\n"
            f"Build it: cd {MMAP_QUERY_BIN.parent} && ./build.sh")

    # Build stdin batch
    stdin_lines = []
    for r in results:
        stdin_lines.append(f"{r['map']} {r['x']:.4f} {r['y']:.4f} {r['z']:.4f}")
    stdin_lines.append("QUIT")

    proc = subprocess.run(
        [str(MMAP_QUERY_BIN), mmaps_dir],
        input='\n'.join(stdin_lines),
        capture_output=True, text=True, timeout=120)

    if proc.returncode != 0:
        click.echo(f"  mmap_query error: {proc.stderr.strip()}", err=True)
        for r in results:
            r['navmesh'] = 'N/A'
        return

    # Parse output lines — same order as input
    # Format: <mapId> <x> <y> <z> <ON_MESH|OFF_MESH> <dist> <zDiff> <meshX> <meshY> <meshZ> <slope>
    out_lines = proc.stdout.strip().split('\n') if proc.stdout.strip() else []
    for i, r in enumerate(results):
        if i < len(out_lines):
            parts = out_lines[i].split()
            if len(parts) >= 11:
                r['navmesh'] = parts[4]     # ON_MESH or OFF_MESH
                r['mesh_dist'] = float(parts[5])
                r['mesh_z_diff'] = float(parts[6])
                r['mesh_x'] = float(parts[7])
                r['mesh_y'] = float(parts[8])
                r['mesh_z'] = float(parts[9])
                r['mesh_slope'] = float(parts[10])
            elif len(parts) >= 10:
                r['navmesh'] = parts[4]
                r['mesh_dist'] = float(parts[5])
                r['mesh_z_diff'] = float(parts[6])
                r['mesh_x'] = float(parts[7])
                r['mesh_y'] = float(parts[8])
                r['mesh_z'] = float(parts[9])
                r['mesh_slope'] = 0.0
            else:
                r['navmesh'] = 'N/A'
                r['mesh_dist'] = -1.0
                r['mesh_z_diff'] = 0.0
                r['mesh_x'] = r['x']
                r['mesh_y'] = r['y']
                r['mesh_z'] = r['z']
                r['mesh_slope'] = 0.0
        else:
            r['navmesh'] = 'N/A'
            r['mesh_dist'] = -1.0
            r['mesh_slope'] = 0.0


def _get_dbc_config():
    """Get DBC config from .env file."""
    env_path = Path(__file__).parent.parent / '.env'
    return DBCConfig.from_env(env_path)


def _dbc_query(sql: str):
    """Run a read-only query against the live DBC database."""
    config = _get_dbc_config()
    return run_dbc_query(sql, config, config.live)


# Open-world continents where terrain validation is relevant
CONTINENT_MAPS = [
    (0, 'Eastern Kingdoms'),
    (1, 'Kalimdor'),
    (530, 'Outland'),
    (571, 'Northrend'),
]


def _pick_zone() -> str:
    """Two-step interactive zone picker: continent → zone, using TerminalMenu."""
    try:
        from simple_term_menu import TerminalMenu
    except ImportError:
        raise click.ClickException(
            "Install simple-term-menu for interactive selection, "
            "or use --zone <name> directly")

    # Step 1: Pick continent
    continent_entries = [f"  {name}" for _, name in CONTINENT_MAPS]
    continent_entries.append("  [Cancel]")

    menu = TerminalMenu(
        continent_entries,
        title="\n  Select Continent:\n",
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    idx = menu.show()

    if idx is None or idx == len(CONTINENT_MAPS):
        raise click.Abort()

    selected_map_id, selected_map_name = CONTINENT_MAPS[idx]

    # Step 2: Query zones for this continent
    ok, output = _dbc_query(
        f"SELECT id, name_enus FROM areatable "
        f"WHERE zone_id = 0 AND map_id = {selected_map_id} "
        f"ORDER BY name_enus"
    )
    if not ok or not output:
        raise click.ClickException(f"Failed to query zones for {selected_map_name}")

    lines = output.strip().split('\n')
    if len(lines) < 2:
        raise click.ClickException(f"No zones found for {selected_map_name}")

    zones = []
    for line in lines[1:]:
        parts = line.split('\t')
        if len(parts) >= 2:
            zones.append((int(parts[0]), parts[1]))

    zone_entries = [f"  {name}" for _, name in zones]
    zone_entries.append("  [Back]")

    menu = TerminalMenu(
        zone_entries,
        title=f"\n  Select Zone — {selected_map_name}:\n",
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    idx = menu.show()

    if idx is None or idx == len(zones):
        # Back — restart from continent selection
        return _pick_zone()

    return zones[idx][1]


SPAWN_TYPE_CHOICES = [
    ('both', 'Creatures & Gameobjects'),
    ('creature', 'Creatures only'),
    ('gameobject', 'Gameobjects only'),
]


def _pick_spawn_type() -> str:
    """Interactive spawn type picker using TerminalMenu."""
    try:
        from simple_term_menu import TerminalMenu
    except ImportError:
        raise click.ClickException(
            "Install simple-term-menu for interactive selection, "
            "or use --type <creature|gameobject|both> directly")

    entries = [f"  {label}" for _, label in SPAWN_TYPE_CHOICES]
    entries.append("  [Cancel]")

    menu = TerminalMenu(
        entries,
        title="\n  Select Spawn Type:\n",
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    idx = menu.show()

    if idx is None or idx == len(SPAWN_TYPE_CHOICES):
        raise click.Abort()

    return SPAWN_TYPE_CHOICES[idx][0]


def _resolve_zone(zone_name: str, reader=None):
    """Resolve a zone name to area IDs, map ID, and coordinate bounding box.

    Flow:
      1. Look up zone by name in DBC areatable
      2. Find all child sub-areas
      3. Scan .map grid files to find which grids contain the zone's area IDs
      4. Compute a world-coordinate bounding box from those grids

    The bounding box allows the SQL query to pre-filter spawns by coordinates,
    so we don't have to pull the entire continent and filter in Python.

    Returns (map_id, area_ids_set, bbox_dict_or_none) or raises click.ClickException.
    bbox_dict: {'min_x': float, 'max_x': float, 'min_y': float, 'max_y': float}
    """
    # Find the zone by name (exact match first, then partial)
    safe_name = zone_name.replace("'", "''")
    ok, output = _dbc_query(
        f"SELECT id, name_enus, map_id FROM areatable "
        f"WHERE name_enus LIKE '{safe_name}' AND zone_id = 0"
    )
    if not ok or not output or len(output.strip().split('\n')) < 2:
        # Try partial match
        ok, output = _dbc_query(
            f"SELECT id, name_enus, map_id FROM areatable "
            f"WHERE name_enus LIKE '%{safe_name}%' AND zone_id = 0"
        )

    if not ok:
        raise click.ClickException(f"DBC query failed: {output}")
    if not output:
        raise click.ClickException(f"Zone not found: '{zone_name}'")

    lines = output.strip().split('\n')
    if len(lines) < 2:
        raise click.ClickException(f"Zone not found: '{zone_name}'")

    # If multiple matches, show them
    if len(lines) > 2:
        click.echo("Multiple zones match:", err=True)
        for line in lines[1:]:
            parts = line.split('\t')
            click.echo(f"  [{parts[0]}] {parts[1]} (map {parts[2]})", err=True)
        raise click.ClickException(
            "Ambiguous zone name. Use a more specific name.")

    parts = lines[1].split('\t')
    zone_id = int(parts[0])
    zone_display = parts[1]
    map_id = int(parts[2])

    # Find all child areas of this zone
    ok, output = _dbc_query(
        f"SELECT id FROM areatable WHERE zone_id = {zone_id}"
    )

    area_ids = {zone_id}
    if ok and output:
        for line in output.strip().split('\n')[1:]:
            area_ids.add(int(line.strip()))

    # Compute bounding box by scanning .map grid files for matching area IDs
    bbox = None
    if reader:
        bbox = _compute_zone_bbox(reader, map_id, area_ids)

    bbox_msg = ""
    if bbox:
        bbox_msg = (f", bbox X[{bbox['min_x']:.0f} to {bbox['max_x']:.0f}] "
                    f"Y[{bbox['min_y']:.0f} to {bbox['max_y']:.0f}]")
    click.echo(f"Zone: {zone_display} [ID {zone_id}] on map {map_id} "
               f"({len(area_ids)} area(s)){bbox_msg}", err=True)

    return map_id, area_ids, bbox


def _compute_zone_bbox(reader, map_id: int, area_ids: set) -> dict:
    """Scan .map grid files to find world-coordinate bounding box for a zone.

    Checks the 16x16 area map in each grid tile. If any cell in the grid
    contains one of the zone's area IDs, that grid's world-coordinate
    extent is included in the bounding box.

    This is fast — just reads the area header from each grid file,
    not the full height data.
    """
    from lib.terrain_reader import (
        SIZE_OF_GRIDS, CENTER_GRID_ID, MAX_NUMBER_OF_GRIDS,
        AREA_MAGIC, AREA_HEADER_FORMAT, AREA_HEADER_SIZE,
        MAP_AREA_NO_AREA, FILE_HEADER_FORMAT, FILE_HEADER_SIZE,
        MAP_MAGIC, MAP_VERSION
    )
    import struct

    min_gx, max_gx = 64, -1
    min_gy, max_gy = 64, -1

    maps_dir = reader.maps_dir
    for gx in range(MAX_NUMBER_OF_GRIDS):
        for gy in range(MAX_NUMBER_OF_GRIDS):
            map_file = maps_dir / f"{map_id:03d}{gx:02d}{gy:02d}.map"
            if not map_file.exists():
                continue

            try:
                with open(map_file, 'rb') as f:
                    header_data = f.read(FILE_HEADER_SIZE)
                    if len(header_data) < FILE_HEADER_SIZE:
                        continue

                    vals = struct.unpack(FILE_HEADER_FORMAT, header_data)
                    magic, version = vals[0], vals[1]
                    area_offset, area_size = vals[3], vals[4]

                    if struct.pack('<I', magic) != MAP_MAGIC or version != MAP_VERSION:
                        continue
                    if not area_offset or not area_size:
                        continue

                    f.seek(area_offset)
                    area_hdr = f.read(AREA_HEADER_SIZE)
                    if len(area_hdr) < AREA_HEADER_SIZE:
                        continue

                    fourcc, flags, grid_area = struct.unpack(AREA_HEADER_FORMAT, area_hdr)
                    if fourcc != AREA_MAGIC:
                        continue

                    # Check if this grid contains any of our target areas
                    has_zone = False
                    if flags & MAP_AREA_NO_AREA:
                        # Uniform area — just check gridArea
                        has_zone = grid_area in area_ids
                    else:
                        # Read the 16x16 area map
                        area_data = f.read(16 * 16 * 2)
                        if len(area_data) == 16 * 16 * 2:
                            area_map = struct.unpack(f'<{16*16}H', area_data)
                            has_zone = bool(area_ids.intersection(area_map))

                    if has_zone:
                        min_gx = min(min_gx, gx)
                        max_gx = max(max_gx, gx)
                        min_gy = min(min_gy, gy)
                        max_gy = max(max_gy, gy)

            except Exception:
                continue

    if max_gx < 0:
        return None

    # Convert grid indices back to world coordinates
    # grid_x = int(32 - x / 533.33) → x = (32 - grid_x) * 533.33
    # We want the full extent of matching grids, so:
    #   min world_x = (32 - (max_gx + 1)) * SIZE_OF_GRIDS  (far edge of highest grid index)
    #   max world_x = (32 - min_gx) * SIZE_OF_GRIDS         (near edge of lowest grid index)
    return {
        'min_x': (CENTER_GRID_ID - (max_gx + 1)) * SIZE_OF_GRIDS,
        'max_x': (CENTER_GRID_ID - min_gx) * SIZE_OF_GRIDS,
        'min_y': (CENTER_GRID_ID - (max_gy + 1)) * SIZE_OF_GRIDS,
        'max_y': (CENTER_GRID_ID - min_gy) * SIZE_OF_GRIDS,
    }

# Map ID -> name for display
MAP_NAMES = {
    0: 'Eastern Kingdoms',
    1: 'Kalimdor',
    13: 'Test',
    25: 'Scott Test',
    29: 'CashTest',
    30: 'Alterac Valley',
    33: 'Shadowfang Keep',
    34: 'Stormwind Stockade',
    35: 'StormwindPrison',
    36: 'Deadmines',
    37: 'Azshara Crater',
    42: 'Collin\'s Test',
    43: 'Wailing Caverns',
    44: 'Monastery',
    47: 'Razorfen Kraul',
    48: 'Blackfathom Deeps',
    70: 'Uldaman',
    90: 'Gnomeregan',
    109: 'Sunken Temple',
    129: 'Razorfen Downs',
    169: 'Emerald Dream',
    189: 'Scarlet Monastery',
    209: 'Zul\'Farrak',
    229: 'Blackrock Spire',
    230: 'Blackrock Depths',
    249: 'Onyxia\'s Lair',
    269: 'Caverns of Time',
    289: 'Scholomance',
    309: 'Zul\'Gurub',
    329: 'Stratholme',
    349: 'Maraudon',
    369: 'Deeprun Tram',
    389: 'Ragefire Chasm',
    409: 'Molten Core',
    429: 'Dire Maul',
    449: 'Alliance PVP Barracks',
    450: 'Horde PVP Barracks',
    469: 'Blackwing Lair',
    489: 'Warsong Gulch',
    509: 'Ruins of Ahn\'Qiraj',
    529: 'Arathi Basin',
    530: 'Outland',
    531: 'Ahn\'Qiraj Temple',
    532: 'Karazhan',
    533: 'Naxxramas',
    534: 'The Battle for Mount Hyjal',
    540: 'Hellfire Citadel: The Shattered Halls',
    542: 'Hellfire Citadel: The Blood Furnace',
    543: 'Hellfire Citadel: Ramparts',
    544: 'Magtheridon\'s Lair',
    545: 'Coilfang: The Steamvault',
    546: 'Coilfang: The Underbog',
    547: 'Coilfang: The Slave Pens',
    548: 'Coilfang: Serpentshrine Cavern',
    550: 'Tempest Keep',
    552: 'Tempest Keep: The Arcatraz',
    553: 'Tempest Keep: The Botanica',
    554: 'Tempest Keep: The Mechanar',
    555: 'Auchindoun: Shadow Labyrinth',
    556: 'Auchindoun: Sethekk Halls',
    557: 'Auchindoun: Mana-Tombs',
    558: 'Auchindoun: Auchenai Crypts',
    559: 'Nagrand Arena',
    560: 'The Escape From Durnholde',
    562: 'Blade\'s Edge Arena',
    564: 'Black Temple',
    565: 'Gruul\'s Lair',
    566: 'Eye of the Storm',
    568: 'Zul\'Aman',
    571: 'Northrend',
    574: 'Utgarde Keep',
    575: 'Utgarde Pinnacle',
    576: 'The Nexus',
    578: 'The Oculus',
    580: 'Sunwell Plateau',
    585: 'Magisters\' Terrace',
    595: 'The Culling of Stratholme',
    599: 'Halls of Stone',
    600: 'Drak\'Tharon Keep',
    601: 'Azjol-Nerub',
    602: 'Halls of Lightning',
    603: 'Ulduar',
    604: 'Gundrak',
    607: 'Strand of the Ancients',
    608: 'Violet Hold',
    609: 'Ebon Hold',
    615: 'The Obsidian Sanctum',
    616: 'The Eye of Eternity',
    617: 'Dalaran Sewers',
    618: 'The Ring of Valor',
    619: 'Ahn\'kahet: The Old Kingdom',
    624: 'Vault of Archavon',
    628: 'Isle of Conquest',
    631: 'Icecrown Citadel',
    632: 'The Forge of Souls',
    649: 'Trial of the Crusader',
    650: 'Trial of the Champion',
    658: 'Pit of Saron',
    668: 'Halls of Reflection',
    724: 'The Ruby Sanctum',
}


@click.group()
@click.pass_context
def terrain(ctx):
    """Terrain validation tools (F-170)."""
    pass


@terrain.command('check')
@click.option('--type', '-t', 'spawn_type', type=click.Choice(['creature', 'gameobject', 'both']),
              default=None, help='Type of spawns to check (prompted if not given)')
@click.option('--map', '-m', 'map_id', type=int, default=None,
              help='Only check spawns on this map ID')
@click.option('--zone', '-z', 'zone_name', type=str, default=None,
              help='Zone name (prompted if not given)')
@click.option('--limit', '-l', type=int, default=None,
              help='Limit number of results shown')
@click.option('--entry', '-e', type=int, default=None,
              help='Only check spawns with this entry ID')
@click.option('--guid', '-g', 'guids', type=int, multiple=True,
              help='Only check this spawn guid (repeatable)')
@click.option('--maps-dir', type=click.Path(exists=True), default=str(MAPS_DIR),
              help='Path to extracted maps directory')
@click.option('--mmaps-dir', type=click.Path(exists=True), default=str(MMAPS_DIR),
              help='Path to mmaps directory')
@click.pass_context
def terrain_check(ctx, spawn_type, map_id, limit, entry, guids, zone_name, maps_dir, mmaps_dir):
    """Scan spawns for navmesh accessibility.

    Checks every spawn in a zone against the navigation mesh. Any spawn
    that is OFF_MESH (not on walkable terrain) is reported as a defect.
    Terrain delta (distance from ground surface) is shown for context.

    Examples:
        zep world terrain check --zone "Un'Goro Crater"
        zep world terrain check --type gameobject --zone Elwynn
    """
    if not spawn_type:
        spawn_type = _pick_spawn_type()
    if not zone_name:
        zone_name = _pick_zone()

    reader = MapHeightReader(Path(maps_dir))

    # Resolve zone name to area IDs and bounding box
    zone_map_id, zone_area_ids, zone_bbox = _resolve_zone(zone_name, reader)
    if map_id is None:
        map_id = zone_map_id
    elif map_id != zone_map_id:
        raise click.ClickException(
            f"Zone '{zone_name}' is on map {zone_map_id}, "
            f"but --map {map_id} was specified")

    # Collect all spawns in zone
    all_spawns = []
    tables = []
    if spawn_type in ('creature', 'both'):
        tables.append(('creature', 'guid', 'id', 'map', 'position_x', 'position_y', 'position_z'))
    if spawn_type in ('gameobject', 'both'):
        tables.append(('gameobject', 'guid', 'id', 'map', 'position_x', 'position_y', 'position_z'))

    for table, guid_col, entry_col, map_col, x_col, y_col, z_col in tables:
        click.echo(f"Querying {table} spawns...", err=True)

        where_parts = []
        if map_id is not None:
            where_parts.append(f"c.{map_col} = {map_id}")
        if entry is not None:
            where_parts.append(f"c.{entry_col} = {entry}")
        if guids:
            where_parts.append(f"c.{guid_col} IN ({','.join(str(int(g)) for g in guids)})")
        if zone_bbox:
            where_parts.append(f"c.{x_col} BETWEEN {zone_bbox['min_x']:.2f} AND {zone_bbox['max_x']:.2f}")
            where_parts.append(f"c.{y_col} BETWEEN {zone_bbox['min_y']:.2f} AND {zone_bbox['max_y']:.2f}")

        where_clause = f" WHERE {' AND '.join(where_parts)}" if where_parts else ""

        if table == 'creature':
            name_join = f"LEFT JOIN creature_template ct ON c.{entry_col} = ct.entry"
        else:
            name_join = f"LEFT JOIN gameobject_template ct ON c.{entry_col} = ct.entry"

        query = (
            f"SELECT c.{guid_col}, c.{entry_col}, ct.name, "
            f"c.{map_col}, c.{x_col}, c.{y_col}, c.{z_col} "
            f"FROM {table} c {name_join}{where_clause}"
        )

        ok, output = run_mysql_query(query)
        if not ok:
            click.echo(f"Error querying {table}: {output}", err=True)
            continue
        if not output:
            click.echo(f"  No {table} spawns found matching criteria", err=True)
            continue

        lines = output.strip().split('\n')
        if len(lines) < 2:
            continue

        zone_filtered = 0
        skipped = 0
        for line in lines[1:]:
            parts = line.split('\t')
            if len(parts) < 7:
                continue

            guid = int(parts[0])
            entry_id = int(parts[1])
            name = parts[2] if parts[2] != 'NULL' else '(unknown)'
            spawn_map = int(parts[3])
            pos_x = float(parts[4])
            pos_y = float(parts[5])
            pos_z = float(parts[6])

            if zone_area_ids is not None:
                area_id = reader.get_area(spawn_map, pos_x, pos_y)
                if area_id not in zone_area_ids:
                    zone_filtered += 1
                    continue

            terrain_z = reader.get_height(spawn_map, pos_x, pos_y)
            if terrain_z == INVALID_HEIGHT:
                skipped += 1
                continue

            all_spawns.append({
                'type': table,
                'guid': guid,
                'entry': entry_id,
                'name': name,
                'map': spawn_map,
                'x': pos_x,
                'y': pos_y,
                'z': pos_z,
                'terrain_z': terrain_z,
                'delta': pos_z - terrain_z,
            })

        zone_msg = f", Zone filtered: {zone_filtered}" if zone_area_ids else ""
        table_count = len([s for s in all_spawns if s['type'] == table])
        click.echo(f"  Found {table_count} {table} spawn(s) in zone, Skipped: {skipped}{zone_msg}", err=True)

    if not all_spawns:
        click.echo("\nNo spawns found to check.", err=True)
        return

    # ── Navmesh check ────────────────────────────────────────────────────
    click.echo(f"\nChecking {len(all_spawns)} spawn(s) against navmesh...", err=True)
    _run_navmesh_check(all_spawns, mmaps_dir)

    # Filter to OFF_MESH only
    results = [s for s in all_spawns if s.get('navmesh') == 'OFF_MESH']
    on_mesh = len(all_spawns) - len(results)
    click.echo(f"  {on_mesh} OK, {len(results)} OFF_MESH", err=True)

    if not results:
        click.echo("\nAll spawns are on walkable navmesh.", err=True)
        return

    # Sort by X coordinate for spatial grouping
    results.sort(key=lambda r: r['x'])

    if limit:
        results = results[:limit]

    # ── Output ───────────────────────────────────────────────────────────
    click.echo(f"\n{'Type':<10} {'GUID':<8} {'Entry':<8} {'Name':<26} "
               f"{'X':>10} {'Y':>10} {'Spawn Z':>9} {'Terr Z':>9} "
               f"{'Delta':>8} {'MeshDist':>9}")
    click.echo("-" * 126)

    for r in results:
        name_display = r['name'][:24] + '..' if len(r['name']) > 26 else r['name']
        delta = r['delta']
        delta_color = 'red' if delta < -5 else 'yellow' if delta > 5 else None
        click.echo(
            f"{r['type']:<10} {r['guid']:<8} {r['entry']:<8} {name_display:<26} "
            f"{r['x']:>10.1f} {r['y']:>10.1f} {r['z']:>9.2f} {r['terrain_z']:>9.2f} "
            f"{click.style('{:>7.2f}'.format(delta), fg=delta_color)} "
            f"{r.get('mesh_dist', -1):>9.2f}"
        )

    click.echo(f"\n{len(results)} off-mesh spawn(s) found")


@terrain.command('fix')
@click.option('--type', '-t', 'spawn_type', type=click.Choice(['creature', 'gameobject', 'both']),
              default=None, help='Type of spawns to fix (prompted if not given)')
@click.option('--map', '-m', 'map_id', type=int, default=None,
              help='Only fix spawns on this map ID')
@click.option('--zone', '-z', 'zone_name', type=str, default=None,
              help='Zone name (prompted if not given)')
@click.option('--offset', type=float, default=None,
              help='Z offset above terrain (default: 0.5 for gameobjects, 0.0 for creatures)')
@click.option('--entry', '-e', type=int, default=None,
              help='Only fix spawns with this entry ID')
@click.option('--guid', '-g', 'guids', type=int, multiple=True,
              help='Only fix this spawn guid (repeatable); the rest of the zone stays as it is')
@click.option('--maps-dir', type=click.Path(exists=True), default=str(MAPS_DIR),
              help='Path to extracted maps directory')
@click.option('--mmaps-dir', type=click.Path(exists=True), default=str(MMAPS_DIR),
              help='Path to mmaps directory')
@click.pass_context
def terrain_fix(ctx, spawn_type, map_id, offset, entry, guids, zone_name, maps_dir, mmaps_dir):
    """Fix off-mesh spawns by moving them to nearest walkable navmesh point.

    Generates two SQL files per zone/type in open-azeroth zpak:
        z_[AUTO,I-170]_mesh_raw_<type>_<zone>.sql  — stock positions (revert)
        zz_[AUTO,I-170]_mesh_fix_<type>_<zone>.sql — navmesh-corrected positions

    Re-running automatically resets to stock first, then re-scans.

    --guid limits the scan to those spawns. The zone's fix file is REWRITTEN
    from this run's picks, so a --guid run replaces every guid a previous run
    wrote there. Pass the whole set each time. Most OFF_MESH spawns are only a
    few yards from the walkable mesh with Delta ~0 and are already visible;
    pick out the real burials (Delta < -0.5, not in a cave) with `check` first.

    Examples:
        zep world terrain fix --zone "Un'Goro Crater"
        zep world terrain fix --type gameobject --zone Elwynn
        zep world terrain fix -t gameobject -z "Thousand Needles" -g 215912 -g 216000
    """
    import re as _re

    if not spawn_type:
        spawn_type = _pick_spawn_type()
    if not zone_name:
        zone_name = _pick_zone()

    reader = MapHeightReader(Path(maps_dir))

    # Resolve zone name to area IDs and bounding box
    zone_map_id, zone_area_ids, zone_bbox = _resolve_zone(zone_name, reader)
    if map_id is None:
        map_id = zone_map_id
    elif map_id != zone_map_id:
        raise click.ClickException(
            f"Zone '{zone_name}' is on map {zone_map_id}, "
            f"but --map {map_id} was specified")

    # Reset to stock positions if raw files exist (so re-runs scan from original)
    craft_root = Path(__file__).parent.parent.parent
    zpak_sql_dir = craft_root / 'zpaks' / 'patch-open-azeroth' / 'sql'
    zone_slug = _re.sub(r'[^a-z0-9]+', '_', zone_name.lower()).strip('_')
    issue_tag = TERRAIN_ISSUE_ID

    reset_types = []
    if spawn_type in ('creature', 'both'):
        reset_types.append('creature')
    if spawn_type in ('gameobject', 'both'):
        reset_types.append('gameobject')

    for stype in reset_types:
        raw_file = zpak_sql_dir / f"z_[AUTO,{issue_tag}]_mesh_raw_{stype}_{zone_slug}.sql"
        if raw_file.exists():
            click.echo(f"Resetting {stype} to stock positions ({raw_file.name})...", err=True)
            from commands.sql import execute_sql_file
            ok, msg, ms = execute_sql_file(raw_file)
            if ok:
                click.echo(f"  Reset OK ({ms}ms)", err=True)
            else:
                click.echo(f"  Reset failed: {msg}", err=True)

    # Collect all spawns in zone
    all_spawns = []
    tables = []
    if spawn_type in ('creature', 'both'):
        tables.append(('creature', 'guid', 'id', 'map', 'position_x', 'position_y', 'position_z'))
    if spawn_type in ('gameobject', 'both'):
        tables.append(('gameobject', 'guid', 'id', 'map', 'position_x', 'position_y', 'position_z'))

    for table, guid_col, entry_col, map_col, x_col, y_col, z_col in tables:
        click.echo(f"Querying {table} spawns...", err=True)

        where_parts = []
        if map_id is not None:
            where_parts.append(f"c.{map_col} = {map_id}")
        if entry is not None:
            where_parts.append(f"c.{entry_col} = {entry}")
        if guids:
            where_parts.append(f"c.{guid_col} IN ({','.join(str(int(g)) for g in guids)})")
        if zone_bbox:
            where_parts.append(f"c.{x_col} BETWEEN {zone_bbox['min_x']:.2f} AND {zone_bbox['max_x']:.2f}")
            where_parts.append(f"c.{y_col} BETWEEN {zone_bbox['min_y']:.2f} AND {zone_bbox['max_y']:.2f}")

        where_clause = f" WHERE {' AND '.join(where_parts)}" if where_parts else ""

        query = (
            f"SELECT c.{guid_col}, c.{entry_col}, c.{map_col}, "
            f"c.{x_col}, c.{y_col}, c.{z_col} "
            f"FROM {table} c{where_clause}"
        )

        ok, result = run_mysql_query(query)
        if not ok:
            click.echo(f"Error querying {table}: {result}", err=True)
            continue
        if not result:
            continue

        lines = result.strip().split('\n')
        if len(lines) < 2:
            continue

        zone_filtered = 0
        skipped = 0
        for line in lines[1:]:
            parts = line.split('\t')
            if len(parts) < 6:
                continue

            guid = int(parts[0])
            entry_id = int(parts[1])
            spawn_map = int(parts[2])
            pos_x = float(parts[3])
            pos_y = float(parts[4])
            pos_z = float(parts[5])

            if zone_area_ids is not None:
                area_id = reader.get_area(spawn_map, pos_x, pos_y)
                if area_id not in zone_area_ids:
                    zone_filtered += 1
                    continue

            terrain_z = reader.get_height(spawn_map, pos_x, pos_y)
            if terrain_z == INVALID_HEIGHT:
                skipped += 1
                continue

            z_off = offset if offset is not None else (0.5 if table == 'gameobject' else 0.0)
            all_spawns.append({
                'type': table,
                'guid': guid,
                'entry': entry_id,
                'map': spawn_map,
                'x': pos_x,
                'y': pos_y,
                'z': pos_z,
                'terrain_z': terrain_z,
                'delta': pos_z - terrain_z,
                'guid_col': guid_col,
                'z_col': z_col,
                'z_offset': z_off,
            })

        table_count = len([s for s in all_spawns if s['type'] == table])
        click.echo(f"  Found {table_count} {table} spawn(s) in zone", err=True)

    if not all_spawns:
        click.echo("\nNo spawns found.", err=True)
        return

    # Navmesh check
    click.echo(f"\nChecking {len(all_spawns)} spawn(s) against navmesh...", err=True)
    _run_navmesh_check(all_spawns, mmaps_dir)

    # Flag both OFF_MESH and ON_MESH-but-steep as needing fixes
    # mmap_query already does flat-surface fallback for steep polys
    MAX_SLOPE = 40.0  # degrees — above this the spawn is on a cliff face
    off_mesh = [s for s in all_spawns if s.get('navmesh') == 'OFF_MESH']
    steep_on_mesh = [s for s in all_spawns
                     if s.get('navmesh') == 'ON_MESH'
                     and s.get('mesh_slope', 0) > MAX_SLOPE]
    ok_count = len(all_spawns) - len(off_mesh) - len(steep_on_mesh)

    if steep_on_mesh:
        click.echo(f"  {ok_count} OK, {len(off_mesh)} OFF_MESH, "
                    f"{len(steep_on_mesh)} on steep cliff (>{MAX_SLOPE:.0f}°)", err=True)
    else:
        click.echo(f"  {ok_count} OK, {len(off_mesh)} OFF_MESH", err=True)

    # Combine both lists — all need fixing
    needs_fix = off_mesh + steep_on_mesh

    if not needs_fix:
        click.echo("\nNo fixes needed — all spawns are on flat navmesh.", err=True)
        return

    off_mesh = needs_fix

    # ── Generate SQL files per spawn type ────────────────────────────────
    #
    # Two files per zone/type:
    #   z_[AUTO,I-170]_mesh_raw_<type>_<zone>.sql  — restores stock positions (z_ runs first)
    #   zz_[AUTO,I-170]_mesh_fix_<type>_<zone>.sql — applies navmesh-corrected positions
    #
    # The raw file preserves original DB positions so fixes can be reverted
    # without a full world rebuild. On re-run, existing raw entries are kept
    # (preserving the true stock value) and new guids are appended.

    # Look up object/creature names for all entries
    name_map = {}  # (type, entry) -> name
    for stype in set(s['type'] for s in off_mesh):
        entries = sorted(set(s['entry'] for s in off_mesh if s['type'] == stype))
        if not entries:
            continue
        template_table = f"{stype}_template"
        entry_list = ','.join(str(e) for e in entries)
        ok, result = run_mysql_query(
            f"SELECT entry, name FROM {template_table} WHERE entry IN ({entry_list})")
        if ok and result:
            for line in result.strip().split('\n')[1:]:
                parts = line.split('\t', 1)
                if len(parts) == 2:
                    name_map[(stype, int(parts[0]))] = parts[1]

    written_files = []
    spawn_types_in_results = sorted(set(s['type'] for s in off_mesh))

    for stype in spawn_types_in_results:
        type_results = [s for s in off_mesh if s['type'] == stype]
        if not type_results:
            continue

        raw_filename = f"z_[AUTO,{issue_tag}]_mesh_raw_{stype}_{zone_slug}.sql"
        fix_filename = f"zz_[AUTO,{issue_tag}]_mesh_fix_{stype}_{zone_slug}.sql"
        raw_filepath = zpak_sql_dir / raw_filename
        fix_filepath = zpak_sql_dir / fix_filename

        # Load existing raw entries (preserve stock positions from prior runs)
        existing_raw = {}  # guid -> raw SQL line
        if raw_filepath.exists():
            for line in raw_filepath.read_text().splitlines():
                line = line.strip()
                if not line.startswith('UPDATE'):
                    continue
                # Extract guid from WHERE clause
                m = _re.search(r'WHERE `\w+` = (\d+)', line)
                if m:
                    existing_raw[int(m.group(1))] = line

        # Build raw + fix entries
        raw_lines = [
            f"-- Auto-generated by terrain fix ({issue_tag})",
            f"-- Zone: {zone_name}, Type: {stype}",
            f"-- Stock/original positions — run this to revert fixes",
            "",
        ]
        fix_lines = [
            f"-- Auto-generated by terrain fix ({issue_tag})",
            f"-- Zone: {zone_name}, Type: {stype}, Count: {len(type_results)}",
            f"-- Moves off-mesh spawns to nearest walkable navmesh point",
            "",
        ]

        spawn_cmd_prefix = ".gobject add temp" if stype == 'gameobject' else ".npc add temp"

        for s in type_results:
            guid = s['guid']
            guid_col = s['guid_col']
            z_col = s['z_col']
            entry_id = s['entry']
            obj_name = name_map.get((stype, entry_id), f'Unknown {stype}')

            # Raw: keep existing stock position if we've seen this guid before
            if guid in existing_raw:
                raw_lines.append(existing_raw[guid])
            else:
                raw_lines.append(
                    f"UPDATE `{stype}` SET "
                    f"`position_x` = {s['x']:.6f}, "
                    f"`position_y` = {s['y']:.6f}, "
                    f"`{z_col}` = {s['z']:.6f} "
                    f"WHERE `{guid_col}` = {guid};"
                )

            # Fix: navmesh-corrected position
            mesh_x = s['mesh_x']
            mesh_y = s['mesh_y']
            mesh_z = s['mesh_z'] + s['z_offset']
            fix_lines.append(f"-- {obj_name} (guid {guid}, entry {entry_id}) — moved {s['mesh_dist']:.1f} yds")
            fix_lines.append(
                f"UPDATE `{stype}` SET "
                f"`position_x` = {mesh_x:.6f}, "
                f"`position_y` = {mesh_y:.6f}, "
                f"`{z_col}` = {mesh_z:.6f} "
                f"WHERE `{guid_col}` = {guid};")
            fix_lines.append(f"-- .go xyz {mesh_x:.1f} {mesh_y:.1f} {mesh_z:.1f} {s['map']}")
            fix_lines.append(f"-- {spawn_cmd_prefix} {entry_id}")
            fix_lines.append("")

        raw_filepath.write_text('\n'.join(raw_lines) + '\n')
        fix_filepath.write_text('\n'.join(fix_lines) + '\n')
        written_files.extend([raw_filepath, fix_filepath])
        click.echo(f"  Wrote {raw_filename}", err=True)
        click.echo(f"  Wrote {fix_filename} ({len(type_results)} fixes)", err=True)

    # ── Apply via zep world sql changed ──────────────────────────────────
    click.echo(f"\nApplying via sql changed...", err=True)
    import subprocess
    result = subprocess.run(
        [sys.executable, '-m', 'cli.zep', 'world', 'sql', 'changed'],
        cwd=str(craft_root),
        capture_output=True, text=True)

    if result.returncode == 0:
        click.echo(click.style(
            f"Applied {len(off_mesh)} fix(es) successfully", fg='green'), err=True)
        click.echo(f"\nSQL files in zpak:", err=True)
        for f in written_files:
            click.echo(f"  {f.relative_to(craft_root)}", err=True)
    else:
        click.echo(click.style(f"Error applying: {result.stderr.strip()}", fg='red'), err=True)
        click.echo("SQL files were still written — apply manually with: zep world sql changed", err=True)
        sys.exit(1)


@terrain.command('height')
@click.argument('map_id', type=int)
@click.argument('x', type=float)
@click.argument('y', type=float)
@click.option('--maps-dir', type=click.Path(exists=True), default=str(MAPS_DIR),
              help='Path to extracted maps directory')
def terrain_height(map_id, x, y, maps_dir):
    """Query terrain height at a specific coordinate.

    Useful for debugging and spot-checking.

    Examples:
        zep world terrain height 0 -8949.95 -132.493
        zep world terrain height 571 5807.0 588.0
    """
    reader = MapHeightReader(Path(maps_dir))
    height = reader.get_height(map_id, x, y)

    map_name = MAP_NAMES.get(map_id, f'Map {map_id}')

    if height == INVALID_HEIGHT:
        click.echo(f"No terrain data at ({x}, {y}) on {map_name} [{map_id}]")
    else:
        grid_x, grid_y, local_x, local_y = reader.world_to_grid(x, y)
        click.echo(f"Map:      {map_name} [{map_id}]")
        click.echo(f"World:    ({x:.4f}, {y:.4f})")
        click.echo(f"Grid:     ({grid_x}, {grid_y})")
        click.echo(f"Height:   {height:.6f}")


@terrain.command('scatter')
@click.argument('area')
@click.option('-n', '--count', type=int, required=True, help='How many spots to pick')
@click.option('-m', '--map', 'map_id', type=int, default=0, show_default=True)
@click.option('-f', '--faction', 'factions', type=int, multiple=True, help='Anchor on spawns of this faction (repeatable)')
@click.option('-e', '--entry', 'entries', type=int, multiple=True, help='Anchor on spawns of this entry (repeatable)')
@click.option('--ring', nargs=2, type=float, default=(6.0, 16.0), show_default=True,
              help='Min / max distance from the anchor spawn (yd)')
@click.option('--gap', type=float, default=25.0, show_default=True, help='Min distance between picked spots (yd)')
@click.option('--seed', type=int, default=149, show_default=True, help='Random seed (same seed = same spots)')
@click.option('--clear', type=float, default=3.0, show_default=True,
              help='Min distance from ANY existing spawn (yd); ~20 keeps a new mob from pulling with its neighbours')
@click.option('--crowd', nargs=2, type=float, default=None,
              help='RADIUS MAX: refuse a spot with more than MAX existing spawns within RADIUS yd (e.g. 50 6)')
@click.option('--ignore-guids', nargs=2, type=int, default=None,
              help='LO HI: leave this guid block out (re-placing spawns you made earlier)')
def terrain_scatter(area, count, map_id, factions, entries, ring, gap, seed, clear, crowd, ignore_guids):
    """Pick new wandering spawn spots on the navmesh next to existing spawns (ACF-149B).

    AREA is an AreaTable name (sub-areas included), matched on the server .map area grid, so it works
    though creature.zoneId / areaId are 0 on this server. Anchors = spawns of --faction / --entry that
    stand outside on the ground (within 1.5 yd of the heightmap: WMO floors and roofs are skipped).

    A spot is kept only if it is ON_MESH (slope <= 30, z snapped to the navmesh), outdoors (navmesh z
    within 1.5 yd of the heightmap), pathable from its anchor (PATH COMPLETE, <= 2x straight distance),
    >= --gap from the other picks, >= --clear from any existing spawn and not in a crowd (--crowd R N).
    Prints TSV: x y z o anchor_guid. Measure density first: a new mob inside a pack or a camp crowd makes
    a super-dense spot (ACI-591: --ring 20 45 --clear 20 --crowd 50 6 puts camp animals on the fringe).
    Then put the spots in a zz_ SQL file and run `zep world terrain check -g <guid>` on the new spawns.

    Examples:
        zep world terrain scatter "Tyr's Hand" -n 6 -f 67
        zep world terrain scatter "Felstone Field" -n 2 -f 67 -f 89 --ring 20 45 --clear 20 --crowd 50 6
    """
    from lib.spawn_scatter import scatter
    try:
        pts = scatter(map_id, area, count, factions, entries, tuple(ring), gap, seed,
                      clear=clear, crowd=(crowd[0], int(crowd[1])) if crowd else None,
                      ignore=ignore_guids)
    except ValueError as e:
        raise click.ClickException(str(e))
    click.echo('x\ty\tz\to\tanchor_guid')
    for p in pts:
        click.echo('\t'.join(str(v) for v in p))
    if len(pts) < count:
        click.echo(f'only {len(pts)} of {count} spots found', err=True)


def _deadzone_options(f):
    for opt in reversed([
        click.argument('zone'),
        click.option('-m', '--map', 'map_id', type=int, default=None, help='Map id (default: the zone\'s own)'),
        click.option('--min-radius', type=float, default=40.0, show_default=True,
                     help='Keep a cluster when its largest empty circle is at least this (yd)'),
        click.option('--clearance', type=float, default=25.0, show_default=True,
                     help='A cell is dead when its empty circle is at least this (yd); sets cluster shape'),
        click.option('--step', type=float, default=8.333, show_default=True, help='Sample grid step (yd)'),
        click.option('--max-slope', type=float, default=35.0, show_default=True, help='Steeper navmesh = not open'),
        click.option('--avoid-roads/--no-roads', 'roads', default=True, show_default=True,
                     help='Block ADT road textures plus --road-buffer'),
        click.option('--road-buffer', type=float, default=15.0, show_default=True, help='Yards kept clear of roads'),
        click.option('--go-radius', type=float, default=12.0, show_default=True,
                     help='Yards round quest objects, chests, herbs and ore'),
        click.option('--critters', is_flag=True, help='Count critters (type 8) as occupants'),
    ]):
        f = opt(f)
    return f


def _deadzone_scan(zone, map_id, min_radius, clearance, step, max_slope, roads, road_buffer, go_radius, critters):
    from lib.deadzones import scan
    from lib.env import ASSET_LIBRARY_PATH
    from lib.node_overlap import ClientFiles
    reader = MapHeightReader(MAPS_DIR)
    zmap, ids, bbox = _resolve_zone(zone, reader)
    if map_id is not None and map_id != zmap:
        ids = {i for i in ids}
        zmap = map_id                                   # Quel'Thalas: AreaTable says 530, spawns on 0
        bbox = _compute_zone_bbox(reader, zmap, ids)
    if not bbox:
        raise click.ClickException(f'no .map grid on map {zmap} carries the zone\'s area ids')
    zid = int(_tsv(_dbc_query(f"SELECT id FROM areatable WHERE id IN ({','.join(map(str, ids))}) AND zone_id = 0"),
                   'areatable')[0][0])
    dirs = {int(r[0]): r[1].upper() for r in _tsv(_dbc_query('SELECT ID, Directory FROM map'), 'Map')}
    files = ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files')
    box = (bbox['min_x'], bbox['min_y'], bbox['max_x'], bbox['max_y'])
    return scan(zmap, ids, box, zid, files, dirs.get(zmap), step=step, min_radius=min_radius,
                clearance=clearance, max_slope=max_slope, roads=roads, road_buffer=road_buffer,
                go_radius=go_radius, critters=critters, log=lambda m: click.echo(m, err=True))


def _deadzone_report(res, zone):
    rc = res['road_counts']
    if not res['params']['roads']:
        click.echo('Roads: not checked (--no-roads)')
    elif res['road_cells']:
        click.echo(f"Roads: {res['road_cells']} road cells (2.08 yd) from ADT textures: " +
                   ', '.join(f'{t} {n}' for t, n in rc.most_common(6)))
    else:
        click.echo('Roads: NO road texture found in this zone (name pattern road/cobble/brick/street/paved/path); '
                   'patrol paths still block as occupants')
    click.echo(f"Towns: {', '.join(sorted(res['town_areas'].values())) or '(no whole sub-area)'} + friendly NPC radii")
    click.echo(f"Occupants: {len(res['creatures'])} creature spawns, {res['npaths']} paths, {len(res['gos'])} gameobjects")
    cl = res['clusters']
    click.echo(f"\n{len(cl)} dead zone(s) with an empty circle >= {res['params']['min_radius']:g} yd")
    if not cl:
        return
    click.echo(f"{'#':>3} {'radius':>6} {'area yd2':>9}  {'centre x y z':<28} {'levels':<7} {'reach':<5} "
               f"{'sub-area':<26} nearest mobs")
    for c in cl:
        lv = f"{c['levels'][0]}-{c['levels'][1]}" if c['levels'] else '-'
        click.echo(f"{c['rank']:>3} {c['radius']:>6.1f} {c['area_yd2']:>9}  "
                   f"{c['center'][0]:>8.1f} {c['center'][1]:>8.1f} {c['center'][2]:>7.1f}   {lv:<7} "
                   f"{'yes' if c['reachable'] else 'NO':<5} "
                   f"{c['subarea'][:26]:<26} {', '.join(c['nearest_mobs'])}")


@terrain.command('deadzones')
@_deadzone_options
@click.option('--json', 'json_out', type=click.Path(dir_okay=False), help='Write the clusters as JSON')
@click.option('--png', 'png_out', type=click.Path(dir_okay=False), help='Write a top-down map PNG')
def terrain_deadzones(zone, map_id, min_radius, clearance, step, max_slope, roads, road_buffer, go_radius,
                      critters, json_out, png_out):
    """Find DEAD ZONES: open, walkable outdoor ground with no spawns and no patrols (ACF-170).

    ZONE is a top-level AreaTable name (sub-areas included). Spawns are found by POSITION on the
    server .map area grid (creature.zoneId is 0 on 97% of rows). Open ground = in the zone, server
    ground, no liquid, ON_MESH with slope <= --max-slope and the navmesh at the heightmap (WMO floors,
    roofs, bridges and caves are out). Blocked: towns (friendly service NPCs / guards with a radius;
    a sub-area holding an innkeeper, flight master or 3+ service NPCs whole), ADT road textures plus
    --road-buffer, and --go-radius round quest objects / chests / herbs / ore.

    Every cell gets R = the largest empty circle centred there (nearest creature spawn less its
    wander_distance, waypoint_data / SAI waypoints / script_waypoint legs, or blocked cell). Clusters of
    cells with R >= --clearance are kept when their best R >= --min-radius, ranked by that radius.
    Levels = 20th-80th percentile min/max level of the 10 nearest hostile/neutral mobs (<= 300 yd);
    '-' = none: an unused map edge more often than a real gap, look at the PNG. reach = a COMPLETE navmesh
    path from the centre to one of the 4 nearest spawns in the zone (NO = sealed: Stratholme's inner ground). PNG: north up, west left.

    Examples:
        zep world terrain deadzones "Redridge Mountains" --png /tmp/rr.png
        zep world terrain deadzones "Eastern Plaguelands" --min-radius 50 --json epl.json
        zep world terrain deadzones "Ghostlands" -m 0
    """
    import json as _json
    from lib.deadzones import to_json, render_png
    res = _deadzone_scan(zone, map_id, min_radius, clearance, step, max_slope, roads, road_buffer, go_radius,
                         critters)
    _deadzone_report(res, zone)
    if json_out:
        Path(json_out).write_text(_json.dumps(to_json(res, zone), indent=1))
        click.echo(f'JSON: {json_out}')
    if png_out:
        click.echo(f'PNG: {render_png(res, png_out)}')


@terrain.command('deadzones-fill')
@_deadzone_options
@click.option('-e', '--entry', type=int, required=True, help='creature_template entry to spawn')
@click.option('-n', '--per-zone', type=int, default=3, show_default=True, help='Spawns per dead zone')
@click.option('--zones', type=int, default=None, help='Fill only the N biggest dead zones')
@click.option('--spacing', type=float, default=25.0, show_default=True, help='Min yards between new spawns')
@click.option('--gap', type=float, default=20.0, show_default=True,
              help='Min yards from any occupant / road buffer / town for a new spawn')
@click.option('--guid-block', required=True, help='A-B: free creature guid range (< 16777215)')
@click.option('--wander', type=float, default=8.0, show_default=True, help='wander_distance (0 = idle)')
@click.option('--respawn', type=int, default=300, show_default=True, help='spawntimesecs')
@click.option('--comment', default=None, help='creature.Comment prefix (default: the zone)')
@click.option('--out', 'out', type=click.Path(dir_okay=False), required=True, help='SQL file to write')
@click.option('--remote', is_flag=True, help='Also fill clusters with no mob within 300 yd (unused map edges)')
@click.option('--png', 'png_out', type=click.Path(dir_okay=False), help='Map PNG with the new spots marked (+)')
def terrain_deadzones_fill(zone, map_id, min_radius, clearance, step, max_slope, roads, road_buffer, go_radius,
                           critters, entry, per_zone, zones, spacing, gap, guid_block, wander, respawn, comment,
                           remote, out, png_out):
    """Write idempotent creature rows that fill the biggest dead zones (ACF-170). Nothing is applied.

    Same scan as `deadzones`. In each kept cluster (biggest first, --zones caps it) spots are cells
    >= --gap from every occupant and blocked cell (roads, towns), >= --spacing apart: the cluster's
    centre first, then farthest-point; each must PATH COMPLETE from the centre (no navmesh islands).
    Clusters marked reach NO, and remote ones (levels '-': no mob within 300 yd, usually an unused
    map edge) are skipped; --remote takes the remote ones too.
    z = server heightmap. Then every spot is run through the `terrain check` navmesh test and printed.

    The SQL is DELETE + INSERT for the guids it uses, taken in order from --guid-block; guids that already
    exist in `creature` are refused. Levels and the entry are the caller's: pick them from the cluster
    level band.

    Examples:
        zep world terrain deadzones-fill "Redridge Mountains" -e 901500 -n 2 --zones 6 \\
            --guid-block 14150001-14150100 --out 'zpaks/x/sql/zz_[F-149C]_redridge_foxes.sql'
    """
    from lib.deadzones import fill_points, fill_sql, render_png, SPAWN_ID_MAX
    try:
        g0, g1 = (int(v) for v in guid_block.split('-'))
    except ValueError:
        raise click.ClickException('--guid-block is A-B')
    if not 0 < g0 <= g1 < SPAWN_ID_MAX:
        raise click.ClickException(f'--guid-block must stay inside 1-{SPAWN_ID_MAX - 1} (spawn id overflow halts boot)')
    tpl = _tsv(run_mysql_query(f'SELECT entry, name FROM creature_template WHERE entry = {entry}'), 'creature_template')
    if not tpl:
        raise click.ClickException(f'creature_template {entry} does not exist')
    res = _deadzone_scan(zone, map_id, min_radius, clearance, step, max_slope, roads, road_buffer, go_radius,
                         critters)
    _deadzone_report(res, zone)
    pts = fill_points(res, per_zone, spacing, zones, gap, remote=remote)
    if not pts:
        raise click.ClickException('no spot found in any dead zone')
    used = {int(r[0]) for r in _tsv(run_mysql_query(
        f'SELECT guid FROM creature WHERE guid BETWEEN {g0} AND {g1}'), 'creature')}
    free = [g for g in range(g0, g1 + 1) if g not in used]
    if len(free) < len(pts):
        raise click.ClickException(f'--guid-block has {len(free)} free guids, {len(pts)} needed')
    guids = free[:len(pts)]

    # terrain check on the new spots (the same navmesh test `terrain check` runs on live rows)
    reader = MapHeightReader(MAPS_DIR)
    rows = [{'map': res['map'], 'x': x, 'y': y, 'z': z, 'guid': g} for (_r, x, y, z, _o), g in zip(pts, guids)]
    _run_navmesh_check(rows, str(MMAPS_DIR))
    bad = 0
    click.echo(f"\n{'guid':<9} {'zone#':>5} {'x':>9} {'y':>9} {'z':>8} {'terr z':>8} {'navmesh':<8} {'dist':>5}")
    for r, p in zip(rows, pts):
        tz = reader.get_height(r['map'], r['x'], r['y'])
        flag = r['navmesh'] != 'ON_MESH' or tz == INVALID_HEIGHT or abs(tz - r['z']) > 0.5
        bad += flag
        click.echo(f"{r['guid']:<9} {p[0]:>5} {r['x']:>9.1f} {r['y']:>9.1f} {r['z']:>8.2f} {tz:>8.2f} "
                   f"{r['navmesh']:<8} {r.get('mesh_dist', -1):>5.2f}{'  CHECK' if flag else ''}")
    click.echo(f"terrain check: {len(rows) - bad}/{len(rows)} ON_MESH at the heightmap")

    vals = fill_sql(pts, entry, guids, res['map'], comment or zone, respawn, wander)
    cols = ('`guid`, `id`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `equipment_id`, `position_x`, '
            '`position_y`, `position_z`, `orientation`, `spawntimesecs`, `wander_distance`, `currentwaypoint`, '
            '`curhealth`, `curmana`, `MovementType`, `npcflag`, `unit_flags`, `dynamicflags`, `ScriptName`, '
            '`VerifiedBuild`, `CreateObject`, `Comment`')
    p = res['params']
    sql = (f"-- {tpl[0][1]} ({entry}) filling the dead zones of {zone} (map {res['map']}).\n"
           f"-- `zep world terrain deadzones-fill \"{zone}\" -e {entry} -n {per_zone}"
           f"{f' --zones {zones}' if zones else ''} --spacing {spacing:g} --gap {gap:g} "
           f"--min-radius {p['min_radius']:g} --guid-block {guid_block}`\n"
           f"-- {len(pts)} spawn(s) in {len({q[0] for q in pts})} dead zone(s); new creature rows load at boot only.\n"
           f"DELETE FROM `creature` WHERE `guid` IN ({', '.join(map(str, guids))});\n"
           f"INSERT INTO `creature` ({cols}) VALUES\n" + ',\n'.join(vals) + ';\n')
    Path(out).write_text(sql)
    click.echo(f'SQL: {out} ({len(pts)} rows, guids {guids[0]}-{guids[-1]}); not applied')
    if png_out:
        click.echo(f'PNG: {render_png(res, png_out, fills=pts)}')


def _tsv(ok_out, what: str) -> list:
    ok, out = ok_out
    if not ok:
        raise click.ClickException(f"{what} query failed: {out}")
    lines = [l for l in (out or '').strip().split('\n') if l]
    return [l.split('\t') for l in lines[1:]]


def _zone_areas(zone):
    """(map id, {area ids}) of a zone given by id or name: the zone and every area whose parent chain
    reaches it (OA valley zones nest areas two deep)."""
    rows = [(int(i), int(z), int(m), n) for i, z, m, n in _tsv(_dbc_query(
        "SELECT id, zone_id, map_id, name_enus FROM areatable"), 'AreaTable')]
    if str(zone).isdigit():
        top = [r for r in rows if r[0] == int(zone)]
    else:
        top = [r for r in rows if r[1] == 0 and r[3].lower() == str(zone).lower()] or \
              [r for r in rows if r[1] == 0 and str(zone).lower() in r[3].lower()]
    if len(top) != 1:
        raise click.ClickException(f"zone '{zone}': {len(top)} match(es) "
                                   + ', '.join(f'{r[0]} {r[3]}' for r in top[:8]))
    zid, mid = top[0][0], top[0][2]
    parent = {r[0]: r[1] for r in rows}
    out = set()
    for a in parent:
        cur, seen = a, set()
        while cur and cur not in seen:
            if cur == zid:
                out.add(a)
                break
            seen.add(cur)
            cur = parent.get(cur, 0)
    return mid, out


def _node_rows(map_id=None, guids=(), entry=None, kind='both', near=None, zone=None):
    """Herb / ore node spawns matching the filters, plus the map-directory table and a Detector.
    Rows are dicts: guid entry name kind map x y z phaseMask. The Detector carries the terrain-swap
    phase views (det.phases, lib.node_phase) and falls back to base tiles for swap maps."""
    from lib.env import ASSET_LIBRARY_PATH
    from lib.node_overlap import ClientFiles, Detector
    from lib import node_phase

    lock_types = {'herb': (2,), 'ore': (3,), 'both': (2, 3)}[kind]
    locks = {int(r[0]): ('herb' if r[1] == '2' else 'ore') for r in _tsv(_dbc_query(
        f"SELECT id, index_1 FROM `lock` WHERE type_1 = 2 AND index_1 IN ({','.join(map(str, lock_types))})"), 'Lock')}
    maps = {int(r[0]): r[1].upper() for r in _tsv(_dbc_query('SELECT ID, Directory FROM map'), 'Map')}

    where = [f"t.type = 3 AND t.data0 IN ({','.join(map(str, locks))})"]
    areas = None
    if zone is not None:
        zmap, areas = _zone_areas(zone)
        if map_id is not None and map_id != zmap:
            raise click.ClickException(f"--zone {zone} is on map {zmap}, not {map_id}")
        map_id = zmap
    if map_id is not None:
        where.append(f"g.map = {map_id}")
    if guids:
        where.append(f"g.guid IN ({','.join(map(str, guids))})")
    if entry is not None:
        where.append(f"g.id = {entry}")
    if near:
        p = [float(v) for v in near.split()]
        rad = p[2] if len(p) > 2 else 60.0
        where.append(f"POW(g.position_x - ({p[0]}), 2) + POW(g.position_y - ({p[1]}), 2) <= {rad * rad}")
    rows = [{'guid': int(g), 'entry': int(e), 'name': n, 'kind': locks[int(lk)], 'map': int(m),
             'x': float(x), 'y': float(y), 'z': float(z), 'phaseMask': int(pm)}
            for g, e, n, lk, m, x, y, z, pm in _tsv(run_mysql_query(
                "SELECT g.guid, g.id, t.name, t.data0, g.map, g.position_x, g.position_y, g.position_z, g.phaseMask "
                "FROM gameobject g JOIN gameobject_template t ON t.entry = g.id WHERE " + ' AND '.join(where)
                + " ORDER BY g.map, g.position_x, g.position_y"), 'gameobject')]
    if areas is not None:
        rd = MapHeightReader(MAPS_DIR)
        rows = [r for r in rows if rd.get_area(r['map'], r['x'], r['y']) in areas]
    files = ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files')
    ph = node_phase.load(maps, files, run_mysql_query, _tsv, _dbc_query)
    det = Detector(files, maps, ph.fallback)
    det.phases = ph
    return rows, maps, det


def _node_views(rows, det, terrain=None, phase=None):
    """One row per (node, terrain view) it is drawn on (lib.node_phase): adds tmap (ground / doodads),
    nmap (navmesh), terrain (dir name, 'base' = the map's own), pmasks (player masks seeing it there).
    terrain: keep only views whose dir name or map id matches; phase: only views a player with that
    mask sees (and only nodes it sees)."""
    out = []
    for r in rows:
        for v in det.phases.views(r['map'], r['phaseMask'], r['x'], r['y']):
            if terrain is not None and terrain.lower() not in (v['terrain'].lower(), str(v['tmap'])):
                continue
            if phase is not None and (not phase & r['phaseMask']
                                      or det.phases.terrain_of(r['map'], phase, r['x'], r['y']) != v['tmap']):
                continue
            out.append({**r, 'tmap': v['tmap'], 'terrain': v['terrain'], 'pmasks': v['pmasks'],
                        'nmap': det.phases.nav_map(r['map'], v['tmap'], r['x'], r['y'])})
    return out


def _node_scan(rows, det, maps, want=('BURIED', 'FLOAT', 'UNREACH', 'INSIDE', 'CLIP', 'FOLIAGE', 'COLL'),
               terrain=None, phase=None):
    """Detector hits (dicts: node fields + terrain view fields + class dist model uid dpos tile) for rows,
    classes in want, checked once per terrain view the node is drawn on (_node_views).
    Ground classes (BURIED FLOAT UNREACH) carry model = terrain / navmesh and no uid."""
    import time
    from lib.node_relocate import Ground, ground_hits
    vrows = _node_views(rows, det, terrain, phase)
    click.echo(f"Checking {len(rows)} node spawn(s) in {len(vrows)} terrain view(s)...", err=True)
    found, t0 = [], time.time()
    for i, r in enumerate(vrows):
        for h in det.check(r['tmap'], r['x'], r['y'], r['z'], r['kind']):
            if h['class'] in want:
                found.append({**r, **h})
        if i and i % 2000 == 0:
            click.echo(f"  {i}/{len(vrows)} ({time.time() - t0:.0f}s, {len(found)} hits)", err=True)
    missing = sorted(n for n, g in det.models.items() if g is None)
    if missing:
        click.echo(f"  {len(missing)} doodad model(s) not found in any root (skipped)", err=True)
    gwant = [c for c in ('BURIED', 'FLOAT', 'UNREACH') if c in want]
    if 'HEIGHT' in want and vrows:
        from lib.node_relocate import height_hits
        found += height_hits(vrows, Ground(det.f, maps, det.phases.fallback), det)
    if gwant and vrows:
        click.echo("  ground / navmesh pass...", err=True)
        found += [h for h in ground_hits(vrows, Ground(det.f, maps, det.phases.fallback)) if h['class'] in gwant]
    return found


@terrain.command('density')
@click.argument('zone')
@click.option('-g', '--guids', required=True, help='Spawns to rate: A-B range or comma list (guids in `creature`)')
@click.option('-m', '--map', 'map_id', type=int, default=None, help="Map id (default: the zone's own)")
@click.option('--exclude', default=None, help='A-B guid block left out of the baseline (default: --guids)')
def terrain_density(zone, guids, map_id, exclude):
    """Rate new spawns against the zone's crowding baseline (ACI-591, ACF-149C).

    Baseline: for every hostile (to players), non-critter spawn in ZONE (by the .map area grid), the
    other hostiles within 30 and 50 yd: median / p75 / p90. Per new spawn: the nearest other spawn and
    its hostiles within 30 / 50 yd, flagged when the nearest spawn is under 20 yd or a count is above
    the zone median. The rule (Creatures guidance): a new mob keeps 20+ yd to every spawn and adds no
    crowd above the median, or each pull brings a camp member along.

    Examples:
        zep world terrain density "Loch Modan" -g 14150001-14150049
        zep world terrain density "Western Plaguelands" -g 14149001,14149002
    """
    from lib.deadzones import density

    def _ids(t):
        if '-' in t:
            a, b = (int(v) for v in t.split('-'))
            return list(range(a, b + 1))
        return [int(v) for v in t.split(',') if v.strip()]
    want = _ids(guids)
    have = {int(r[0]) for r in _tsv(run_mysql_query(
        f"SELECT guid FROM creature WHERE guid IN ({','.join(map(str, want))})"), 'creature')}
    want = [g for g in want if g in have]
    if not want:
        raise click.ClickException('none of --guids is in `creature`')
    reader = MapHeightReader(MAPS_DIR)
    zmap, ids, bbox = _resolve_zone(zone, reader)
    if map_id is not None and map_id != zmap:
        zmap = map_id
        bbox = _compute_zone_bbox(reader, zmap, ids)
    pad = 60
    box = (bbox['min_x'] - pad, bbox['min_y'] - pad, bbox['max_x'] + pad, bbox['max_y'] + pad)
    res = density(zmap, ids, box, want, exclude=_ids(exclude) if exclude else ())
    click.echo(f"Zone hostiles: {res['n_hostile']}")
    for r, (m, p75, p90) in res['baseline'].items():
        click.echo(f"  within {r:g} yd: median {m:g} / p75 {p75:g} / p90 {p90:g}")
    med = {r: v[0] for r, v in res['baseline'].items()}
    click.echo(f"\n{'guid':<9} {'x':>9} {'y':>9} {'nearest':>8}  {'hostile 30':>10} {'hostile 50':>10}  nearest spawn")
    bad = 0
    res['spots'] = [s for s in res['spots'] if not s.get('missing') and s['in_zone']]
    for s in res['spots']:
        h30, h50 = s['hostile'][30.0], s['hostile'][50.0]
        flag = s['nearest'] < 20 or h30 > med.get(30.0, 1e9) or h50 > med.get(50.0, 1e9)
        bad += flag
        click.echo(f"{s['guid']:<9} {s['x']:>9.1f} {s['y']:>9.1f} {s['nearest']:>8.1f}  {h30:>10} {h50:>10}  "
                   f"{s['nearest_name']}{'  CROWDED' if flag else ''}")
    click.echo(f"{len(res['spots']) - bad}/{len(res['spots'])} at or under the zone median, 20+ yd clear")

@terrain.command('nodes')
@click.option('--map', '-m', 'map_id', type=int, default=None, help='Only nodes on this map ID')
@click.option('--guid', '-g', 'guids', type=int, multiple=True, help='Only this gameobject guid (repeatable)')
@click.option('--entry', '-e', type=int, default=None, help='Only nodes of this gameobject entry')
@click.option('--kind', type=click.Choice(['herb', 'ore', 'both']), default='both', show_default=True)
@click.option('--near', type=str, default=None, help='"X Y [R]": only nodes within R yd (default 60) of X Y')
@click.option('--classes', default='BURIED,FLOAT,UNREACH,INSIDE,CLIP', show_default=True,
              help='Classes to report: BURIED, FLOAT, UNREACH, INSIDE, CLIP, FOLIAGE, COLL, HEIGHT (comma list)')
@click.option('--out', '-o', type=click.Path(dir_okay=False), default=None, help='Write every hit to this TSV')
@click.option('--zone', '-z', default=None, help='Only nodes in this zone (id or name; by area grid, gameobject.zoneId is 0 on generated rows)')
@click.option('--terrain', '-t', default=None,
              help="Only this terrain view: a swap dir (GilneasPhase1) or map id (655), or 'base'")
@click.option('--phase', '-p', type=int, default=None,
              help='Only what a player with this phase mask sees, on the terrain that mask is drawn on (e.g. 6)')
@click.option('--limit', '-l', type=int, default=40, show_default=True, help='Rows printed')
def terrain_nodes(map_id, guids, entry, kind, near, classes, out, limit, zone, terrain, phase):
    """Find herb / ore nodes a player cannot see or reach: under the ground, in mid-air,
    away from walkable ground, or inside ADT doodad models (I-485 + the F-170 check).

    Ground and doodads come from the live ADT tiles in client load order (enabled zpak
    patches such as Open Azeroth, then stock MPQs); walkable ground from the server navmesh:

    \b
      BURIED  centre under the lowest terrain of its footprint (ore 1 yd, herb 0.4 yd), or
              > 2.5 yd under a cave / WMO walkable floor; dist = depth
      FLOAT   > 0.5 yd over the highest terrain, no walkable floor within 2.5 yd under; dist = height
      UNREACH no walkable ground within 5.5 yd (loot range); dist = yards to it. A navmesh island
              (mesa top, sealed cave) still counts as reachable.
      INSIDE  node centre enclosed by the doodad's render mesh (trunk, rock, root ring);
              (opaque triangles only); dist = clearance to the nearest wall
      CLIP    opaque render mesh through the node (centre within 0.25 yd herb / 0.35 yd ore)
      FOLIAGE leaf cards (alpha-key) through the node - herb tucked in a bush; off by default
      COLL    only the collision mesh through the node (invisible wall); off by default
      HEIGHT  spawn z more than 0.3 yd off the drawn ground at its centre: looks sunk or too tall though
              neither BURIED nor FLOAT (ACI-557); dist = signed yards, + = too high; off by default

    INSIDE and CLIP use opaque (blend 0) triangles only: leaf cards have no volume and
    fog / lightning / waterfall (blended) models are ignored.

    \b
    Terrain-swap zones (Gilneas 655/656, Lost Isles 659/661; lib/node_phase.py): a node is checked
    once per ground it is drawn on. Player masks = every phase_definitions mask of the map's swap
    zones + 1; each resolves to a terrain like core TerrainSwapInfo::Resolve / ZepTerrain.lua; the
    node is seen by the masks sharing a bit with its phaseMask. Views whose swap ships no tile under
    the node are the base view. Each hit names its Terrain and the player Phases that see it there.
    Trap: a BIT can be drawn on several grounds (Gilneas bit 2: alone = base, in 6 = 655, in 2050 =
    656), so per-bit SwapTrim in goblin_gen misses it; this check does not.
    The navmesh of a swap view is the swap's own mmaps where built, else the base map's.

    The navmesh sits up to ~2 yd above true ground, so it only judges cave / WMO floors and
    rock tops (a node on a rock is not FLOAT). WMO doodad sets and other gameobjects are not
    checked. `zep world terrain check` remains the any-spawn (creature / object) navmesh scan.

    \b
    Examples:
        zep world terrain nodes --map 1 -o /workspace/project/logs/nodes_kalimdor.tsv
        zep world terrain nodes --near "-2554.9 -2101.1"
    """
    import csv
    want = {c.strip().upper() for c in classes.split(',') if c.strip()}
    rows, maps, det = _node_rows(map_id, guids, entry, kind, near, zone)
    found = _node_scan(rows, det, maps, want, terrain, phase)
    for f in found:
        f['phases'] = ','.join(map(str, f.get('pmasks') or [])) or 'all'
    order = {c: i for i, c in enumerate(_NODE_CLASSES)}
    found.sort(key=lambda f: (order[f['class']], f['dist'] if f['class'] in ('CLIP', 'FOLIAGE', 'COLL') else -f['dist']))
    per_node = {}
    for f in found:
        per_node.setdefault((f['guid'], f['tmap']), f)
    from collections import Counter
    c = Counter(f['class'] for f in per_node.values())
    nodes_hit = len({g for g, _ in per_node})
    click.echo(f"\n{nodes_hit} node(s) hit in {len(per_node)} terrain view(s): "
               + ', '.join(f"{k} {c[k]}" for k in _NODE_CLASSES if c[k]))
    by_t = Counter(f['terrain'] for f in per_node.values())
    if by_t and (len(by_t) > 1 or 'base' not in by_t):
        click.echo("  per terrain: " + ', '.join(f"{t} {n}" for t, n in sorted(by_t.items())))
    if out:
        cols = ['class', 'dist', 'kind', 'guid', 'entry', 'name', 'map', 'x', 'y', 'z', 'phaseMask', 'terrain',
                'phases', 'model', 'uid', 'dpos', 'tile']
        with open(out, 'w', newline='') as fh:
            w = csv.DictWriter(fh, cols, delimiter='\t', extrasaction='ignore')
            w.writeheader()
            w.writerows(found)
        click.echo(f"wrote {len(found)} hit(s) to {out}")
    click.echo(f"\n{'Class':<7} {'Dist':>6} {'GUID':<8} {'Name':<18} {'Map':>4} {'X':>9} {'Y':>9} {'Z':>8} "
               f"{'Terrain':<15} {'Phases':<16} Doodad")
    for f in list(per_node.values())[:limit]:
        click.echo(f"{f['class']:<7} {f['dist']:>6.2f} {f['guid']:<8} {f['name'][:18]:<18} {f['map']:>4} "
                   f"{f['x']:>9.2f} {f['y']:>9.2f} {f['z']:>8.2f} {f['terrain'][:15]:<15} {f['phases'][:16]:<16} "
                   f"{f['model'].split('/')[-1]}"
                   + (f" (uid {f['uid']})" if f.get('uid') is not None else ''))


_NODE_CLASSES = ('BURIED', 'FLOAT', 'UNREACH', 'INSIDE', 'CLIP', 'FOLIAGE', 'COLL', 'HEIGHT')
_ZPAKS = Path(__file__).parent.parent.parent / 'zpaks'
_NODE_SQL_ZPAK = _ZPAKS / 'core-azerothcore' / 'sql'
_GO_COLS = ('guid', 'id', 'map', 'zoneId', 'areaId', 'spawnMask', 'phaseMask', 'position_x', 'position_y',
            'position_z', 'orientation', 'rotation0', 'rotation1', 'rotation2', 'rotation3', 'spawntimesecs',
            'animprogress', 'state', 'ScriptName', 'VerifiedBuild', 'Comment')
_NODE_STMT_GUID = re.compile(r'^(?:UPDATE gameobject SET .* WHERE guid = (\d+);|DELETE FROM gameobject WHERE guid = (\d+);'
                             r'|INSERT INTO gameobject \(.*\) VALUES \((\d+),.*;)$')


def _node_sql_blocks(path):
    """{guid: (comment line, [statement lines])} from a nodes-fix SQL file (UPDATE / DELETE / INSERT)."""
    out, prev = {}, ''
    for line in path.read_text().splitlines() if path.exists() else []:
        mm = _NODE_STMT_GUID.match(line)
        if mm:
            g = int(next(v for v in mm.groups() if v))
            if g not in out:
                out[g] = (prev if prev.startswith('-- ') and not prev.startswith('-- keep:') else '', [])
            out[g][1].append(line)
        prev = line
    return out


def _node_sql_owners(guids, skip):
    """{guid: [other sql files that set this gameobject's position]} across every zpak."""
    hits = {}
    want = set(guids)
    for f in _ZPAKS.glob('*/sql/*.sql'):
        if f == skip:
            continue
        txt = f.read_text(errors='replace')
        if 'gameobject' not in txt:
            continue
        for mm in re.finditer(r'UPDATE\s+`?gameobject`?\s+SET[^;]*position_x[^;]*WHERE\s+`?guid`?\s*=\s*(\d+)', txt, re.I):
            if int(mm.group(1)) in want:
                hits.setdefault(int(mm.group(1)), []).append(f.name)
    return hits


def _sql_val(v):
    if v is None:
        return 'NULL'
    if isinstance(v, (int, float)):
        return repr(v) if isinstance(v, float) else str(v)
    return "'" + str(v).replace("'", "''") + "'"


def _free_go_guids(block, taken):
    """Guids in block "A-B" that no gameobject row, nodes-fix pick or zpak SQL file uses, lowest first."""
    lo, hi = (int(v) for v in block.split('-'))
    if hi >= 0xFFFFFF:
        raise click.ClickException('guid block must stay below 16777215 (0xFFFFFF, TCE00007)')
    used = {int(r[0]) for r in _tsv(run_mysql_query(
        f"SELECT guid FROM gameobject WHERE guid BETWEEN {lo} AND {hi}"), 'gameobject')} | set(taken)
    pat = re.compile(r'\b(\d{%d})\b' % len(str(lo)))
    for f in _ZPAKS.glob('*/sql/*.sql'):
        txt = f.read_text(errors='replace')
        if str(lo)[:4] in txt:
            used |= {int(v) for v in pat.findall(txt) if lo <= int(v) <= hi}
    return [g for g in range(lo, hi + 1) if g not in used]


@terrain.command('nodes-fix')
@click.option('--map', '-m', 'map_id', type=int, default=None, help='Only nodes on this map ID')
@click.option('--guid', '-g', 'guids', type=int, multiple=True,
              help='Move this gameobject guid even if the detector rule would not (repeatable)')
@click.option('--entry', '-e', type=int, default=None, help='Only nodes of this gameobject entry')
@click.option('--kind', type=click.Choice(['herb', 'ore', 'both']), default='both', show_default=True)
@click.option('--near', type=str, default=None, help='"X Y [R]": only nodes within R yd (default 60) of X Y')
@click.option('--zone', '-z', default=None, help='Only nodes in this zone (id or name, by area grid)')
@click.option('--terrain', '-t', default=None, help="Only fix what is wrong on this terrain view (dir, map id or 'base')")
@click.option('--phase', '-p', type=int, default=None, help='Only fix what a player with this phase mask sees wrong')
@click.option('--issue', '-i', default=None, help='Write the SQL as zz_[ISSUE]_NAME.sql (e.g. I-485); else dry run')
@click.option('--name', 'sql_name', default='nodes_out_of_doodads', show_default=True, help='SQL file name part')
@click.option('--zpak', 'zpak', default='core-azerothcore', show_default=True, help='Zpak whose sql/ gets the file')
@click.option('--guid-block', default=None,
              help='"A-B": booked gameobject guid block for per-terrain split spawns (required if a split is needed)')
@click.option('--json', 'json_out', type=click.Path(dir_okay=False), default=None, help='Also write the picks as JSON')
@click.option('--max-climb', type=float, default=10.0, show_default=True,
              help='Hold (list, do not write) picks whose z changes more than this; FLOAT drops are exempt')
@click.option('--only', 'only_guids', is_flag=True,
              help='Scan only the -g guids (else -g adds to the whole --map / --zone / --near scan)')
@click.option('--hold-level', is_flag=True,
              help="Look for ground at the node's own z, not at the ground above / below it (ACI-426: a stock "
                   "node under a cliff that Open Azeroth moved sideways goes to the cliff foot, not the top)")
@click.option('--level', type=float, default=None,
              help='Like --hold-level, but look for ground near this z (a node deep under a hill: name the level '
                   'of the slope or hilltop beside it)')
@click.option('--height', 'fix_height', is_flag=True,
              help='Also fix HEIGHT hits (z > 0.3 yd off the drawn ground): set on the ground, lift 0')
def terrain_nodes_fix(map_id, guids, entry, kind, near, zone, terrain, phase, issue, sql_name, zpak, guid_block,
                      json_out, max_climb, only_guids, hold_level, level, fix_height):
    """Move hidden, floating or unreachable herb / ore nodes to the nearest clear spot (I-485).

    Runs the `nodes` detector over the filtered spawns and moves every BURIED, FLOAT and UNREACH
    node, plus what the F-219-calibrated rule says is hidden in a model: a herb INSIDE a model at
    any depth, ore INSIDE by 1 yd or more. The spot straight above / below is tried first. Guids
    given with -g are moved whatever the detector says (e.g. a node seen half buried in game).
    --only scans just the -g guids. --hold-level looks for ground at the node's own z instead of
    the ground over / under it: a stock node that Open Azeroth buried under a cliff it moved
    sideways goes to the cliff foot (ACI-426). --level Z holds to a z you name (the slope or
    hilltop beside a node 50 yd inside a hill). With either, the node is set on the ground (lift 0).

    \b
    A new spot must have, nearest first, out to 12 yd:
      client ground within 2 yd of the old ground, slope <= 30 deg, no water, no new WMO,
      no gameobject (or spot picked this run) within 2.5 yd, every doodad mesh 0.8 yd (herb) /
      1.2 yd (ore) away, no bush leaves close, no rock ledge within 4 yd overhead, a navmesh
      poly under it, and no detector hit there in any class.
    Nodes with no spot retry at slope 42 / dz 4, then out to 20 yd at dz 6. Pool siblings
    stacked on one spot move together. z keeps the old height above ground.
    The spot straight above a deep burial passes every rule, so a pick whose z changes more than
    --max-climb (default 10 yd) is HELD: listed, not written (Uldaman veins 59 yd inside rock would
    land on the mountain top). FLOAT nodes may drop any distance onto the ground below.
    A '-- keep: <guid> <guid> (why)' line in the target SQL file pins those guids: a pick that
    looked worse in F-219 than the original stays out on every rerun.

    \b
    Terrain-swap zones (lib/node_phase.py; Gilneas 655/656, Lost Isles 659/661). A node wrong on any
    ground it is drawn on is fixed so EVERY ground is right:
      1. one spot where all its grounds agree within 0.4 yd and every rule above holds on each
         (the node stays one spawn, only its position changes); wrong on every ground its bits belong
         to, one spot right for those is tried next, leaving out combined-mask grounds;
      2. else SPLIT by phase bits: bits drawn on the same ground form a group; a bit drawn on
         several grounds (Gilneas bit 2: alone base, in 6 on 655, in 2050 on 656) goes to the ground
         its own rule resolves to (bit 2 -> base, where mask-2 players see it). Each group gets the
         nearest right spot on its ground (the old spot when it is fine there; a ground the node
         was not placed for is held to the old z level, not to the sea floor under it). The group
         holding bit 1 keeps the guid; the others become NEW spawns from --guid-block, phaseMasks
         partitioned with no overlap. A group with no spot loses its bits (hidden on that ground).
         Unused bits ride with the guid. Views still wrong after that (a shared bit's combined-mask
         grounds) are listed as LEFT.
    Pooled nodes: a split clone of a pooled guid gets a pool_gameobject row in the same pool.

    \b
    The SQL holds one block per guid: UPDATE position (+ phaseMask) for existing spawns,
    DELETE + INSERT (full row) for split clones. An existing file of the same name is merged: its
    other guids are kept, guids fixed again are replaced. Apply that one file
    (`zep world sql modify -f <file>`); spawns load at boot, so live nodes move on the next
    worldserver restart. Check the result in game with `zep world terrain nodes-shot --sql <file>`
    (per terrain: `--phase <mask>`).

    \b
    Examples:
        zep world terrain nodes-fix --map 1                       # dry run, Kalimdor
        zep world terrain nodes-fix --map 530 -i I-485 --json /workspace/project/logs/picks.json
        zep world terrain nodes-fix -g 216491 -g 40373 -i I-485
        zep world terrain nodes-fix --height --only -g 7500061 --zpak zep-gilneas-start -i I-557
        zep world terrain nodes-fix --zone 4714 --zpak zep-gilneas-start --guid-block 7590200-7590299 \
            -i I-557 --name swap_terrain_nodes
    """
    import json
    from lib.node_relocate import Ground, group_stacked, relocate, should_move
    from lib.node_phase import mask_groups

    if only_guids and not guids:
        raise click.ClickException('--only needs -g guids')
    rows, maps, det = _node_rows(map_id, guids if only_guids else None, entry, kind, near, zone)
    ph = det.phases
    gr = Ground(det.f, maps, ph.fallback)
    want = _NODE_CLASSES if fix_height else tuple(c for c in _NODE_CLASSES if c != 'HEIGHT')
    hits = _node_scan(rows, det, maps, want=want, terrain=terrain, phase=phase)
    sql_dir = _ZPAKS / zpak / 'sql'
    if not sql_dir.is_dir():
        raise click.ClickException(f'no sql dir {sql_dir}')
    path = None
    keep = set()
    if issue:
        from lib.task_ids import file_tag  # bare tag in filenames
        path = sql_dir / f"zz_[{file_tag(issue)}]_{sql_name}.sql"
        for line in path.read_text().splitlines() if path.exists() else []:
            if line.startswith('-- keep:'):
                keep |= {int(g) for g in re.match(r'-- keep:([\d\s]*)', line).group(1).split()}
    bad = {}
    for h in hits:
        if should_move(h) and h['guid'] not in keep:
            bad.setdefault(h['guid'], []).append(h)
    if keep:
        click.echo(f"  {len(keep)} guid(s) on the file's '-- keep:' line left where they are", err=True)
    byguid = {r['guid']: r for r in rows}
    if guids:
        extra, _, _ = _node_rows(None, guids, None, 'both', None)
        for r in extra:
            byguid.setdefault(r['guid'], r)
            bad.setdefault(r['guid'], [{**r, 'class': 'ASKED', 'dist': 0.0, 'model': '', 'tmap': r['map'],
                                         'terrain': 'base'}])
        missing = set(guids) - {r['guid'] for r in extra}
        if missing:
            click.echo(f"  not herb/ore node spawns, skipped: {sorted(missing)}", err=True)
    if not bad:
        click.echo('No node needs moving.')
        return
    click.echo(f"{len(bad)} node(s) to fix", err=True)

    def others_near(h, r, ids):
        return [(float(a), float(b)) for gg, a, b in _tsv(run_mysql_query(
            f"SELECT guid, position_x, position_y FROM gameobject WHERE map = {h['map']} AND "
            f"position_x BETWEEN {h['x'] - r} AND {h['x'] + r} AND "
            f"position_y BETWEEN {h['y'] - r} AND {h['y'] + r}"), 'gameobject') if int(gg) not in ids]
    log = lambda msg: click.echo(msg, err=True)  # noqa: E731

    def view_list(r, tmaps, bad_t, lvl):
        """Relocation views: ground the spot is held to = the old spot's ground where the node is fine,
        else lvl (the ground it was placed for, or its z)."""
        return [{'tmap': t, 'nmap': ph.nav_map(r['map'], t, r['x'], r['y']),
                 'ref': None if t not in bad_t else lvl} for t in tmaps]

    # ---- pass 1: single-ground nodes as before; multi-ground nodes need one spot all grounds agree on
    single, multi = [], []
    for g, hs in bad.items():
        r = byguid[g]
        vs = ph.views(r['map'], r['phaseMask'], r['x'], r['y'])
        bad_t = {h['tmap'] for h in hs}
        if len(vs) == 1:
            one = {**hs[0], **{k: r[k] for k in ('x', 'y', 'z', 'map', 'kind', 'guid', 'name', 'phaseMask')}}
            if hold_level or level is not None:   # ground within the tier's maxdz of that z, node set on it (lift 0)
                t = vs[0]['tmap']
                one.update(views=[{'tmap': t, 'nmap': ph.nav_map(r['map'], t, r['x'], r['y']),
                                   'ref': r['z'] if level is None else level}], lift=0.0)
            elif hs[0]['class'] == 'HEIGHT':
                one['lift'] = 0.0
            single.append(one)
            continue
        good = [v['tmap'] for v in vs if v['tmap'] not in bad_t]
        lvl = gr.height(good[0], r['x'], r['y']) if good else None
        lvl = lvl if lvl is not None else r['z']
        lift = r['z'] - lvl
        multi.append({**r, 'class': hs[0]['class'], 'dist': hs[0]['dist'], 'bad_t': bad_t, 'vs': vs,
                      'lvl': lvl, 'lift': lift, 'why': ', '.join(sorted(f"{h['class']} {h['terrain']}" for h in hs)),
                      'views': view_list(r, [v['tmap'] for v in vs], bad_t, lvl)})
    groups = group_stacked(single) + [[m] for m in multi]
    result = relocate(det, gr, groups, others_near, log=log)

    picks = []      # {guid, name, map, x y z (old), new [x y z] | None, moved, tier, phaseMask, new_mask, clone_of, why}
    split_todo = []
    for gi, grp in enumerate(groups):
        for h in grp:
            res = result.get(gi)
            why = h.get('why') or (f"{h['class']} {h['dist']:.2f}" if h['class'] != 'ASKED' else 'asked')
            if res is None:
                if 'vs' in h:
                    split_todo.append(h)
                    continue
                picks.append({**h, 'why': why, 'new': None})
                continue
            c, tier = res
            dz = c[2] - h['z']
            held = abs(dz) > max_climb and not (h['class'] == 'FLOAT' and dz < 0) and 'vs' not in h
            pk = {**h, 'why': why + (' (all grounds)' if 'vs' in h else ''), 'moved': c[3], 'tier': tier}
            pk.pop('views', None)
            if held:
                picks.append({**pk, 'new': None, 'held': [round(v, 4) for v in c[:3]], 'dz': dz})
            else:
                picks.append({**pk, 'new': [round(v, 4) for v in c[:3]]})

    # ---- pass 2: split the multi-ground nodes with no shared spot
    if split_todo:
        log(f"  {len(split_todo)} node(s) have no spot all their grounds agree on: split by phase bits")
    sgroups, smeta = [], []
    for h in split_todo:
        m = h['map']
        bt = ph.bit_terrains(m, h['phaseMask'], h['x'], h['y'])
        home = {b: (ts if len(ts) == 1 else frozenset([ph.terrain_of(m, b, h['x'], h['y'])])) for b, ts in bt.items()}
        shared = {b: ts for b, ts in bt.items() if len(ts) > 1}
        parts = mask_groups(home, h['phaseMask'])
        homes = [next(iter(ts)) for ts, _ in parts]
        if len(parts) > 1 and all(t in h['bad_t'] for t in homes):
            # wrong on every home ground: one spot right for all of them beats a split (ACI-557, 7500061)
            one = {**h, 'pmask': h['phaseMask'], 'ids': {h['guid']}, 'views': view_list(h, homes, h['bad_t'], h['lvl'])}
            if relocate(det, gr, [[one]], others_near, log=lambda _m: None):
                sgroups.append([one])
                smeta.append((h, homes[0], h['phaseMask'], shared))
                continue
        for ts, bits in parts:
            t = next(iter(ts))
            sgroups.append([{**h, 'pmask': bits, 'ids': {h['guid']},
                             'views': view_list(h, [t], h['bad_t'], h['lvl'])}])
            smeta.append((h, t, bits, shared))
    # a part whose ground is fine at the old spot stays there (the relocation rules are stricter than
    # the detector: searching would move a spawn nobody sees wrong)
    stay = {gi for gi, (h, t, _b, _s) in enumerate(smeta) if t not in h['bad_t']}
    todo = [gi for gi in range(len(sgroups)) if gi not in stay]
    sub = relocate(det, gr, [sgroups[gi] for gi in todo], others_near, log=log) if todo else {}
    sres = {todo[k]: v for k, v in sub.items()}
    for gi in stay:
        h = smeta[gi][0]
        sres[gi] = ([h['x'], h['y'], h['z'], 0.0, 99.0], 0)
    free = None
    by_node = {}
    for gi, (h, t, bits, shared) in enumerate(smeta):
        by_node.setdefault(h['guid'], []).append((gi, t, bits, shared))
    for g, parts in by_node.items():
        h = smeta[parts[0][0]][0]
        placed = [(gi, t, bits) for gi, t, bits, _ in parts if gi in sres]
        dropped = [(t, bits) for gi, t, bits, _ in parts if gi not in sres]
        if not placed:
            picks.append({**h, 'why': h['why'] + ' (no spot on any ground)', 'new': None, 'vs': None})
            continue
        # parts that landed on the same spot are one spawn again
        merged = []
        for gi, t, bits in placed:
            c = sres[gi][0]
            for mm in merged:
                c2 = sres[mm[0]][0]
                if (c[0] - c2[0]) ** 2 + (c[1] - c2[1]) ** 2 < 0.09 and abs(c[2] - c2[2]) < 0.3:
                    mm[2] |= bits
                    break
            else:
                merged.append([gi, t, bits])
        placed = [tuple(mm) for mm in merged]
        # the guid keeps the part with bit 1, else the first placed one
        placed.sort(key=lambda p: (not p[2] & 1, p[0]))
        for k, (gi, t, bits) in enumerate(placed):
            c, tier = sres[gi]
            name_t = ph.name(t) if t != h['map'] else 'base'
            pk = {k2: v for k2, v in h.items() if k2 not in ('views', 'vs', 'bad_t')}
            pk.update({'new': [round(v, 4) for v in c[:3]], 'moved': c[3], 'tier': tier, 'new_mask': bits,
                       'why': f"{h['why']} -> split, {name_t} bits {bits}"})
            if k:
                if free is None:
                    if not guid_block:
                        raise click.ClickException('a split needs new spawns: pass --guid-block A-B (a booked block)')
                    free = _free_go_guids(guid_block, ())
                if not free:
                    raise click.ClickException(f'guid block {guid_block} is full')
                pk['clone_of'], pk['guid'] = h['guid'], free.pop(0)
            picks.append(pk)
        for t, bits in dropped:
            click.echo(f"  {g}: no spot on {ph.name(t) if t != h['map'] else 'base'} for bits {bits} "
                       f"- hidden there", err=True)

    # no-ops: same spot, same mask (every part kept the old spot and nothing split off)
    picks = [p for p in picks if not (p['new'] and not p.get('clone_of') and p.get('moved', 1) == 0
                                      and abs(p['new'][2] - p['z']) < 0.01
                                      and p.get('new_mask', p['phaseMask']) == p['phaseMask'])]
    # ---- report
    click.echo(f"\n{'GUID':<8} {'Name':<18} {'Map':>4} {'Mask':>6} {'Was':<34} {'Moved':>6} {'Tier':>4}  New x y z")
    for p in picks:
        mask = p.get('new_mask', p['phaseMask'])
        tag = f" (clone of {p['clone_of']})" if p.get('clone_of') else ''
        if p['new'] is None:
            extra = f"HELD dz {p['dz']:+.1f}" if p.get('held') else 'no clear spot'
            click.echo(f"{p['guid']:<8} {p['name'][:18]:<18} {p['map']:>4} {mask:>6} {p['why'][:34]:<34}   none  {extra}")
            continue
        click.echo(f"{p['guid']:<8} {p['name'][:18]:<18} {p['map']:>4} {mask:>6} {p['why'][:34]:<34} "
                   f"{p['moved']:>5.1f}y {p['tier']:>4}  {p['new'][0]:.2f} {p['new'][1]:.2f} {p['new'][2]:.2f}{tag}")
    placed = [p for p in picks if p['new']]
    held = [p for p in picks if p.get('held')]
    click.echo(f"\n{len(placed)} spawn(s) placed ({sum(1 for p in placed if p.get('clone_of'))} split clone(s)) for "
               f"{len(bad)} node(s)" + (f", {len(held)} held (z change > {max_climb} yd: a deep "
               "burial is usually missing cave content or a mountain-top landing; review by hand)" if held else ''))
    # what is still wrong after the fix (a bit shared by grounds that disagree, e.g. Gilneas bit 2 in 6 / 2050)
    from lib.node_relocate import ground_hits
    final = {g: {**byguid[g]} for g in bad}
    for p in placed:
        st = final.setdefault(p['guid'], {**p})
        st.update({'x': p['new'][0], 'y': p['new'][1], 'z': p['new'][2], 'phaseMask': p.get('new_mask', p['phaseMask'])})
    left = 0
    for h in sorted(ground_hits(_node_views(list(final.values()), det), gr), key=lambda h: (h['guid'], h['tmap'])):
        left += 1
        click.echo(f"  LEFT {h['guid']}: still {h['class']} on {h['terrain']} for player masks {h['pmasks']} "
                   "(a bit those masks share with a ground the spot is right for)")
    if left:
        click.echo(f"  {left} view(s) left: no spot all grounds agree on and the bit cannot be split off. "
                   "Fix the phase rows that put that bit on several grounds, or accept it.")
    if json_out:
        Path(json_out).write_text(json.dumps(picks, indent=1, default=str))
        click.echo(f"wrote {json_out}")
    if not issue:
        click.echo('Dry run - pass --issue I-xxx to write the SQL.')
        return

    blocks = _node_sql_blocks(path)
    full = {}
    clones = [p for p in placed if p.get('clone_of')]
    if clones:
        ids = sorted({p['clone_of'] for p in clones})
        hdr = None
        for line in run_mysql_query(f"SELECT {', '.join(_GO_COLS)} FROM gameobject WHERE guid IN "
                                    f"({','.join(map(str, ids))})")[1].strip().split('\n'):
            vals = line.split('\t')
            if hdr is None:
                hdr = vals
                continue
            full[int(vals[0])] = dict(zip(hdr, vals))
    pools = {}
    for p in clones:
        for pe, ch in _tsv(run_mysql_query(f"SELECT pool_entry, chance FROM pool_gameobject WHERE guid = {p['clone_of']}"),
                           'pool_gameobject'):
            pools[p['guid']] = (int(pe), float(ch))
    numeric = {'guid', 'id', 'map', 'zoneId', 'areaId', 'spawnMask', 'phaseMask', 'spawntimesecs', 'animprogress',
               'state', 'VerifiedBuild'}
    for p in placed:
        x, y, z = p['new']
        prev = blocks.get(p['guid'])
        was = re.search(r'was (\S+ \S+ \S+)', prev[0]) if prev else None
        was = was.group(1) if was else f"{p['x']:.2f} {p['y']:.2f} {p['z']:.2f}"
        mask = p.get('new_mask', p['phaseMask'])
        if p.get('clone_of'):
            src = full[p['clone_of']]
            vals = []
            for col in _GO_COLS:
                v = {'guid': p['guid'], 'phaseMask': mask, 'position_x': round(x, 4), 'position_y': round(y, 4),
                     'position_z': round(z, 4),
                     'Comment': f"[{issue} nodes-fix] split of {p['clone_of']}"}.get(col, src.get(col))
                if col in numeric:
                    vals.append(str(int(float(v))))
                elif isinstance(v, float) or col.startswith(('position', 'rotation', 'orientation')):
                    vals.append(str(float(v)))
                else:
                    vals.append(_sql_val('' if v in (None, 'NULL') else v))
            stm = [f"DELETE FROM gameobject WHERE guid = {p['guid']};",
                   f"INSERT INTO gameobject ({', '.join(_GO_COLS)}) VALUES ({', '.join(vals)});"]
            if p['guid'] in pools:
                pe, ch = pools[p['guid']]
                stm += [f"DELETE FROM pool_gameobject WHERE guid = {p['guid']};",
                        f"INSERT INTO pool_gameobject (guid, pool_entry, chance, description) VALUES "
                        f"({p['guid']}, {pe}, {ch}, 'split of {p['clone_of']}');"]
            blocks[p['guid']] = (f"-- {p['name']} (map {p['map']}): split of {p['clone_of']} (was {was}), "
                                 f"phaseMask {mask}, moved {p['moved']:.1f} yd", stm)
        else:
            sets = f"position_x = {x:.4f}, position_y = {y:.4f}, position_z = {z:.4f}"
            if mask != p['phaseMask']:
                sets += f", phaseMask = {mask}"
            blocks[p['guid']] = (f"-- {p['name']} (map {p['map']}): was {was}" +
                                 (f" mask {p['phaseMask']}" if mask != p['phaseMask'] else '') +
                                 f", moved {p['moved']:.1f} yd", [f"UPDATE gameobject SET {sets} WHERE guid = {p['guid']};"])
    mapof = {}
    for g, (cm, _) in blocks.items():
        mm = re.search(r'\(map (\d+)\)', cm)
        mapof[g] = int(mm.group(1)) if mm else 0
    keeps = [ln for ln in (path.read_text().splitlines() if path.exists() else []) if ln.startswith('-- keep:')]
    out = [f"-- {issue}: herb / ore nodes moved out of the ground, doodad models and mid-air, back within reach",
           "-- (zep world terrain nodes-fix: BURIED / FLOAT / UNREACH, herb INSIDE at any depth, ore INSIDE >= 1 yd,",
           "--  plus guids seen hidden in game; terrain-swap zones checked on every ground a node is drawn on).",
           "-- New spot = nearest client ground clear of every doodad mesh, bush leaf card and rock ledge overhead,",
           "-- on the navmesh, no water / WMO / gameobject within 2.5 yd, no detector hit (cli/lib/node_relocate.py).",
           "-- Swap zones: one spot all grounds agree on, else a split by phase bits into per-ground spawns",
           "-- (UPDATE phaseMask on the guid + INSERT clones; lib/node_phase.py). Generated - rerun nodes-fix, do not",
           "-- hand-edit (except '-- keep: <guid> ... (why)' lines: nodes-fix never moves those guids).",
           *keeps,
           ""]
    for g in sorted(blocks, key=lambda g: (mapof[g], g)):
        cm, stm = blocks[g]
        out += ([cm] if cm else []) + stm
    path.write_text('\n'.join(out) + '\n')
    click.echo(f"wrote {len(blocks)} block(s) to {path}")
    owners = _node_sql_owners([p['guid'] for p in placed if not p.get('clone_of')], path)
    for g, fs in sorted(owners.items()):
        click.echo(f"  WARNING guid {g} position also set in {', '.join(fs)} - one file must own it", err=True)
    click.echo(f'Apply: zep world sql modify -f "{path}" (spawns load at boot: live nodes move on the next '
               'worldserver restart)')


@terrain.command('nodes-add')
@click.option('--map', '-m', 'map_id', type=int, required=True)
@click.option('--anchor', '-a', 'anchors', type=int, multiple=True, required=True,
              help='Creature entry whose spawns stand on the floor to fill (repeatable): miners, slaves, mine guards')
@click.option('--near', type=str, default=None, help='"X Y [R]": only anchor spawns within R yd (default 120)')
@click.option('--entry', '-e', 'entries', multiple=True,
              help='ENTRY[:CHANCE] stacked on every spot (repeatable), e.g. -e 1732:75 -e 1731:25; one spot pool each')
@click.option('--count', '-n', type=int, default=5, show_default=True, help='Spots')
@click.option('--active', type=int, default=None, help='Mother pool max_limit: spots up at once (default count-1)')
@click.option('--spacing', type=float, default=15.0, show_default=True, help='Min yards between new spots')
@click.option('--phase-mask', type=int, default=65535, show_default=True,
              help='phaseMask (stock gathering nodes are 65535, ACI-557: a donor phase hides them in PhaseMgr zones)')
@click.option('--respawn', type=int, default=900, show_default=True)
@click.option('--guid-block', default=None, help='"A-B" booked gameobject guid block (required without --move)')
@click.option('--pool-block', default=None,
              help='"A-B" booked pool_template block (mother pool = first free id; required without --move)')
@click.option('--label', default=None, help='Pool description prefix, e.g. "Gilneas - Slave Mine - Tin" (required without --move)')
@click.option('--move', 'move_guids', type=int, multiple=True,
              help='MOVE this existing node guid onto the floor instead of adding new ones (repeatable; ACI-485). '
                   'Pool siblings stacked on one spot share a spot. Writes nodes-fix UPDATE blocks merged into '
                   'the --name file (e.g. nodes_ground); -n/-e/pool options are ignored')
@click.option('--issue', '-i', default=None, help='Write zz_[ISSUE]_NAME.sql; else dry run')
@click.option('--name', 'sql_name', default='nodes_added', show_default=True)
@click.option('--zpak', default='core-azerothcore', show_default=True)
@click.option('--covered', is_flag=True,
              help='Only spots with cover overhead: ADT ground >= 3 yd above (a cave under the hill), inside a '
                   'WMO box, or a doodad roof. Keeps a "mine" fill out of the open camp yard at the mouth')
@click.option('--wall', is_flag=True,
              help='Ore against a cave wall (ACI-557): spots from the DRAWN WMO mesh (floor z = rendered floor, '
                   'a wall 0.9-1.8 yd off, open floor opposite, headroom), not the navmesh ring round anchors')
@click.option('--wmo', 'wmo_names', multiple=True,
              help='With --wall: only WMOs whose path contains this (repeatable), e.g. --wmo AZ_WORGENMINE')
@click.option('--rock', 'rock', multiple=True,
              help='Required with --wall: texture file stem that is cave rock (repeatable), e.g. --rock WALL --rock CEILING '
                   '--rock FLOOR. Leave it out to list the textures of the WMO')
@click.option('--avoid', 'avoid', multiple=True,
              help='"X Y [R]": no spot within R yd (default 6) of here (repeatable): picks you looked at and rejected')
@click.option('--preview', type=click.Path(dir_okay=False), default=None,
              help='With --wall: write a PNG sheet of the picks drawn offline (rock grey, timber / rails / coal orange, '
                   'spot green). Read it before you ship: rays pass spots an eye rejects')
def terrain_nodes_add(map_id, anchors, near, entries, count, active, spacing, phase_mask, respawn, guid_block,
                      pool_block, label, move_guids, issue, sql_name, zpak, covered, wall, wmo_names, rock, avoid, preview):
    """Add pooled gathering nodes on a cave / WMO floor next to anchor creature spawns (ACF-170).

    Spots come from the navmesh around the anchors' spawns (lib/node_add.py has the rules): on a
    walkable poly within 2 yd of the anchor's floor, z = navmesh - 0.35, 2.5 yd from any
    gameobject, 2 yd from any creature spawn, 10 yd from other herb / ore nodes, --spacing yd apart,
    spread out farthest-first, and the `nodes` detector finds nothing there on any terrain view.
    The navmesh is the only guard against WMO rock (the detector reads ADT doodads only): shoot
    the picks with `nodes-shot -g` before calling it done.

    Anchors standing outside (slavedrivers in the camp yard) pull spots into the open: pass
    --covered for a fill that must be IN the mine (ACI-557: tin spot 1 landed in the yard). A rerun
    rewrites the file whole and ignores the nodes the file itself owns, so the picks can shift.
    A dry run (no --issue) does not know the file, so its own nodes count as obstacles and the picks
    differ from the written ones: look at --preview of the run that writes.
    The file header records the command line: rerun THAT, so a rerun keeps the entries (ACI-557
    dropped tin from the slave mine; a rerun from an old example brought it back).

    --wall (ore in a mine): spots come from the drawn WMO mesh instead (lib/wmo_mesh.py: group
    triangles + the WMO's doodads), z = the rendered floor, a cave wall 0.9-1.8 yd off at 0.8 yd up,
    open floor >= 4 yd on the far side, >= 3 yd headroom, flat footprint, a navmesh poly at hand.
    Floor and wall must be ROCK (--rock textures) and the wall must rise to the roof or 7 yd; rails, posts,
    planks and coal keep 2.5 yd away. Without that a rail, a post or a boulder passed as a wall (ACI-557).
    The navmesh ring floats spots up to 2 yd over the rock and drops them mid-cavern (ACI-557).

    --move GUID moves EXISTING nodes onto the floor instead (ACI-485: Badlands veins 17-59 yd inside
    the rock over the Uldaman outer cave; nodes-fix only places on ADT ground, so it has no spot for
    them). One spot per stacked group (pool siblings on one xy move together), position only, as
    nodes-fix UPDATE blocks merged into zz_[ISSUE]_NAME.sql (its other guids and '-- keep:' lines stay).

    \b
    Pools follow the stock mine pattern (e.g. Ghostlands Tin/Silver 13500-13516 under 20016):
      one spot pool per spot (max_limit 1) holding every --entry stacked on that spot with its
      chance, and one mother pool (max_limit --active) over the spot pools (pool_pool).
    SQL: one file, DELETE + INSERT of the rows we own (gameobject, pool_template, pool_gameobject,
    pool_pool), rewritten whole on every run. Apply it with `zep world sql modify -f <file>`;
    pools and spawns load at boot (restart).

    \b
    Example (ACI-557, Gilneas slave mine, Liberation Day):
        zep world terrain nodes-add -m 0 -a 37694 -a 37701 -a 37802 -e 1731 -n 6 --active 4 --covered \
            --wall --wmo AZ_WORGENMINE --rock WALL --rock CEILING --rock FLOOR --avoid "-1210.35 928.57 8" \
            --guid-block 7590200-7590299 --pool-block 242000-242099 \
            --label "Gilneas - Slave Mine - Copper" -i ACI-557 --name slave_mine_tin --zpak zep-gilneas-start
    """
    from lib import node_add
    from lib.node_relocate import Ground, ground_hits, roof

    if not move_guids and not (entries and guid_block and pool_block and label):
        raise click.ClickException('--entry, --guid-block, --pool-block and --label are required without --move')
    ents = []
    for e in entries:
        k, _, c = e.partition(':')
        ents.append((int(k), float(c or 0)))
    where = f"map = {map_id} AND id IN ({','.join(map(str, anchors))})"
    if near:
        q = [float(v) for v in near.split()]
        rad = q[2] if len(q) > 2 else 120.0
        where += f" AND POW(position_x - ({q[0]}), 2) + POW(position_y - ({q[1]}), 2) <= {rad * rad}"
    anc = [(float(x), float(y), float(z)) for x, y, z in _tsv(run_mysql_query(
        f"SELECT position_x, position_y, position_z FROM creature WHERE {where}"), 'creature')]
    if not anc:
        raise click.ClickException('no anchor spawns')
    xs, ys = [a[0] for a in anc], [a[1] for a in anc]
    box = (min(xs) - 40, max(xs) + 40, min(ys) - 40, max(ys) + 40)
    inbox = f"map = {map_id} AND position_x BETWEEN {box[0]} AND {box[1]} AND position_y BETWEEN {box[2]} AND {box[3]}"
    from lib.task_ids import file_tag
    path = _ZPAKS / zpak / 'sql' / f"zz_[{file_tag(issue)}]_{sql_name}.sql" if issue else None
    own_txt = path.read_text() if path and path.exists() else ''     # a rerun reuses the ids this file owns

    def _ids(pat):
        return sorted({int(v) for grp in re.findall(pat, own_txt) for v in grp.split(',')})
    mine_g = _ids(r'DELETE FROM gameobject WHERE guid IN \(([\d, ]+)\)') + list(move_guids)
    rows, maps, det = _node_rows(map_id, None, None, 'both', None)
    groups = []                                   # --move: [[row, ...]] stacked on one xy
    if move_guids:
        byg = {r['guid']: r for r in rows}
        miss = [g for g in move_guids if g not in byg]
        if miss:
            raise click.ClickException(f'not a herb / ore node on map {map_id}: {miss}')
        for g in move_guids:
            r = byg[g]
            grp = next((gr_ for gr_ in groups if math.hypot(gr_[0]['x'] - r['x'], gr_[0]['y'] - r['y']) < 0.3), None)
            (grp.append(r) if grp else groups.append([r]))
        count = len(groups)
        ents = [(groups[0][0]['entry'], 0.0)]
    nodes = [(r['x'], r['y']) for r in rows if box[0] <= r['x'] <= box[1] and box[2] <= r['y'] <= box[3]
             and r['guid'] not in mine_g]                # the file's own nodes are rewritten, not obstacles
    gos = [(float(x), float(y)) for g, x, y in _tsv(run_mysql_query(
        f"SELECT guid, position_x, position_y FROM gameobject WHERE {inbox}"), 'gameobject') if int(g) not in mine_g]
    npcs = [(float(x), float(y)) for x, y in _tsv(run_mysql_query(
        f"SELECT position_x, position_y FROM creature WHERE {inbox}"), 'creature')]
    gr = Ground(det.f, maps, det.phases.fallback)
    kind = 'ore'

    def ok(x, y, z):
        if covered:
            h = gr.height(map_id, x, y)
            if not ((h is not None and h >= z + 3.0) or gr.wmos_at(map_id, x, y, z) or roof(det, map_id, x, y, z)):
                return False
        r = {'guid': 0, 'entry': ents[0][0], 'name': 'new', 'kind': kind, 'map': map_id, 'x': x, 'y': y, 'z': z,
             'phaseMask': phase_mask}
        vr = _node_views([r], det)
        if any(det.check(v['tmap'], x, y, z, kind) for v in vr):
            return False
        return not ground_hits(vr, gr)

    if wall:
        from lib.wmo_mesh import WmoMesh
        wm = WmoMesh(det, maps, det.phases.fallback, map_id, sum(xs) / len(xs), sum(ys) / len(ys),
                     only=wmo_names or None, rock=rock)
        if not len(wm.t):
            raise click.ClickException('--wall: no drawn WMO round the anchors')
        click.echo(f"WMO mesh: {', '.join(f'{n.rsplit(chr(47), 1)[-1]} ({c} tris)' for n, _u, c in wm.names)}", err=True)
        if not wm.rock.any():
            raise click.ClickException('--wall: name the cave rock textures with --rock. Textures (triangles): ' +
                                       ', '.join(f'{k} ({v})' for k, v in sorted(wm.materials.items(), key=lambda t: -t[1])))
        cands = node_add.wall_candidates(anc, map_id, wm, log=lambda t: click.echo(t, err=True))
    else:
        cands = node_add.candidates(anc, map_id)
    for av in avoid:
        q = [float(v) for v in av.split()]
        cands = [c for c in cands if math.hypot(c[0] - q[0], c[1] - q[1]) > (q[2] if len(q) > 2 else 6.0)]
    click.echo(f"{len(anc)} anchor spawn(s), {len(cands)} floor candidate(s), {len(nodes)} node(s) nearby", err=True)
    picks = node_add.pick(cands, count, spacing, nodes, gos, npcs, ok)
    if not picks:
        raise click.ClickException('no spot passes')
    click.echo(f"\n{'#':>2} {'X':>9} {'Y':>9} {'Z':>8}  nearest node")
    for i, (x, y, z) in enumerate(picks):
        nd = min((math.hypot(x - a, y - b) for a, b in nodes), default=0)
        click.echo(f"{i + 1:>2} {x:>9.2f} {y:>9.2f} {z:>8.2f}  {nd:.1f} yd")
    if wall and preview:
        from lib.wmo_view import sheet
        sheet(wm, picks, preview)
        click.echo(f'preview: {preview}')
    if len(picks) < count:
        click.echo(f"only {len(picks)} of {count} spots pass", err=True)
    if move_guids:
        if len(picks) < count:
            raise click.ClickException(f'only {len(picks)} spot(s) for {count} group(s): widen --near or add anchors')
        picks = node_add.assign([(g[0]['x'], g[0]['y']) for g in groups], picks)   # each group to a near spot
        for grp, (x, y, z) in zip(groups, picks):
            click.echo(f"   {' / '.join(str(r['guid']) for r in grp)}: was {grp[0]['x']:.2f} {grp[0]['y']:.2f} "
                       f"{grp[0]['z']:.2f} -> {x:.2f} {y:.2f} {z:.2f}")
    if not issue:
        click.echo('Dry run - pass --issue I-xxx to write the SQL.')
        return
    if move_guids:
        _node_move_write(path, issue, groups, picks)
        return

    own_pools = _ids(r'DELETE FROM pool_template WHERE entry IN \(([\d, ]+)\)')
    free_g = sorted(set(mine_g) | set(_free_go_guids(guid_block, ())))
    plo, phi = (int(v) for v in pool_block.split('-'))
    used_p = {int(r[0]) for r in _tsv(run_mysql_query(
        f"SELECT entry FROM pool_template WHERE entry BETWEEN {plo} AND {phi}"), 'pool_template')} - set(own_pools)
    free_p = [p for p in range(plo, phi + 1) if p not in used_p]
    need_g = len(picks) * len(ents)
    if len(free_g) < need_g or len(free_p) < len(picks) + 1:
        raise click.ClickException('guid or pool block too small')
    mother, spot_pools = free_p[0], free_p[1:len(picks) + 1]
    gids = free_g[:need_g]
    names = dict(_tsv(run_mysql_query(
        f"SELECT entry, name FROM gameobject_template WHERE entry IN ({','.join(str(e) for e, _ in ents)})"), 'got'))
    act = active if active is not None else max(1, len(picks) - 1)
    argv = sys.argv[sys.argv.index('nodes-add') + 1:] if 'nodes-add' in sys.argv else []
    if '--preview' in argv:                       # a scratch path, not part of the recipe
        del argv[argv.index('--preview'):argv.index('--preview') + 2]
    out = [f"-- {issue}: {label}: {len(picks)} spots x {'/'.join(names[str(e)] for e, _ in ents)}, "
           f"{act} up at once (zep world terrain nodes-add, ACF-170).",
           ("-- Spots on the drawn WMO floor against a cave wall (--wall, lib/node_add.py wall_candidates); pools follow"
            " the stock mine pattern:" if wall else
            "-- Spots on the navmesh around anchor spawns (lib/node_add.py); pools follow the stock mine pattern:"),
           "-- one spot pool (max 1) per spot holding the stacked entries, one mother pool over them.",
           "-- Generated - rerun nodes-add, do not hand-edit. Rows we own: DELETE + INSERT.",
           "-- Command: zep world terrain nodes-add " + ' '.join(
               shlex.quote(a) for a in argv), ""]
    allg = sorted(set(gids) | set(mine_g))
    allp = sorted({mother, *spot_pools} | set(own_pools))
    out += [f"DELETE FROM pool_gameobject WHERE guid IN ({', '.join(map(str, allg))});",
            f"DELETE FROM gameobject WHERE guid IN ({', '.join(map(str, allg))});",
            f"DELETE FROM pool_pool WHERE pool_id IN ({', '.join(map(str, allp))}) OR mother_pool IN ({', '.join(map(str, allp))});",
            f"DELETE FROM pool_template WHERE entry IN ({', '.join(map(str, allp))});", "",
            "INSERT INTO pool_template (entry, max_limit, description) VALUES",
            f"  ({mother}, {act}, '{label} - Master Pool - {act}/{len(picks)}'),"]
    out += [f"  ({sp}, 1, '{label} - Spot {i + 1}')" + (',' if i < len(picks) - 1 else ';')
            for i, sp in enumerate(spot_pools)]
    out += ["", "INSERT INTO pool_pool (pool_id, mother_pool, chance, description) VALUES"]
    out += [f"  ({sp}, {mother}, 0, '{label} - Spot {i + 1}')" + (',' if i < len(picks) - 1 else ';')
            for i, sp in enumerate(spot_pools)]
    go_rows, pg_rows = [], []
    k = 0
    for i, (x, y, z) in enumerate(picks):
        o = (2 * math.pi * i / len(picks) + 0.7) % (2 * math.pi)
        for e, ch in ents:
            g = gids[k]
            k += 1
            go_rows.append(f"  ({g}, {e}, {map_id}, 0, 0, 1, {phase_mask}, {x:.4f}, {y:.4f}, {z:.4f}, {o:.4f}, 0, 0, "
                           f"{math.sin(o / 2):.6f}, {math.cos(o / 2):.6f}, {respawn}, 255, 1, '', 0, "
                           f"'[{issue} nodes-add] {label} spot {i + 1}')")
            pg_rows.append(f"  ({g}, {spot_pools[i]}, {ch:g}, '{label} - Spot {i + 1} - {names[str(e)]}')")
    out += ["", f"INSERT INTO gameobject ({', '.join(_GO_COLS)}) VALUES", ',\n'.join(go_rows) + ';',
            "", "INSERT INTO pool_gameobject (guid, pool_entry, chance, description) VALUES", ',\n'.join(pg_rows) + ';']
    path.write_text('\n'.join(out) + '\n')
    click.echo(f"wrote {path}: guids {gids[0]}-{gids[-1]}, pools {mother} (mother), {spot_pools[0]}-{spot_pools[-1]}")
    click.echo(f'Apply: zep world sql modify -f "{path}" (pools and spawns load at boot)')


def _node_move_write(path, issue, groups, picks):
    """Merge nodes-add --move UPDATE blocks into a nodes-fix SQL file (header, keep lines and other
    guids kept; blocks sorted by map, guid like nodes-fix writes them)."""
    blocks = _node_sql_blocks(path)
    lines = path.read_text().splitlines() if path.exists() else []
    head = []
    for ln in lines:
        if _NODE_STMT_GUID.match(ln):
            break
        head.append(ln)
    head = [ln for ln in head if not re.match(r'^-- .*\(map \d+\): ', ln)]   # first block's comment
    while head and head[-1] == '':
        head.pop()
    if not head:
        head = [f"-- {issue}: herb / ore nodes moved back within reach (zep world terrain nodes-fix / nodes-add --move)."]
    for grp, (x, y, z) in zip(groups, picks):
        for r in grp:
            moved = math.hypot(x - r['x'], y - r['y'])
            blocks[r['guid']] = (f"-- {r['name']} (map {r['map']}): was {r['x']:.2f} {r['y']:.2f} {r['z']:.2f}, "
                                 f"moved {moved:.1f} yd onto the cave floor (nodes-add --move)",
                                 [f"UPDATE gameobject SET position_x = {x:.4f}, position_y = {y:.4f}, "
                                  f"position_z = {z:.4f} WHERE guid = {r['guid']};"])
    mapof = {g: int(m.group(1)) if (m := re.search(r'\(map (\d+)\)', cm)) else 0 for g, (cm, _) in blocks.items()}
    out = head + ['']
    for g in sorted(blocks, key=lambda g: (mapof[g], g)):
        cm, stm = blocks[g]
        out += ([cm] if cm else []) + stm
    path.write_text('\n'.join(out) + '\n')
    click.echo(f"wrote {len(blocks)} block(s) to {path}")
    owners = _node_sql_owners([r['guid'] for grp in groups for r in grp], path)
    for g, fs in sorted(owners.items()):
        click.echo(f"  WARNING guid {g} position also set in {', '.join(fs)} - one file must own it", err=True)
    click.echo(f'Apply: zep world sql modify -f "{path}" (spawns load at boot: live nodes move on the next '
               'worldserver restart)')


@terrain.command('nodes-shot')
@click.argument('outdir', type=click.Path(file_okay=False))
@click.option('--guid', '-g', 'guids', type=int, multiple=True, help='Node guid to shoot (repeatable)')
@click.option('--sql', 'sql_file', type=click.Path(exists=True, dir_okay=False), default=None,
              help='Shoot every guid a nodes-fix SQL file moves')
@click.option('--dist', default=6.0, show_default=True, help='Camera stand-off from the node (yd)')
@click.option('--slot', type=int, default=None, help='F-219 client slot (default: the one this session holds)')
@click.option('--map-wait', default=90, show_default=True, help='Seconds to wait after a map change')
@click.option('--phase', '-p', type=int, default=None,
              help='Shoot as a player with this phase mask (terrain-swap zones): .gm off + .modify phase, on the '
                   'ground that mask is drawn on; rows that mask cannot see are skipped')
@click.option('--was', is_flag=True,
              help="BEFORE shot: with --sql, stand at each guid's 'was X Y Z' (the comment) and shoot the LIVE node "
                   "there, no temp copy (the live spawn keeps its old spot until the restart)")
def terrain_nodes_shot(outdir, guids, sql_file, dist, slot, map_wait, phase, was):
    """Screenshot herb / ore nodes in the F-219 client at their current DB position (I-485).

    The client must already be in world on a GM account (zep client drive). Per node: .gm fly on and
    .go to the node's exact xyz (the temp copy spawns AT the character, so without fly a buried node's
    copy lands on the floor the character falls to), .revive / .gm on (mobs kill the character between
    rows), shrink the character, spawn a
    temp copy of the node (.gobject add temp - the DB row only reaches the live spawn on the next
    worldserver restart), then stand --dist yd off on open ground, as nearly opposite the nearest
    doodad as possible, third-person camera ~12 yd back, and shoot OUTDIR/<guid>_<name>.png.
    Read the PNGs yourself. Battleground maps (e.g. AV 30) cannot be reached with .go.

    \b
    Terrain-swap zones: a GM is in every phase and is drawn on BASE ground, so a plain run only
    shows the base view. --phase MASK plays the shot as a player with that mask instead: .gm off,
    .cheat god on, then per row .modify phase MASK (again after each .go: PhaseMgr recalculates on
    area changes) and a wait for ZepTerrain to push the swap (2 s poll + re-stream). The temp copy
    takes the character's phase. Files are named <guid>_<name>_p<MASK>.png. Rows the mask does not
    see (phaseMask & MASK = 0) are skipped. Pick one REACHABLE mask per ground (Gilneas: 2 base, 4 655,
    2048 656; the combined bit-2 masks 6/10/2050 need a skipped 14221, ACI-557), run once per mask.

    \b
    Examples:
        zep world terrain nodes-shot ~/wowtest/evidence/I-485/after -g 213471 -g 216491
        zep world terrain nodes-shot ~/wowtest/evidence/I-485/after --sql "zpaks/core-azerothcore/sql/zz_[I-485]_nodes_out_of_doodads.sql"
    """
    import time
    from commands import client as cl
    from lib.node_relocate import Ground, pick_view

    want = list(guids)
    old = {}
    if sql_file:
        blocks = _node_sql_blocks(Path(sql_file))
        if not guids:                       # -g with --sql = only those guids (was-xyz from the file)
            want += sorted(blocks)
        for g, (cm, _st) in blocks.items():
            mm = re.search(r'was (\S+) (\S+) (\S+?)[, ]', cm + ' ')
            if mm:
                old[g] = tuple(float(v) for v in mm.groups())
    if was and not old:
        raise click.UsageError('--was needs --sql with nodes-fix "was" comments')
    if not want:
        raise click.UsageError('give --guid or --sql')
    rows, maps, det = _node_rows(None, want, None, 'both', None)
    gr = Ground(det.f, maps, det.phases.fallback)
    found = {r['guid'] for r in rows}
    if phase is not None:
        skipped = [r['guid'] for r in rows if not r['phaseMask'] & phase]
        rows = [r for r in rows if r['phaseMask'] & phase]
        if skipped:
            click.echo(f"phase {phase} does not see {len(skipped)} row(s): {skipped}", err=True)
    cl._use_slot(slot if slot is not None else cl._default_slot(False))
    Path(outdir).mkdir(parents=True, exist_ok=True)
    gm = (".gm off", ".cheat god on", "/cleartarget", f".modify phase {phase}") if phase is not None else (".gm on",)
    cl.chat("/run for _,f in pairs({ElvUIInstallFrame,TutorialFrame,AchievementFrame}) do if f and f:IsShown() then f:Hide() end end",
            *gm,
            "/run TutorialFrame_HideAllAlerts=TutorialFrame_HideAllAlerts or function() end; SetCVar('showTutorials',0); "
            "SetCVar('cameraDistanceMax',20); SetCVar('cameraDistanceMaxFactor',1)")
    cur = None
    for r in sorted(rows, key=lambda r: (r['map'], r['guid'])):
        m, x, y, z = r['map'], r['x'], r['y'], r['z']
        if was:
            if r['guid'] not in old:
                continue
            x, y, z = old[r['guid']]
        # fly mode holds the character at the node's own z: .gobject add temp spawns at the character,
        # and without it a buried node's copy lands on whatever floor the character falls to (Uldaman 204943)
        cl.chat(".gm fly on", f".go xyz {x:.3f} {y:.3f} {z:.3f} {m}")
        time.sleep(map_wait if m != cur else 15)
        cur = m
        cl.chat(".revive", *gm, ".gm fly on", ".modify scale 0.1", "/run SetView(2) CameraZoomOut(12)")
        cl.chat(f".go xyz {x:.3f} {y:.3f} {z:.3f} {m}")
        time.sleep(2)
        tm = m
        if phase is not None:
            cl.chat("/cleartarget", f".modify phase {phase}")
            time.sleep(6)       # ZepTerrain poll + swap re-stream
            tm = det.phases.terrain_of(m, phase, x, y)
        if not was:
            cl.chat(f".gobject add temp {r['entry']}")
            time.sleep(2)
        vx, vy, o = pick_view(det, gr, tm, x, y, z, dist)
        cl.chat(f".go xyz {vx:.2f} {vy:.2f} {z + 1:.2f} {m} {o:.3f}")
        if phase is not None:
            cl.chat("/cleartarget", f".modify phase {phase}")
        time.sleep(5)
        sfx = (f"_p{phase}" if phase is not None else '') + ('_was' if was else '')
        out = Path(outdir) / f"{r['guid']}_{re.sub(r'[^A-Za-z0-9]+', '_', r['name'])}{sfx}.png"
        cl._shot(str(out))
        click.echo(f"{r['guid']} {r['name']} map {m} -> {out}")
    cl.chat(".gm fly off", *((".cheat god off",) if phase is not None else ()))
    missing = set(want) - found                     # phase-skipped rows were reported above
    if missing:
        click.echo(f"not herb/ore node spawns, skipped: {sorted(missing)}", err=True)


@terrain.command('refs')
@click.argument('tiles', nargs=-1)
@click.option('--zpak', default='patch-open-azeroth', show_default=True,
              help='Zpak whose parsed-assets ADTs are audited (TILES are globs under its WORLD/MAPS)')
@click.option('--write-recipe', 'recipe_out', type=click.Path(dir_okay=False), default=None,
              help='Write (or merge into) an adt-place recipe with a doodad_refs step per tile')
@click.option('--json', 'json_out', type=click.Path(dir_okay=False), default=None,
              help='Also dump the full findings as JSON')
def terrain_refs(tiles, zpak, recipe_out, json_out):
    """Find ADT doodads with no client collision in part of their footprint (missing MCRF refs, ACI-496).

    The client only tests a unit against the doodads listed in the MCRF of the map chunk (33.3 yd
    cell) it stands over (CMapChunk::CreateRefs / GetDoodadDefFacets). A doodad missing from a
    chunk's list still renders, but the player walks or FALLS THROUGH it there. The server's vmaps
    are unaffected, so `.gps` shows a FloorZ on the deck while the client drops through it.

    A chunk must list a doodad when one of the doodad's collision triangles overlaps the chunk's
    cell (stock Blizzard tiles pass: 0-2 misses, all tree canopies). Collision that spills over the
    tile edge is the neighbour tile's job (its own copy of the doodad, same uid) and is not fixed.

    \b
    Examples:
      zep world terrain refs 'KALIMDOR/KALIMDOR_35_41.ADT'
      zep world terrain refs 'KALIMDOR/*.ADT' --json /path/findings.json
      zep world terrain refs 'KALIMDOR/KALIMDOR_35_41.ADT' \\
          --write-recipe zpaks/patch-open-azeroth/adt_refs.json
      zep build adt-place -r zpaks/patch-open-azeroth/adt_refs.json   # then patch-mpq -p O --build

    Trap: an adt-place recipe entry is pinned to the tile's base_sha256, so write refs fixes into
    their own recipe file (base = the tile as it is now), never into an entry already applied.
    """
    import json
    from lib.adt_placement import sha256
    from lib.adt_refs import audit_tile, detector

    craft = Path(__file__).resolve().parents[2]
    root = craft / 'zpaks' / zpak / 'mpq' / 'parsed-assets'
    maps = root / 'WORLD' / 'MAPS'
    paths = sorted({p for pat in (tiles or ('*/*.ADT',)) for p in maps.glob(pat.upper())})
    paths = [p for p in paths if re.fullmatch(r'[A-Z0-9_]+_\d+_\d+\.ADT', p.name)]
    if not paths:
        raise click.ClickException(f'no ADT tiles matched under {maps}')
    det = detector()
    findings = []
    for p in paths:
        r = audit_tile(det, p)
        if len(det.models) > 3000:
            det.models.clear()
        if r['missing']:
            findings.append(r)
            click.echo(f"{p.relative_to(root)}: {len(r['missing'])} doodads lack refs")
            for m in r['missing']:
                click.echo(f"    uid {m['uid']:>7} {m['model'].rsplit('/', 1)[-1]:<40} at {m['pos']} "
                           f"chunks {m['chunks']}")
    total = sum(len(f['missing']) for f in findings)
    click.echo(f'{len(paths)} tiles scanned, {len(findings)} with missing refs, {total} doodads')
    if json_out:
        Path(json_out).write_text(json.dumps(findings, indent=1) + '\n')
    if recipe_out and findings:
        rp = Path(recipe_out)
        recipe = json.loads(rp.read_text()) if rp.exists() else {
            '_comment': 'Doodad MCRF refs: list each doodad in every chunk its collision mesh overlaps, '
                        'so the client collides with it there (zep world terrain refs, ACI-496).',
            'target_zpak': zpak, 'placements': {}}
        for f in findings:
            p = Path(f['tile'])
            rel = str(p.relative_to(root))
            recipe['placements'][rel] = {
                'base_sha256': sha256(p.read_bytes()),
                'doodad_refs': [{'uid': m['uid'], 'chunks': m['chunks'],
                                 'note': m['model'].rsplit('/', 1)[-1]} for m in f['missing']]}
        rp.write_text(json.dumps(recipe, indent=2) + '\n')
        click.echo(f'recipe written: {rp} ({len(findings)} tiles)')


def _route_map(source: str, key: int):
    """Map id of the creature(s) that walk a route, or None."""
    q = {'script': f"SELECT map FROM creature WHERE id = {key} LIMIT 1",
         'smart': f"SELECT map FROM creature WHERE id = {key} LIMIT 1",
         'path': (f"SELECT c.map FROM creature_addon a JOIN creature c ON c.guid = a.guid "
                  f"WHERE a.path_id = {key} UNION SELECT c.map FROM creature_template_addon a "
                  f"JOIN creature c ON c.id = a.entry WHERE a.path_id = {key} LIMIT 1")}[source]
    rows = _tsv(run_mysql_query(q), 'route map')
    return int(rows[0][0]) if rows else None


def _route_walker(source: str, key: int) -> str:
    """'name (entry)' of who walks the route, marked when it may fly or hover (then OVER is expected)."""
    if source == 'path':
        q = (f"SELECT t.entry, t.name, IFNULL(m.Flight, 0), IFNULL(m.Ground, 1) FROM creature_addon a "
             f"JOIN creature c ON c.guid = a.guid JOIN creature_template t ON t.entry = c.id "
             f"LEFT JOIN creature_template_movement m ON m.CreatureId = t.entry WHERE a.path_id = {key} "
             f"UNION SELECT t.entry, t.name, IFNULL(m.Flight, 0), IFNULL(m.Ground, 1) FROM creature_template_addon a "
             f"JOIN creature_template t ON t.entry = a.entry LEFT JOIN creature_template_movement m "
             f"ON m.CreatureId = t.entry WHERE a.path_id = {key} LIMIT 1")
    else:
        q = (f"SELECT t.entry, t.name, IFNULL(m.Flight, 0), IFNULL(m.Ground, 1) FROM creature_template t "
             f"LEFT JOIN creature_template_movement m ON m.CreatureId = t.entry WHERE t.entry = {key}")
    rows = _tsv(run_mysql_query(q), 'walker')
    if not rows:
        return 'no walker (orphan path or SAI-started)'
    e, name, flight, ground = rows[0]
    tag = ' FLIES' if flight not in ('0', 'NULL') else (' HOVERS' if ground == '2' else '')
    return f"{name} ({e}){tag}"


def _route_points(source: str, key: int):
    """[(id, x, y, z, extra)] in walk order.

    extra = (waittime, comment) for script routes, smoothTransition (0/1) for path routes, None for smart.
    """
    from lib.route_ground import SOURCES
    table, kcol, pcol, xc, yc, zc = SOURCES[source]
    extra = {'script': ", waittime, IFNULL(point_comment, '')", 'path': ', smoothTransition'}.get(source, '')
    rows = _tsv(run_mysql_query(f"SELECT {pcol}, {xc}, {yc}, {zc}{extra} FROM {table} "
                                f"WHERE {kcol} = {key} ORDER BY {pcol}"), 'route')
    ex = {'script': lambda r: (int(r[4]), r[5] if len(r) > 5 else ''),
          'path': lambda r: int(r[4])}.get(source, lambda r: None)
    return [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), ex(r)) for r in rows]


def _route_unpathed(source: str, pts) -> set:
    """Destination point ids whose incoming leg is a raw spline (no pathfinding).

    script_waypoint escorts: every leg (npc_escortAI -> MovebyPath, straight lines).
    waypoint_data: legs into a smoothTransition=1 point (Catmull-Rom spline, node Z
    snapped with UpdateAllowedPositionZ at run time); smoothTransition=0 legs are
    pathfound (MoveSplineInit::MoveTo generatePath). SAI `waypoints`: pathfound.
    """
    if source == 'script':
        return {p[0] for p in pts}
    if source == 'path':
        return {p[0] for p in pts if p[4]} if len(pts) > 2 else set()
    return set()


@terrain.command('route')
@click.option('--source', '-s', type=click.Choice(['script', 'path', 'smart']), default='script',
              show_default=True, help='script = script_waypoint (C++ escorts), path = waypoint_data, '
              'smart = waypoints (SAI)')
@click.option('--id', 'ids', type=int, multiple=True, help='Route key: escort entry / path id (repeatable)')
@click.option('--near', type=str, default=None,
              help='"X Y [R]": every route of every source with a point within R yd (default 150); needs --map')
@click.option('--map', '-m', 'map_id', type=int, default=None, help='Map id (default: from the walker\'s spawn)')
@click.option('--over', type=float, default=1.0, show_default=True, help='Flag a segment this far above the floor')
@click.option('--under', type=float, default=0.5, show_default=True, help='Flag a segment this far under the floor')
@click.option('--fix', 'fix_out', type=click.Path(), default=None,
              help='Write refit SQL for the --id routes to this file (one route source per run)')
@click.option('--lift', type=float, default=0.02, show_default=True,
              help='Height above the floor for refit points (ground walkers: origin at the feet)')
@click.option('--tol', type=float, default=0.25, show_default=True,
              help='Densify until no segment strays more than this from the floor')
@click.option('--no-densify', is_flag=True, help='Refit only the Z of existing points (keeps point ids)')
@click.option('--all', 'show_all', is_flag=True, help='List every segment, not only flagged ones')
@click.option('--decks', is_flag=True,
              help='Use the navmesh as the floor where it runs >=1 yd over the heightmap (real bridges / WMO floors)')
@click.option('--maps-dir', type=click.Path(exists=True), default=str(MAPS_DIR))
@click.option('--mmaps-dir', type=click.Path(exists=True), default=str(MMAPS_DIR))
def terrain_route(source, ids, near, map_id, over, under, fix_out, lift, tol, no_densify, show_all,
                  decks, maps_dir, mmaps_dir):
    """Check waypoint routes against the ground, segment by segment (ACI-228).

    A route is ONE spline through its points: straight lines, no pathfinding,
    no ground following. So the ground is sampled every yard BETWEEN points,
    not just at them. A segment flagged UNDER walks through the hill (and a
    unit below the floor reads as "in air" server-side); OVER walks on air.
    Typical after the Open Azeroth terrain changed under stock routes.

    Floor = server .map heightmap (== client .gps GroundZ). It cannot see
    WMO decks / bridges. "decks N" = N yd where the navmesh runs >= 1 yd over
    the heightmap: a HINT (Recast also bulges over dips and rocks). If the
    route really crosses a bridge, rerun with --decks (floor = navmesh - 0.3).

    --fix writes idempotent SQL that puts every point on the floor (+--lift)
    and, unless --no-densify, adds ground points until each segment stays
    within --tol of the floor:
      script  DELETE + INSERT of the whole route, renumbered 0..N. The C++
              escort's WaypointReached cases use the OLD ids: the old->new
              map is printed; move every case to its new id (same commit).
              Waittimes and comments stay on the original points.
      path/smart  Z-only UPDATE per point (ids are referenced by SAI;
              densify is not offered for them).

    Which legs are checked: only legs that are raw splines. script_waypoint
    escorts: every leg (straight lines). waypoint_data: legs into a
    smoothTransition=1 point (Catmull-Rom curve, sampled here as a straight
    line: close, not exact). smoothTransition=0 waypoint_data legs and SAI
    `waypoints` are pathfound on the navmesh: for those only points are
    checked (under by --under, or over by --over + 1).

    Traps:
      - Hand-placed cliff/air routes and flyers (CanFly/DisableGravity
        escorts) must stay off the ground: check the walker first.
      - Waypoint data loads at worldserver start: the fix needs a restart.
      - Ground units only. Lift for hover/model-origin-above-feet creatures
        (wyverns, ACI-228: +1.0) must be given with --lift.

    Examples:
        zep world terrain route --id 10427
        zep world terrain route --near "-5000 -1000 300" -m 1
        zep world terrain route --id 10427 --fix 'zpaks/x/sql/zz_[I-228]_paoka_route.sql'
        zep world terrain route -s path --id 211490 --fix out.sql --no-densify --lift 1.0
    """
    from lib.route_ground import Floor, SOURCES, scan, refit

    routes = []                                   # (source, key)
    if near:
        if map_id is None:
            raise click.ClickException('--near needs --map')
        parts = [float(v) for v in near.split()]
        nx, ny, nr = parts[0], parts[1], parts[2] if len(parts) > 2 else 150.0
        for src, (table, kcol, _p, xc, yc, _z) in SOURCES.items():
            rows = _tsv(run_mysql_query(
                f"SELECT DISTINCT {kcol} FROM {table} WHERE {xc} BETWEEN {nx - nr} AND {nx + nr} "
                f"AND {yc} BETWEEN {ny - nr} AND {ny + nr}"), src)
            for r in rows:
                m = _route_map(src, int(r[0]))
                if m in (None, map_id):
                    routes.append((src, int(r[0])))
    routes += [(source, i) for i in ids]
    if not routes:
        raise click.ClickException('Give --id or --near')
    if fix_out and (near or len({s for s, _ in routes}) > 1):
        raise click.ClickException('--fix works on --id routes of one --source')

    floors, flagged, sql = {}, 0, []
    for src, key in routes:
        m = map_id if map_id is not None else _route_map(src, key)
        if m is None:
            click.echo(f"{src} {key}: no spawn to take the map from - give --map", err=True)
            continue
        pts = _route_points(src, key)
        if len(pts) < 2:
            continue
        if m not in floors:
            floors[m] = Floor(Path(maps_dir), Path(mmaps_dir), MMAP_QUERY_BIN, m, use_decks=decks)
        fl = floors[m]
        prow, srow = scan([p[:4] for p in pts], fl)
        raw = _route_unpathed(src, pts)
        srow = [s for s in srow if s[1] in raw]
        bad = [s for s in srow if s[3] > over or s[5] < -under]
        badpt = [] if raw else [p for p in prow if p[3] is not None and (p[3] > over + 1.0 or p[3] < -under)]
        flagged += bool(bad or badpt)
        legs = f"{len(bad)} flagged segment(s)" if raw else f"pathfound legs, {len(badpt)} flagged point(s)"
        click.echo(f"{src} {key} (map {m}) {_route_walker(src, key)}: {len(pts)} points, {legs}")
        for p in badpt:
            click.echo(f"  point {p[0]:>4}  z {p[1]:8.2f}  floor {p[2]:8.2f}  dz {p[3]:6.2f}")
        for s in (srow if show_all else bad):
            tag = ('  UNDER' if s[5] < -under else '') + ('  OVER' if s[3] > over else '')
            click.echo(f"  {s[0]:>4} -> {s[1]:<4} {s[2]:6.1f} yd   over {s[3]:5.2f} @{s[4]:5.1f}   "
                       f"under {s[5]:6.2f} @{s[6]:5.1f}{'   decks ' + str(s[7]) if s[7] else ''}{tag}")
        if fix_out:
            sql.append(_route_fix_sql(src, key, pts, refit(pts, fl, lift=lift, tol=tol,
                                                         densify=(src == 'script' and not no_densify))))
    if fix_out:
        Path(fix_out).write_text('\n'.join(sql))
        click.echo(f"SQL written: {fix_out}")
    click.echo(f"{flagged}/{len(routes)} route(s) flagged")


@terrain.command('route-oa')
@click.option('--id', 'ids', type=int, multiple=True, help='Only these waypoint_data path ids (repeatable)')
@click.option('--map', '-m', 'map_id', type=click.Choice(['0', '1', '530', '534', '543']), default=None,
              help='Only this map (default: every map Open Azeroth ships tiles for)')
@click.option('--min-shift', type=float, default=0.3, show_default=True,
              help='Flag when the OA ground is this far from the stock ground and from the point')
@click.option('--points', 'show_points', is_flag=True, help='List every flagged point, not one line per path')
@click.option('--json-out', type=click.Path(dir_okay=False), default=None,
              help='Write the flagged points as [["path:point", map, x, y, oa ground]] for a .gps floor probe')
def terrain_route_oa(ids, map_id, min_shift, show_points, json_out):
    """Find patrol points left on STOCK ground under Open Azeroth terrain (ACI-426).

    Compares every waypoint_data point of a spawned walker (creature_addon / creature_template_addon
    path_id) on the client's own ground: stock ADT against the shipped PATCH-O ADT. Flags a point that
    sits on stock ground where OA raised or lowered the ground: the walker's leg ends at that raw z,
    so it sinks into the hill or walks on air. Read only; about 20 s for all maps.

    Traps:
      - Terrain only. OA put structures over some of these spots and caves run under others: read the
        server floor (.gps FloorZ, 0.3 and 6 yd over the ground) before writing a z, and drop cave
        paths that only cross stock ground by chance (Elder Rage Scar 510420).
      - A point further than 1.5 yd from the stock ground (bridges, WMO floors, caves) is never flagged.
      - Waypoint data loads at worldserver start: a fix needs a restart.

    Examples:
        zep world terrain route-oa
        zep world terrain route-oa --id 231200 --points
    """
    from lib.env import ASSET_LIBRARY_PATH
    from lib.oa_routes import MAPS, OaGround, sweep

    maps = map_id or ','.join(map(str, MAPS))
    cond = f"c.map IN ({maps})" + (f" AND w.id IN ({','.join(map(str, ids))})" if ids else '')
    cols = 'c.map, w.id, w.point, w.position_x, w.position_y, w.position_z, t.entry, t.name'
    rows = _tsv(run_mysql_query(
        f"SELECT DISTINCT {cols} FROM waypoint_data w JOIN creature_addon a ON a.path_id = w.id "
        f"JOIN creature c ON c.guid = a.guid JOIN creature_template t ON t.entry = c.id WHERE {cond} UNION "
        f"SELECT DISTINCT {cols} FROM waypoint_data w JOIN creature_template_addon a ON a.path_id = w.id "
        f"JOIN creature c ON c.id = a.entry JOIN creature_template t ON t.entry = c.id WHERE {cond}"), 'route-oa')
    walker = {int(r[1]): f'{r[7]} ({r[6]})' for r in rows}
    points = {(int(r[0]), int(r[1]), int(r[2]), *map(float, r[3:6])) for r in rows}
    zpaks = Path(__file__).resolve().parents[2] / 'zpaks'
    ground = OaGround(zpaks / 'patch-open-azeroth/mpq/parsed-assets/WORLD/MAPS', ASSET_LIBRARY_PATH / 'STOCK' / 'files')
    checked, hits = sweep(points, ground, min_shift)
    paths = {}
    for p in hits:
        paths.setdefault((p.map, p.path), []).append(p)
    for (m, path), pts in paths.items():
        dz = [p.oa - p.z for p in pts]
        click.echo(f"map {m} path {path} {walker[path]}: {len(pts)} point(s) on {pts[0].tile}, "
                   f"OA ground {min(dz):+.2f}..{max(dz):+.2f} from the point")
        for p in pts if show_points else ():
            click.echo(f"  point {p.point:>4}  {p.x:9.2f} {p.y:9.2f}  z {p.z:8.2f}  stock {p.stock:8.2f}  oa {p.oa:8.2f}")
    if json_out:
        Path(json_out).write_text(json.dumps([[f'{p.path}:{p.point}', p.map, p.x, p.y, p.oa] for p in hits]))
    click.echo(f"{len(hits)} point(s) on {len(paths)} path(s) flagged, {checked} points on OA tiles checked")


def _route_fix_sql(src, key, pts, new):
    """SQL for one refit route; prints the old->new id map for script routes."""
    from lib.route_ground import SOURCES
    table, kcol, pcol, _x, _y, zc = SOURCES[src]
    if src != 'script':
        return '\n'.join(f"UPDATE `{table}` SET `{zc}` = {z:.3f} WHERE `{kcol}` = {key} AND `{pcol}` = {pid};"
                         for (pid, _x2, _y2, z, _e) in new) + '\n'
    lines = [f"-- script_waypoint {key}: {len(pts)} points refit to the floor, {len(new)} after densify",
             f"-- old pointid -> new pointid (move the C++ WaypointReached cases):"]
    remap = [(o, n) for n, (o, *_r) in enumerate(new) if o is not None]
    lines.append('--   ' + ', '.join(f"{o}->{n}" for o, n in remap))
    click.echo('  id map: ' + ', '.join(f"{o}->{n}" for o, n in remap if o != n or True))
    lines.append(f"DELETE FROM `script_waypoint` WHERE `entry` = {key};")
    lines.append("INSERT INTO `script_waypoint` (`entry`, `pointid`, `location_x`, `location_y`, "
                 "`location_z`, `waittime`, `point_comment`) VALUES")
    vals = []
    for n, (o, x, y, z, extra) in enumerate(new):
        wait, comment = extra if extra else (0, '')
        if o is None:
            comment = 'ground point'
        elif o != n:
            comment = (f"was {o}" + (f" - {comment}" if comment else ''))
        vals.append(f"({key}, {n}, {x:.3f}, {y:.3f}, {z:.3f}, {wait}, '{comment.replace(chr(39), chr(39) * 2)}')")
    lines.append(',\n'.join(vals) + ';')
    return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------------------------------------
# ACF-223L terrain swaps (Lost Isles 4720, Gilneas 4714 / ACI-562)
# ---------------------------------------------------------------------------------------------
@terrain.command('swap-tiles')
@click.argument('zone', type=int)
@click.option('--out', type=click.Path(file_okay=False), default=None,
              help='Write here instead of the zone zpak parsed-assets/WORLD/MAPS (gates, previews)')
def terrain_swap_tiles(zone, out):
    """Ship a zone's Cata terrain-swap tiles into its zpak (ACF-223L).

    Reads cli/data/terrain_swaps.json[ZONE]: the Cata split tiles of every swap map (+ also_copy
    dirs) are re-tiled by the zone's tile offset and their doodad (MDDF) AND WMO (MODF) uniqueIds
    reconciled against the OA base tiles (same object = base uid, else ZepTerrainPhase double-places
    it). OA renumbered every uid, so a Cata WMO straddling the swap edge otherwise loads twice: units
    link to one copy, the camera can locate in the other, and every unit inside vanishes while the
    walls still draw (ACI-600 Greymane Manor, phase 8). After a base-tile change (adt-place,
    adt-donor-diff) re-run this, or the new base objects double up in the swap phases. Output goes to
    <zpak>/mpq/parsed-assets/WORLD/MAPS/<DIR>/ - pack with `zep build patch-mpq -p T --build`,
    NEVER --parse-build (source-assets is empty and would clobber it).

    Traps: Lost Isles WDTs carry MPHD flags from wdt_flags.json (I-119) - re-run
    `zep build adt-place -r zpaks/zep-lost-isles-terrain/wdt_flags.json` after a real 4720 run.
    Cata-only doodads/textures the tiles name ship nowhere (checkered cube, green `_s` ground):
    sweep MMDX/MWMO/MTEX + `_s` against the served MPQs after a new zone (I-387, ACI-562).
    Gate after any edit: `swap-tiles 4720 --out /tmp/x` must equal the zpak's tiles (WDT aside).

    Example: zep world terrain swap-tiles 4714
    """
    from lib.terrain_swap_build import swap_tiles
    swap_tiles(zone, out=out, log=click.echo)


@terrain.command('swap-server-maps')
@click.argument('zone', type=int)
@click.option('--data', 'data_dir', type=click.Path(file_okay=False), default=None,
              help='Server data dir (default: /workspace/project/data); maps/ must hold the base map tiles')
@click.option('--stage-navmesh', 'stage', type=click.Path(file_okay=False), default=None,
              help='Also stage the mmaps_generator input for the swap maps here (inside data/, e.g. data/swapnav)')
@click.option('--stage-only', is_flag=True,
              help='Only stage the navmesh input (leave the live data/maps swap files alone)')
def terrain_swap_server_maps(zone, data_dir, stage, stage_only):
    """Server terrain for a zone's swap maps: data/maps/<swap><YY><XX>.map (ACF-223L, I-385).

    Written straight from the shipped Cata roots (no MCIN, map_extractor cannot read them), area
    copied from the base map's own .map, modern MH2O liquid remapped like the client (WXL
    LiquidRemapData). The core loads them only for maps whose phase_definitions carry that
    terrainswapmap, at boot. Navmesh: --stage-navmesh data/swapnav, then `swap-navmesh ZONE`.
    Re-run both after any full extraction or base-tile edit in the window (ACI-376): the swap
    navmesh holds copies of the base tiles around the swapped ones.
    goblin_gen/phase.py keeps a donor terrainswapmap only once these files exist: run this first.

    Server-only swaps (terrain_swaps.json "<zone>".server_swaps, ACI-558: id 653 = Two By Sea)
    are navmesh variants: no live .map files; the stage gets base .map copies plus the base
    vmtree/vmtiles with the listed gameobject spawns injected as real files (base vmaps are
    never written: the other staged tiles are hard links). `swap-navmesh` builds them like the
    others. Re-stage after moving one of those gameobjects, then run
    `zep world terrain swap-deck-check ZONE`. Restaging clears the zone's old stage mmaps.

    Example: zep world terrain swap-server-maps 4714 --stage-navmesh /workspace/project/data/swapnav
             zep world terrain swap-server-maps 4714 --stage-navmesh /workspace/project/data/swapnav --stage-only
    """
    from lib.terrain_swap_build import DATA, stage_navmesh, swap_server_maps
    if stage_only and not stage:
        raise click.UsageError("--stage-only needs --stage-navmesh DIR")
    if not stage_only:
        swap_server_maps(zone, data=data_dir or DATA, log=click.echo)
    if stage:
        stage_navmesh(zone, stage, data=data_dir or DATA, log=click.echo)


@terrain.command('swap-navmesh')
@click.argument('zone', type=int)
@click.option('--stage', type=click.Path(exists=True, file_okay=False), default='/workspace/project/data/swapnav',
              help='The navmesh stage dir (default data/swapnav)')
@click.option('--threads', type=int, default=3, show_default=True)
@click.option('--no-install', is_flag=True, help='Build in the stage only, leave data/mmaps alone')
def terrain_swap_navmesh(zone, stage, threads, no_install):
    """Build a zone's swap navmeshes from the stage and install them in data/mmaps (ACI-376).

    Stage first (`swap-server-maps ZONE --stage-navmesh data/swapnav --stage-only`). Runs the
    mmaps_generator of the last core build in this container, no host step. Installs only when
    every staged tile built with the live mmap version. The worldserver needs a restart after.

    Example: /workspace/scripts/ac-heavy 4 -- python3 -m cli.zep world terrain swap-navmesh 4720
    """
    from lib.terrain_swap_build import build_navmesh
    build_navmesh(zone, stage, threads=threads, install=not no_install, log=click.echo)


@terrain.command('swap-deck-check')
@click.argument('zone', type=int)
@click.option('--stage', type=click.Path(file_okay=False), default='/workspace/project/data/swapnav',
              help='The navmesh stage dir (default data/swapnav)')
def terrain_swap_deck_check(zone, stage):
    """Prove a server-only swap's injected gameobjects sit where the server draws them (ACI-558).

    For each server swap of ZONE: every world-DB creature spawn inside one of its gameobjects'
    bounds must stand (<= 1 yd) on a floor of the injected model, read back from the staged
    vmtiles with mmaps_generator's own transform. A wrong yaw, position or slot misses by metres.
    Exit 1 when any spawn has no floor.

    Example: zep world terrain swap-deck-check 4714
    """
    from lib.terrain_swap_build import deck_check
    ok, total = deck_check(zone, stage, log=click.echo)
    if ok != total:
        raise SystemExit(1)


@terrain.command('deck-navmesh')
@click.argument('key')
@click.option('--stage', type=click.Path(file_okay=False), default=None,
              help='Work folder on the same share as data/ (default data/deck-KEY, removed after an install)')
@click.option('--no-install', is_flag=True, help='Build in the stage only, leave data/ alone')
@click.option('--bare', is_flag=True, help='Control: build without the objects (equals a tile that never had them)')
def terrain_deck_navmesh(key, stage, no_install, bare):
    """Make a moored ship's deck walkable for pets and creatures in the base navmesh (ACI-588).

    KEY names an entry of cli/data/deck_navmesh.json: spawned gameobjects that are always there. Their
    models are injected into a copy of the vmaps, the map tiles they touch are rebuilt (seconds) and put in
    data/mmaps. server_models there also gives a custom M2 (a gangplank) server collision: without it a
    unit on it is pulled down to the water, whatever the navmesh says. Base vmtiles are never changed.

    Needs a worldserver restart. Run again after the object moved or after a vmap / mmap re-extraction
    (both overwrite the result). Objects of one phase only, or summoned ones: `swap-server-maps`.
    Check the legs offline first: --no-install, then cli/lib/navmesh_checker/mmap_query SMOOTH on a folder
    of links to data/mmaps with the new tile put over it.

    Example: zep world terrain deck-navmesh rutheran-ship
    """
    import shutil
    from lib.deck_navmesh import build
    from lib.terrain_swap_build import DATA
    work = stage or f"{DATA}/deck-{key}"
    install = not (no_install or bare)
    build(key, work, install=install, bare=bare, log=click.echo)
    if install:
        shutil.rmtree(work)
    else:
        click.echo(f"built in {work}/mmaps")


@terrain.command('swap-worldmap')
@click.argument('zones', type=int, nargs=-1)
@click.option('--check', is_flag=True, help='Only report whether the art and ZepTerrainMapData.lua are current')
def terrain_swap_worldmap(zones, check):
    """World-map art that follows the terrain swap (ACI-565, ACF-223L).

    Per zone in cli/data/terrain_swaps.json with a "worldmap" entry (default: all): compares each
    swap dir's Cata 4.3.4 WorldMapArea art (whitemane-15595 extract) with the base art the client
    draws today (stock < PATCH letters), ships only the pieces that differ as
    Interface/WorldMap/<Dir>/<Dir>_<piece>.blp into the zone's art zpak, deletes stale ones, and
    regenerates zep-terrain ZepTerrainRecv/ZepTerrainMapData.lua (the piece list the
    ZepTerrainRecv SetTexture hook rewrites while WarcraftXL_GetTerrainPhase() returns <Dir>).

    Pieces = detail tiles <base>1..12 + every worldmapoverlay 256-px piece of our base row. Refuses a
    variant whose Cata bounds differ from the Cata base row (the arrow/coords would be wrong: only the
    art swaps, never the projection). Cata names can run opposite to ours (Lost Isles terrain1 =
    Town-In-A-Box = LostIslesPhase2); prove a new mapping by composing the art fully explored.

    Then: Gilneas art (zep-gilneas-terrain, parsed-assets) -> `zep build patch-mpq -p T --build`;
    Lost Isles art (zep-goblin-start, source-assets) -> next PATCH-Z build; the Lua ->
    `zep build patch-mpq -p A --parse-build`.

    Example: zep world terrain swap-worldmap            (all zones)
             zep world terrain swap-worldmap 4714 --check
    """
    from lib.terrain_swap_worldmap import build, write_lua, zones_with_worldmap
    stale = 0
    for z in zones or zones_with_worldmap():
        click.echo(f"zone {z}:")
        stale += build(z, check=check, log=click.echo)
    lua_ok = write_lua(check=check)
    if check:
        click.echo(f"{stale} art file(s) stale; ZepTerrainMapData.lua " + ("current" if lua_ok else "STALE"))
        if stale or not lua_ok:
            raise SystemExit(1)
    else:
        click.echo("wrote ZepTerrainMapData.lua")


@terrain.command('swap-driver')
@click.option('--check', is_flag=True, help='Only report whether ZepTerrain.lua is current')
def terrain_swap_driver(check):
    """Regenerate the phasemask rules in zpaks/zep-terrain/ale/ZepTerrain.lua (ACF-223L).

    One rule list per configured zone (terrain_swaps.json) from live phase_definitions, in entry
    order, `false` = base terrain. The Lua resolves a player's mask like core
    TerrainSwapInfo::Resolve (exact match, else bit 1 = base, else every overlapping rule must
    agree), so OR-flag rows (Gilneas mask 8|16 = 24) land on the same terrain as on the server.
    Live at the next worldserver restart (ALE bind mount; `.reload ALE` also works).
    """
    from lib.terrain_swap_build import write_driver
    ok, rules = write_driver(check=check)
    for z, r in sorted(rules.items()):
        click.echo("zone %d: %s" % (z, ", ".join("%d->%s" % (pm, d or "base") for pm, d in r)))
    if check:
        click.echo("ZepTerrain.lua is " + ("current" if ok else "STALE - run without --check"))
        if not ok:
            raise SystemExit(1)
    else:
        click.echo("wrote ZepTerrain.lua")
