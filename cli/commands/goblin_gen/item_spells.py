"""gen domain: item_spells.

Wire each custom item to its on-use spell (item_template.spellid_N / spelltrigger_N) from
the curated `item_spell_wm` fixture (newid -> [(spell, trigger)], sourced from Whitemane).
Only wires spells that exist -- stock 3.3.5a (live DBC) or ported by this run
(_spellscope.ported, which walks these same item spells). Port of Scripts/Goblin Zone Port/wire_item_spells.py.

The fixture is keyed by final F-011 item id and already spans all zones, so this reproduces
the full committed file independently of the remap. Single combined file, emitted on the
Lost Isles (empty-suffix) pass only.
"""
import os

NAME = "item_spells"
TABLES = ["item_template"]
TIER = "overlay"

def _scope():
    """The shared derived-spell-scope helper (same loader as smartai.py)."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_spellscope.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__spellscope", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def emit(ctx):
    # Overlay: on-use spell wiring. The fixture is keyed by final id and spans all
    # zones, so it's applied once on the Lost Isles pass (overlay-wins merge lands
    # it on Kezan base rows added on the later zone pass).
    if not ctx.is_first:
        return "skipped (fixture spans all zones; applied on Lost Isles pass)"
    item_spell = ctx.fixture("item_spell_wm")          # newid -> [[spell, trigger], ...]
    # present in 3.3.5a OR ported by this gen run. ACI-499: this used to read the
    # spell ids out of dbc/[<feature>]_spell.sql, a name the porter never writes
    # ([AUTO,<feature>]_spell.sql), so an item whose spell was new in this run
    # shipped inert until a second gen after the DBC apply (the Gilneas Black
    # Gunpowder Keg, 69094 Toss Keg). Same source as smartai.py's valid_spells.
    usable = ctx.dbc_spell_ids() | _scope().ported(ctx)

    n = 0
    for newid, pairs in item_spell.items():
        cols = {}
        for i, (sp, tr) in enumerate(pairs[:5], 1):
            if sp in usable:
                cols["spellid_%d" % i] = sp
                cols["spelltrigger_%d" % i] = tr
        if cols:
            ctx.col.put("item_template", int(newid), cols, tier="overlay")
            n += 1
    return "wired=%d" % n
