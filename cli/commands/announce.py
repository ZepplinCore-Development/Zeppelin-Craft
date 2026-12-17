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


@announce.command('list')
def announce_list():
    """Specs in cli/data/announcements."""
    for p in sorted(an.SPEC_DIR.glob('*.json')):
        click.echo(p.stem)
