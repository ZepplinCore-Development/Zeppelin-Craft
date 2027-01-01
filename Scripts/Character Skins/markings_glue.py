"""F-230: write the creator's marking gates (CHAR_CREATE_MARK_GATES in CharacterCreate.lua) from
markings_regroup.json "proposed_gates" (exclusive sub-race sets plus a race-wide common pool; user approved
2026-10-30). Rewrites only the block between the BEGIN / END markers, so re-run it after markings_regroup.py.

Also writes CHAR_CREATE_BAKED_SKINS from BAKED below: skin colours that still carry markings baked in turn off
the marking rows they would double up (interim rule, user 2026-11-02, ACI-434), until their clean split ships.

  python3 "Scripts/Character Skins/markings_glue.py"
"""
import json
import re
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
GLUE = CRAFT / 'zpaks' / 'patch-modern-login' / 'mpq' / 'source-assets' / 'Interface' / 'GlueXML' / 'CharacterCreate.lua'
REPORT = Path(__file__).with_name('markings_regroup.json')
BEGIN = '-- BEGIN GENERATED marking gates (Scripts/Character Skins/markings_glue.py) - do not edit by hand'
END = '-- END GENERATED marking gates'
RACES = {'Human': 'HUMAN', 'Orc': 'ORC', 'Dwarf': 'DWARF', 'NightElf': 'NIGHTELF', 'Scourge': 'SCOURGE',
         'Tauren': 'TAUREN', 'Gnome': 'GNOME', 'Troll': 'TROLL', 'BloodElf': 'BLOODELF', 'Draenei': 'DRAENEI'}
SEXES = {'Male': 'MALE', 'Female': 'FEMALE'}

# Baked skins not yet split: (race, sex) -> skin colour (CharSections color_index) -> customization rows turned off
# (7 = Face Markings, 8 = Body Markings). Found by `zep build skin-check --baked` and the 2026-11-02 creator pass
# (ACI-456, creator positions 1-based over the sub-race's colours). A colour leaves this list when its split ships.
# Empty since 2026-12-28. Night elf F 39-43 (Cenarion) were listed by mistake: their faces match the plain colours; the
# paint seen on them was a layer (Face Markings without "None", or the stock Markings row, which starts at random).
BAKED = {}


# Creator choices taken out of a sub-race's gate (race, sub-race, sex, customization index) -> values, applied over
# markings_regroup.json "proposed_gates" so a regroup re-run keeps them out. The CharSections rows and layer files
# stay: values are storage keys and characters may wear them. User 2026-11-02 (ACI-456), creator positions 1-based
# (female body row counts None first): Illidari male Body Markings 27 / 30 = 37 fel slashes / 40 blue runes (low
# quality); female 24 / 25 / 27 = 33 fel slashes / 34 white runes (cut off, misses skin sections) / 36 blue runes.
DISABLED = {
    # User 2026-12-28 (ACI-456): male Body Markings never repeat between the sub-races. Cenarion alone has the four druid
    # designs (moon 1, ancient 2, wild 3, owl 4 and their purple / blue cuts 29-36, which look like 1-4 on most skins).
    # The six demon hunter designs are locked by colour: purple 6-16 even = Kaldorei (ADDED), fel green 5-15 odd,
    # dark green 17-27 odd and red 18-28 even = Illidari, with the runes 38 / 39.
    ('NIGHTELF', 'Kaldorei', 'MALE', 8): (1, 4),
    ('NIGHTELF', 'Illidari', 'MALE', 8): (1, 4, 6, 8, 10, 12, 14, 16, 37, 40),
    ('NIGHTELF', 'Illidari', 'FEMALE', 8): (33, 34, 36),
    # User 2026-11-02 (ACI-459), positions count None as 1: designs that sit on the scalp or nape, so hair hides them.
    # Wildhammer male 2 / 3 / 12 / 13 / 17 = Gryphon and Thunder (Woad, Mithril), brow tattoo; Dark Iron male 2 =
    # Gryphon (Blood); Dark Iron female 5 = Hinterlands (Blood).
    # User 2026-12-25: the same designs in every other colour too: Thunder (Blood) 22, Gryphon / Thunder (Emerald)
    # 3 / 23, female Hinterlands (Woad, Emerald, Mithril) 13 / 15 / 16. Dark Iron star paint 39 stays.
    ('DWARF', 'Bronzebeard', 'MALE', 7): (3, 23),
    ('DWARF', 'Bronzebeard', 'FEMALE', 7): (15,),
    ('DWARF', 'Wildhammer', 'MALE', 7): (1, 4, 21, 24, 30),
    ('DWARF', 'Wildhammer', 'FEMALE', 7): (13, 16),
    ('DWARF', 'Dark Iron', 'MALE', 7): (2, 22),
    ('DWARF', 'Dark Iron', 'FEMALE', 7): (14,),
    # User 2026-12-28 (ACI-457): Cultist male 5 = Cultist pale points is the same mask as 1 (bat eye paint). 1 stays: it
    # darkens every skin tone, 5 is a fixed grey that nearly vanishes on skin 27 and turns pale on the dark tones.
    ('HUMAN', 'Cultist', 'MALE', 7): (5,),
    # User 2026-12-28 (ACI-660): male Eredar 5 = the self-cut fel lines, badly extracted on every skin colour. It was the
    # only design, so the row hides. The female keeps hers.
    ('DRAENEI', 'Eredar', 'MALE', 8): (5,),
}

# Values made outside markings_regroup.py that a sub-race's gate gets as well, after its own (same key as DISABLED).
ADDED = {
    ('NIGHTELF', 'Kaldorei', 'MALE', 8): (6, 8, 10, 12, 14, 16),
}

# Rows that offer exactly these values, whatever markings_regroup.py proposes (same key as DISABLED).
# ACF-230D (user 2027-01-01): female Illidari always wear a blindfold, like the males: 24 gold, 25 dark (zep build
# female-blindfold). Not in NO_NONE of markings_regroup.py: its migration would rewrite the looks of existing characters.
ONLY = {
    ('NIGHTELF', 'Illidari', 'FEMALE', 7): (24, 25),
}


def baked_block():
    lines = ['-- skin colours with markings still baked in: the marking rows (7 face, 8 body) they turn off (ACI-434)',
             'CHAR_CREATE_BAKED_SKINS = {']
    races = {}
    for (race, sex), skins in BAKED.items():
        races.setdefault(race, {})[sex] = skins
    for race in sorted(races):
        lines.append(f'\t["{race}"] = {{')
        for sex in ('MALE', 'FEMALE'):
            skins = races[race].get(sex)
            if skins:
                body = ', '.join(f'[{c}] = {{{", ".join(map(str, rows))}}}' for c, rows in sorted(skins.items()))
                lines.append(f'\t\t{sex} = {{ {body} }},')
        lines.append('\t},')
    lines.append('};')
    return lines


def block(gates):
    """race -> sub-race -> sex -> customization index -> values (0 = none first)."""
    tree = {}
    for key, entry in gates.items():
        folder, sex = key.split()
        for sub, filters in entry.items():
            if sub == 'assign':
                continue
            for name, values in filters.items():
                index = int(re.match(r'filter (\d+)', name).group(1))
                row = (RACES[folder], sub, SEXES[sex], index)
                drop = set(DISABLED.get(row, ()))
                tree.setdefault(RACES[folder], {}).setdefault(sub, {}).setdefault(SEXES[sex], {})[index] = \
                    list(ONLY[row]) if row in ONLY else [v for v in values if v not in drop] + list(ADDED.get(row, ()))
    lines = [BEGIN,
             '-- customization 7 = face markings, 8 = body markings, 9 = scars: the values a sub-race may pick (its',
             '-- exclusive set plus the race\'s common pool); a row with no list here offers every value',
             'CHAR_CREATE_MARK_GATES = {']
    for race in sorted(tree):
        lines.append(f'\t["{race}"] = {{')
        for sub in sorted(tree[race]):
            lines.append(f'\t\t["{sub}"] = {{')
            for sex in ('MALE', 'FEMALE'):
                rows = tree[race][sub].get(sex)
                if rows:
                    body = ', '.join(f'[{i}] = {{{", ".join(map(str, v))}}}' for i, v in sorted(rows.items()))
                    lines.append(f'\t\t\t{sex} = {{ {body} }},')
            lines.append('\t\t},')
        lines.append('\t},')
    lines += ['};',
              'for race, subs in pairs(CHAR_CREATE_MARK_GATES) do',
              '\tfor _, subRace in ipairs(CHAR_CREATE_SUBRACES[race]) do',
              '\t\tsubRace.marks = subs[subRace.name];',
              '\tend',
              'end'] + baked_block() + [END]
    return '\n'.join(lines)


def main():
    gates = json.loads(REPORT.read_text())['proposed_gates']
    text = GLUE.read_text(encoding='utf-8')
    new = block(gates)
    if BEGIN in text:
        start, stop = text.index(BEGIN), text.index(END) + len(END)
        text = text[:start] + new + text[stop:]
    else:
        anchor = text.index('CHAR_CREATE_SUBRACES = {')
        close = text.index('\n};\n', anchor) + 4
        text = text[:close] + new + '\n' + text[close:]
    GLUE.write_text(text, encoding='utf-8')
    print(f'{GLUE.name}: {sum(1 for _ in gates)} race/sex gate sets written')


if __name__ == '__main__':
    main()
