"""zep world announce - Discord announcement (card + searchable text) for a new game feature (ACF-244)."""
import click

from lib import announce as an


@click.group('announce')
def announce():
    """Announcements for a new GAME FEATURE (a system: rare hunts, a tracker, a UI change) - not for one quest,
    rare or place (those are quest / rare / showcase posts).

    \b
    A post = message TEXT of the heading plus ONE opener sentence (spec 'opener', else the blurb's first
    sentence; the card carries the description, never repeat it in the text)
    + a CARD as the embed image showing what it looks like in game: kicker, title, meta, blurb, the
    'how it works' bullets, then real client screenshots with captions.
    \b
    Spec cli/data/announcements/<key>.json (see lib/announce.py for every field):
      {"key": "rare_hunts", "kicker": "New feature", "title": "Rare Hunts",
       "meta": "First zone: Thousand Needles", "blurb": "2-3 sentences, players' view",
       "points": ["how it works, one line each", "..."],
       "shots": [{"file": "/abs/path/shot.png", "crop": [x0, y0, x1, y1], "caption": "..."}],
       "issue": "ACF-244"}
    Shots: real ACF-219 Track B shots, best at 4K (ZEP_CLIENT_RES=3840x2160 ZEP_CLIENT_MAXFPS=10) so
    the crops stay sharp at card width; crop to the part that shows the feature.
    \b
    Instead of (or before) shots, a spec can list rendered PANELS drawn from the live DBC (lib/spell_card.py):
      "panels": [{"family": 52, "model": {"creature": 41561}, "abilities": [901001], "also": [17253, 50433],
                  "where": "Tame: Wary Mastiffs, Stormglen"},
                 {"spells": [901007]}]
    family    a hunter pet family: CreatureFamily icon, its talent tree (TalentTab icon + name), diet
              (pet_food_mask), 'where', 'abilities' as full game-style spell tooltips (rank 1 + the rank
              levels), 'also' as icon chips. The family name is the card title, never repeated in the panel.
    model     optional {"creature": entry} or {"display": id} [+ "view": [yaw, pitch, dist]]: a viewer
              render of the model as it ships, in a left column (the facts move to the right). Default
              camera = the pane's (yaw 0.785, 3/4 front); set view when a model draws too close or far.
    points    optional: leave them out when the panels already say it (each fact once on the card).
    spells    plain spell tooltips, no family header (any custom spell)
    items     {"items": [4563, 9751], "caption": "..."}: up to 3 item tooltips side by side, from item_template
              an item can be {"entry": 13446, "with": [91203]}: also draws its spell lines ("Use: ...") with
              the percentage bonuses of those aura spells applied ("with": [] = plain numbers)
    tiers     {"tiers": [{"entry": 57003, "points": ["-10% crafting time"]}, ...]}: a tool or item progression.
              Large icon, item name and 1-2 dot points per tier, arrows between them, no tooltips. 2-4 tiers =
              one row, more = even rows (5 = 3 + 2, 9 = 3 + 3 + 3) that run back and forth: row 2 reads right to
              left, a short down arrow at each row end. Optional "caption", and "name" per tier to shorten a long
              name. The effects then stand here and not in blurb or points.
    item      {"item": 58302}: the key item of a feature, a large icon beside its own tooltip, spell lines included
    icons     {"icons": [21562, 27681], "caption": "..."}: large spell icons with the name only, no tooltips
    heading   {"heading": "How to earn it", "points": ["..."]}: a text section with its own title, in place of the
              one 'How it works' list; without points it titles the panel under it (example azerite_shards)
    columns   {"columns": [{"image": "/abs/x.png", "title": "Mining", "text": "...", "items": [2770]}, ...]}: 2 or 3
              pictures side by side (`zep model render` PNGs), each with a title, a line of text and items as
              icon + name (example creature_gathering)
    pairs     {"pairs": [[{"spell": 458, "race": "Human", "image": "/abs/a.png"}, {"spell": 6654, "race": "Orc",
              "image": "/abs/b.png"}], ...], "caption": "..."}: Alliance / Horde swaps as two pictures with a two-headed
              arrow, race names underneath; refuses a pair that is no account_bound_factionchange_spells row
              (example shared_mounts_pets)
    chat      {"chat": [{"type": ".gps", "reply": ["line", ...]}, ...], "caption": "..."}: chat commands and the
              server's answers in a chat box; copy the reply from a real run (example player_commands)
    Numbers of spell panels come from the spell rows through the talent browser's token resolver, so they match the game.
    \b
    Flow:
      zep world announce card rare_hunts      builds quest-renders/announcements/<key>_card.png, prints the text
      (Read the PNG; adjust crops/captions; repeat)
      zep world post add announce rare_hunts  queue it - only features that passed their ACF-219 test
    """


@announce.command('card')
@click.argument('key')
def announce_card(key):
    """Build the card PNG and print the message exactly as it will post."""
    try:
        click.echo(an.text_preview(key))
        click.echo(f'card: {an.OUT_DIR / (key + "_card.png")}')
    except ValueError as e:
        raise click.ClickException(str(e))


@announce.command('faces')
@click.argument('key')
def announce_faces(key):
    """Render the spec's "sheets": labelled heads of a race's creator options, offline (no game client).

    \b
    For a skin / marking / facial hair card. Each sheet names its output "file"; list that file under "shots" too.
    Spec fields and limits: lib/face_sheet.py. Example: gnome_skins. Run it through the memory gate:
        /workspace/scripts/ac-heavy 2 -- python3 -m cli.zep world announce faces gnome_skins
        zep world announce card gnome_skins
    """
    import json
    from lib import face_sheet
    p = an.spec_path(key)
    if not p.exists():
        raise click.ClickException(f'no announcement {key!r} ({p})')
    sheets = json.loads(p.read_text()).get('sheets')
    if not sheets:
        raise click.ClickException(f'{p}: no "sheets"')
    for sheet in sheets:
        try:
            click.echo(f'wrote {face_sheet.render(sheet)}')
        except ValueError as e:
            raise click.ClickException(str(e))


@announce.command('list')
def announce_list():
    """Specs in cli/data/announcements."""
    for p in sorted(an.SPEC_DIR.glob('*.json')):
        click.echo(p.stem)
