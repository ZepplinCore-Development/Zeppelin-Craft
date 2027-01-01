"""
Creature scaling commands for Zeppelin-Craft CLI.

Commands:
    zep creature normal     Run Normal Convertor (de-L33TER)
    zep creature elite      Run Elite Scaler
    zep creature heroic     Generate heroic & mythic creature templates
    zep creature mythic-outland  Generate Outland Mythic creatures
    zep creature posture    Hunched or upright body per orc male NPC (ACI-458)
    zep creature all        Run all creature scaling scripts
"""

from pathlib import Path

import click


@click.group()
@click.pass_context
def creature(ctx):
    """Creature scaling and conversion tools."""
    pass


@creature.command('normal')
@click.option('--output', '-o', type=click.Path(), default=None,
              help='Output SQL file path (default: zpaks/zep-creatures/sql/zz_de-L33TER.sql)')
@click.option('--seed', '-s', type=int, default=None,
              help='Random seed for reproducible output')
@click.option('--quiet', '-q', is_flag=True, help='Suppress per-creature output')
@click.pass_context
def creature_normal(ctx, output, seed, quiet):
    """Run Normal Creature Convertor (de-L33TER).

    Reverts IPP elite restorations to normal rank with adjusted stats.
    Zeppelin uses Autobalance for difficulty scaling instead of vanilla
    elite mobs in open world zones.
    """
    craft_root = ctx.obj['craft_root']

    if output is None:
        from lib.creature.normal import OUTPUT_FILENAME
        output_path = craft_root / 'zpaks' / 'zep-creatures' / 'sql' / OUTPUT_FILENAME
    else:
        output_path = Path(output)

    click.echo("Normal Creature Convertor (de-L33TER)")
    click.echo(f"Output: {output_path}")
    if seed is not None:
        click.echo(f"Seed: {seed}")
    click.echo()

    try:
        from lib.creature.normal import run
        processed, not_found = run(
            output_path=output_path,
            seed=seed,
            verbose=not quiet
        )

        click.echo()
        click.echo(f"Processed: {processed} creatures")
        if not_found > 0:
            click.echo(click.style(f"Not found: {not_found} creatures", fg='yellow'))
        click.echo(click.style(f"Output written: {output_path}", fg='green'))

    except FileNotFoundError as e:
        raise click.ClickException(str(e))
    except Exception as e:
        raise click.ClickException(f"Failed: {e}")


@creature.command('elite')
@click.option('--output', '-o', type=click.Path(), default=None,
              help='Output SQL file path (default: zpaks/zep-creatures/sql/...)')
@click.option('--seed', '-s', type=int, default=None,
              help='Random seed for reproducible output')
@click.option('--quiet', '-q', is_flag=True, help='Suppress per-creature output')
@click.pass_context
def creature_elite(ctx, output, seed, quiet):
    """Run Elite Creature Scaler.

    Adjusts elite creature templates for balanced scaling within shared
    Autobalance zones (e.g., BRS where UBRS and LBRS share tuning).
    """
    craft_root = ctx.obj['craft_root']

    if output is None:
        from lib.creature.elite import OUTPUT_FILENAME
        output_path = craft_root / 'zpaks' / 'zep-creatures' / 'sql' / OUTPUT_FILENAME
    else:
        output_path = Path(output)

    click.echo("Elite Creature Scaler")
    click.echo(f"Output: {output_path}")
    if seed is not None:
        click.echo(f"Seed: {seed}")
    click.echo()

    try:
        from lib.creature.elite import run
        processed, not_found = run(
            output_path=output_path,
            seed=seed,
            verbose=not quiet
        )

        click.echo()
        click.echo(f"Processed: {processed} creatures")
        if not_found > 0:
            click.echo(click.style(f"Not found: {not_found} creatures", fg='yellow'))
        click.echo(click.style(f"Output written: {output_path}", fg='green'))

    except FileNotFoundError as e:
        raise click.ClickException(str(e))
    except Exception as e:
        raise click.ClickException(f"Failed: {e}")


@creature.command('heroic')
@click.option('--output', '-o', type=click.Path(), default=None,
              help='Output SQL file path (default: zpaks/zep-dungeons/sql/...)')
@click.option('--seed', '-s', type=int, default=None,
              help='Random seed for reproducible output')
@click.option('--quiet', '-q', is_flag=True, help='Suppress per-creature output')
@click.pass_context
def creature_heroic(ctx, output, seed, quiet):
    """Generate heroic and mythic creature templates.

    Creates heroic/mythic versions of dungeon creatures with scaled stats.
    Duplicates creature_template rows with new IDs and links them via
    difficulty_entry_1 (heroic) and difficulty_entry_2 (mythic).
    """
    craft_root = ctx.obj['craft_root']

    if output is None:
        from lib.creature.heroic import OUTPUT_FILENAME
        output_path = craft_root / 'zpaks' / 'zep-dungeons' / 'sql' / OUTPUT_FILENAME
    else:
        output_path = Path(output)

    click.echo("Heroic & Mythic Creature Generator")
    click.echo(f"Output: {output_path}")
    if seed is not None:
        click.echo(f"Seed: {seed}")
    click.echo()

    try:
        from lib.creature.heroic import run
        processed, not_found = run(
            output_path=output_path,
            seed=seed,
            verbose=not quiet
        )

        click.echo()
        click.echo(f"Processed: {processed} creatures (heroic + mythic)")
        if not_found > 0:
            click.echo(click.style(f"Not found: {not_found} creatures", fg='yellow'))
        click.echo(click.style(f"Output written: {output_path}", fg='green'))

        # F-074 Phase 1: regenerate the class-conditional dungeon caches in the
        # same step. Bosses and trash mobs reference the caches via lootid, so
        # the two files must be kept in sync.
        from lib.loot.satchel import OUTPUT_FILENAME as CACHE_FILENAME, generate
        cache_path = output_path.parent / CACHE_FILENAME
        click.echo()
        click.echo("F-074 dungeon caches")
        click.echo(f"Output: {cache_path}")
        num_caches, items_total = generate(cache_path)
        click.echo(f"Caches: {num_caches}")
        click.echo(f"Items in pools: {items_total}")
        click.echo(click.style(f"Output written: {cache_path}", fg='green'))

    except FileNotFoundError as e:
        raise click.ClickException(str(e))
    except Exception as e:
        raise click.ClickException(f"Failed: {e}")


@creature.command('mythic-outland')
@click.option('--output', '-o', type=click.Path(), default=None,
              help='Output SQL file path (default: zpaks/zep-dungeons/sql/...)')
@click.pass_context
def creature_mythic_outland(ctx, output):
    """Generate the Mythic difficulty of the Outland dungeons (ACF-074).

    Mythic only: each creature is copied from its stock HEROIC template, made
    stronger and linked by difficulty_entry_2. Normal and Heroic rows are not
    touched. Dungeon lists: cli/lib/creature/data/dungeons_outland_mythic.json.

    A new dungeon also needs four DBC rows (zpaks/zep-dungeons/dbc/[F-074]_*):
    mapdifficulty (difficulty 2), dungeonencounter (one per boss), lfgdungeons
    (difficulty 2) and, once, its lfgdungeongroup.
    Traps:
      - no lfgdungeons row = AutoBalance reads level range 0-0 and scales
        NOTHING on that difficulty (a solo player meets 5-man values)
      - SmartAI rows flagged Heroic (0x4) do not run on Mythic (0x8)
      - an empty Mythic slot in spelldifficulty_dbc casts the NORMAL spell
      - reputation, addon, resistance and spell rows are keyed by the
        difficulty's own entry and must be copied

    Loot: each Mythic creature has its own table, a copy of the Heroic one made
    when the file is applied, plus the Outland Mythic caches 66204 / 66205 (boss
    25% each, trash 0.5% each). Re-apply the file after a change to a Heroic loot
    table. The caches themselves go to zz_[AUTO,F-074]_outland_caches.sql.

    Example:
      zep world creature mythic-outland
      zep world sql modify -f "zpaks/zep-dungeons/sql/zz_[AUTO,F-074]_outland_caches.sql"
      zep world sql modify -f "zpaks/zep-dungeons/sql/zz_[AUTO,F-074]_outland_mythic.sql"
    """
    from lib.creature.mythic_outland import OUTPUT_FILENAME, run
    from lib.loot.satchel import OUTLAND_OUTPUT_FILENAME, generate
    output_path = (Path(output) if output else
                   ctx.obj['craft_root'] / 'zpaks' / 'zep-dungeons' / 'sql' / OUTPUT_FILENAME)
    try:
        for name, count in run(output_path).items():
            click.echo(f"{name}: {count} creatures")
        cache_path = output_path.parent / OUTLAND_OUTPUT_FILENAME
        caches, items = generate(cache_path, tier="outland")
        click.echo(f"Caches: {caches}, items in pools: {items} -> {cache_path.name}")
    except Exception as e:
        raise click.ClickException(f"Failed: {e}")
    click.echo(click.style(f"Output written: {output_path}", fg='green'))


@creature.command('immunity')
@click.option('--output', '-o', type=click.Path(), default=None,
              help='Output SQL file path (default: zpaks/zep-creatures/sql/...)')
@click.option('--target', '-t', type=float, default=None,
              help='Target damage mitigation (0.30-0.40, default 0.35)')
@click.option('--quiet', '-q', is_flag=True, help='Suppress per-creature output')
@click.option('--recompute-only', is_flag=True,
              help='Only recompute the creatures already in the shipped file; add none')
@click.pass_context
def creature_immunity(ctx, output, target, quiet, recompute_only=False):
    """Convert creature spell-school immunities to level-scaled resistances (F-187).

    Only pure-school immunity sets (no crowd-control mechanics) are converted;
    boss-style school+CC sets are left untouched. Each converted creature loses
    its immunity and gains a creature_template_resistance row sized so a
    caster of its own level is mitigated by the target percentage.

    The shipped SQL file is also the list of converted creatures (they are on no
    immunity set any more): a run keeps and recomputes everyone in it, then adds
    those still on a pure-school set. Never delete the file before a run.
    """
    craft_root = ctx.obj['craft_root']

    from lib.creature.immunity import OUTPUT_FILENAME, DEFAULT_TARGET, run
    if output is None:
        output_path = craft_root / 'zpaks' / 'zep-creatures' / 'sql' / OUTPUT_FILENAME
    else:
        output_path = Path(output)
    if target is None:
        target = DEFAULT_TARGET

    click.echo("Spell School Immunity Balancing (F-187)")
    click.echo(f"Output: {output_path}")
    click.echo(f"Target mitigation: {int(target * 100)}%")
    click.echo()

    try:
        converted, resist_rows = run(
            output_path=output_path,
            target=target,
            verbose=not quiet,
            recompute_only=recompute_only,
        )
        click.echo()
        click.echo(f"Converted: {converted} creatures")
        click.echo(f"Resistance rows: {resist_rows}")
        click.echo(click.style(f"Output written: {output_path}", fg='green'))
    except Exception as e:
        raise click.ClickException(f"Failed: {e}")


@creature.command('posture')
@click.option('--check', 'check_only', is_flag=True, help='Write nothing; compare the live rows with the list')
@click.pass_context
def creature_posture(ctx, check_only):
    """Hunched or upright body per orc male NPC (ACI-458).

    Reads cli/lib/creature/data/orc_male_posture.tsv (entry, name, group, posture) and writes the DBC and world
    SQL in zep-creatures. An NPC missing from the list stays upright and is reported: add its line and run again.
    Apply the two DBC files first, export both tables, then the world file, build PATCH-Z, restart.

    \b
    Examples:
        zep world creature posture
        zep world creature posture --check
    """
    from commands.sql import run_mysql_query
    from commands.terrain import _dbc_query
    from lib.creature import posture

    def rows(result):
        ok, out = result
        if not ok:
            raise click.ClickException(out)
        return [line.split('\t') for line in out.splitlines()[1:]]

    def world(q):
        return rows(run_mysql_query(q))

    def dbc(q):
        return rows(_dbc_query(q))

    if check_only:
        bad, count = posture.check(world, dbc)
        click.echo('Entries that can show an orc male: ' + ', '.join(f'{k} {v}' for k, v in sorted(count.items())))
        for b in bad:
            click.echo(f'  WRONG {b[0]} {b[1]}: wanted {b[2]}, displays {b[3]}')
        if bad:
            raise click.ClickException(f'{len(bad)} entries can show the wrong body')
        click.echo(click.style('Every entry has the body its line lists', fg='green'))
        return
    p = posture.plan(world, dbc)
    files = posture.write(ctx.obj['craft_root'], p, [r[0] for r in world('SHOW COLUMNS FROM creature_model_info')],
                          {t: [r[0] for r in dbc(f'SHOW COLUMNS FROM {t}')] for t in ('creaturemodeldata', 'creaturedisplayinfo')})
    click.echo(f'{len(p["whole"])} displays repointed, {len(p["copy"])} copied')
    for label in ('unlisted', 'missing'):
        if p[label]:
            click.echo(f'{label}: {p[label]}')
    for f in files:
        click.echo(f'Written: {f}')


@creature.command('all')
@click.option('--seed', '-s', type=int, default=None,
              help='Random seed for reproducible output')
@click.pass_context
def creature_all(ctx, seed):
    """Run all creature scaling scripts."""
    ctx.invoke(creature_normal, output=None, seed=seed, quiet=False)
    click.echo()
    ctx.invoke(creature_elite, output=None, seed=seed, quiet=False)
    click.echo()
    ctx.invoke(creature_heroic, output=None, seed=seed, quiet=False)
    click.echo()
    ctx.invoke(creature_immunity, output=None, target=None, quiet=False)
