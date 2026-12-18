"""Cross-zone output collector for the F-011 gen pipeline.

Leading underscore -> skipped by the domain discovery loop (not a gen domain).

The generator runs `for sfx in ["", "_K"]` (Lost Isles, Kezan) and, historically,
every domain wrote its own file *immediately* -- split by zone (`%s`) and by
category, plus separate UPDATE-overlay files that patched a table another domain
INSERTed. Because emitted SQL is applied in plain lexicographic filename order
(cli/commands/sql.py), those overlay files frequently sorted *before* the owning
DELETE+INSERT and were clobbered (root cause of I-241 missing item icons).

This collector replaces that model: domains feed rows into a single object that
survives *both* zone passes, and `flush()` writes exactly ONE file per DB table,
each row a single fully-formed statement carrying final state.

Two properties make output independent of domain run order:
  * overlay-wins column merge -- each PK holds a `base` and an `overlay` column
    dict; the emitted row is {**base, **overlay}.
  * two-wave execution (driver runs all tier="base" domains, then all
    tier="overlay" domains) so an overlay may read already-collected base rows
    via get()/pks().

Three table *kinds* (declared in TABLES):
  * "A" merged wide rows   -> put(table, pk, cols, tier, zone)  [+ patch()]
  * "B" grouped rows       -> delete(table, where) + add(table, cols, sort_key)
  * "C" DDL + grouped rows -> ddl(table, create_sql) then Kind-B ops
"""


class Raw:
    """Pre-rendered SQL literal — emitted verbatim by _esc (no quoting/formatting).
    Use when a domain has already rendered the exact literal (e.g. source-string
    passthrough values) and byte-stable output matters."""
    __slots__ = ("s",)

    def __init__(self, s):
        self.s = str(s)


def _esc(v):
    if v is None:
        return "NULL"
    if isinstance(v, Raw):
        return v.s
    if isinstance(v, str):
        # CR/LF go out as MySQL escape sequences, not raw bytes: donor DBC strings
        # carry real \r\n (multi-line aura tooltips), and a raw newline inside the
        # literal would break the one-column-per-line file shape and be at the mercy
        # of git's CRLF normalisation on checkout. MySQL decodes \r / \n back to the
        # real characters, which is what stock 3.3.5a stores (0D 0A).
        return "'" + (v.replace("\\", "\\\\").replace("'", "''")
                       .replace("\r", "\\r").replace("\n", "\\n")) + "'"
    if isinstance(v, float):
        # 6dp, not 4. A QUATERNION component rounded to 4 decimals can land far
        # enough off the unit sphere to fail AzerothCore's own check --
        # `fabs(x*x+y*y+z*z+w*w - 1.0f) >= 1e-5f` (ObjectMgr.cpp:3064) -- which makes
        # the core discard the rotation, rebuild it from `orientation` (flattening
        # any genuine X/Y tilt) and log an sql.sql error for that row on EVERY
        # startup. Measured at 4dp: 298 of 1289 gen gameobject spawns were non-unit,
        # e.g. donor 0.716347/0.697745 emitted as 0.7163/0.6977 -> sum 0.99987.
        # 6dp keeps the error near 2e-6, comfortably inside the tolerance.
        # Costs nothing elsewhere: the rstrip below removes trailing zeros, so a
        # coordinate like -8704.9633 is written identically either way.
        return ("%.6f" % v).rstrip("0").rstrip(".") or "0"
    return str(v)


# Per-table config: name -> dict(order, kind, pk, dest, tag)
#   order : zero-padded prefix controlling cross-table apply order (sql only)
#   kind  : "A" merged wide rows | "B" grouped rows | "C" ddl+grouped
#   pk    : primary-key column (Kind A) used in the per-row DELETE
#   pk2   : secondary key column (Kind A) for tables holding several rows per pk
#           (creature_template_model Idx). put() keys are (pk, pk2) tuples; a
#           scalar key normalizes to (key, 0) so single-row callers (overlay
#           repoints) keep working. The DELETE clears the whole pk group.
#   dest  : "sql" (world DB) or "dbc" (client DB, applied by id -- order irrelevant)
#   tag   : feature tag in the filename (default "AUTO,F-011")
TABLES = {
    # ---- world SQL, Kind A (merged wide rows) ----
    "item_template":          dict(order=5,  kind="A", pk="entry", dest="sql"),
    "creature_template":      dict(order=10, kind="A", pk="entry", dest="sql"),
    "gameobject_template":    dict(order=20, kind="A", pk="entry", dest="sql"),
    # ---- world SQL, Kind A single-owner (still merged-by-pk, no overlay) ----
    "creature_template_addon":    dict(order=11, kind="A", pk="entry", dest="sql"),
    "gameobject_template_addon":  dict(order=21, kind="A", pk="entry", dest="sql"),
    "creature_template_model":    dict(order=12, kind="A", pk="CreatureID", pk2="Idx", dest="sql"),
    "creature_model_info":        dict(order=13, kind="A", pk="DisplayID", dest="sql"),
    "creature_template_movement": dict(order=14, kind="A", pk="CreatureId", dest="sql"),
    "creature_immunities":        dict(order=15, kind="A", pk="ID", dest="sql"),
    # ---- world SQL, Kind B (grouped: range/scope/owner DELETE + rows) ----
    "creature_equip_template":    dict(order=16, kind="B", dest="sql"),
    "creature_text":              dict(order=17, kind="B", dest="sql"),
    "creature_template_spell":    dict(order=18, kind="B", dest="sql"),
    # Client-visible quest-item advertisement (I-332): creature tooltip line and
    # GO_DYNFLAG_LO_SPARKLE. Ordered right after each owning template so the entry
    # already exists when the file applies.
    "gameobject_questitem":       dict(order=22, kind="B", dest="sql"),
    "npc_text":                   dict(order=25, kind="B", dest="sql"),
    "gossip_menu":                dict(order=26, kind="B", dest="sql"),
    "gossip_menu_option":         dict(order=27, kind="B", dest="sql"),
    "quest_template":             dict(order=30, kind="A", pk="ID", dest="sql"),
    "quest_template_addon":       dict(order=31, kind="A", pk="ID", dest="sql"),
    "quest_offer_reward":         dict(order=32, kind="A", pk="ID", dest="sql"),
    "quest_request_items":        dict(order=33, kind="A", pk="ID", dest="sql"),
    "quest_poi":                  dict(order=34, kind="B", dest="sql"),
    "quest_poi_points":           dict(order=35, kind="B", dest="sql"),
    # Spawn tables: the wipe is ownership-scoped (Comment stamp), which clears STALE
    # rows but deliberately spares rows this generator did not write. A hand [I-xxx]
    # override that re-points one of our own guids (e.g. zz_[I-276] rewriting the
    # creature_addon of 11001639) therefore survives the DELETE and would collide on
    # the primary key, so these four write with REPLACE: ownership decides what gets
    # cleaned up, the primary key decides what gets overwritten. The override file
    # re-applies after us in the I-244 cascade and wins again, as before.
    "creature":                   dict(order=40, kind="B", dest="sql", replace=True),
    "gameobject":                 dict(order=41, kind="B", dest="sql", replace=True),
    "creature_addon":             dict(order=42, kind="B", dest="sql", replace=True),
    "waypoint_data":              dict(order=43, kind="B", dest="sql", replace=True),
    # SmartAI escort paths (SmartWaypointMgr) — a DIFFERENT table from waypoint_data,
    # which only feeds creature MovementType=2 (I-274).
    "waypoints":                  dict(order=44, kind="B", dest="sql"),
    "creature_queststarter":      dict(order=45, kind="B", dest="sql"),
    "creature_questender":        dict(order=46, kind="B", dest="sql"),
    "creature_questitem":         dict(order=47, kind="B", dest="sql"),
    # GO-side quest relations (I-357). Absent from this registry until then, so
    # quests.py had nowhere to write them and every GO quest giver arrived inert.
    "gameobject_queststarter":    dict(order=48, kind="B", dest="sql"),
    "gameobject_questender":      dict(order=49, kind="B", dest="sql"),
    "creature_loot_template":     dict(order=50, kind="B", dest="sql"),
    "skinning_loot_template":     dict(order=51, kind="B", dest="sql"),
    "pickpocketing_loot_template": dict(order=52, kind="B", dest="sql"),
    "gameobject_loot_template":   dict(order=53, kind="B", dest="sql"),
    "npc_vendor":                 dict(order=55, kind="B", dest="sql"),
    "npc_spellclick_spells":      dict(order=56, kind="B", dest="sql"),
    "creature_default_trainer":   dict(order=57, kind="B", dest="sql"),
    "trainer":                    dict(order=58, kind="B", dest="sql"),
    "trainer_spell":              dict(order=59, kind="B", dest="sql"),
    "spell_script_names":         dict(order=60, kind="B", dest="sql"),
    # TARGET_DEST_DB destinations for the ported spells (I-275).
    "spell_target_position":      dict(order=61, kind="B", dest="sql"),
    "smart_scripts":              dict(order=65, kind="B", dest="sql"),
    "conditions":                 dict(order=70, kind="B", dest="sql"),
    "spell_area":                 dict(order=62, kind="B", dest="sql"),
    "phase_definitions":          dict(order=90, kind="C", dest="sql", tag="AUTO,F-194"),
    # ---- DBC (client data; applied by id, cross-file order can't clobber) ----
    "creaturemodeldata":          dict(order=0, kind="A", pk="id", dest="dbc"),
    "creaturedisplayinfo":        dict(order=0, kind="A", pk="id", dest="dbc"),
    "creaturedisplayinfoextra":   dict(order=0, kind="A", pk="id", dest="dbc"),
    "gameobjectdisplayinfo":      dict(order=0, kind="A", pk="id", dest="dbc"),
    "itemdisplayinfo":            dict(order=0, kind="A", pk="id", dest="dbc"),
    "screeneffect":               dict(order=0, kind="A", pk="id", dest="dbc"),
    "soundentries":               dict(order=0, kind="A", pk="id", dest="dbc"),
    "npcsounds":                  dict(order=0, kind="A", pk="id", dest="dbc"),
    "spell":                      dict(order=0, kind="A", pk="id", dest="dbc"),
    "summonproperties":           dict(order=0, kind="A", pk="id", dest="dbc"),
    "factiontemplate":            dict(order=0, kind="A", pk="id", dest="dbc"),
    "faction":                    dict(order=0, kind="A", pk="id", dest="dbc"),
    "spellvisual":                dict(order=0, kind="A", pk="id", dest="dbc"),
    "spellvisualkit":             dict(order=0, kind="A", pk="id", dest="dbc"),
    # Attach ids are referenced by nothing, so spellvisuals.py allocates them from
    # a custom block and owns the block wholesale — Kind B (block DELETE + rows)
    # so a shrinking scope can't strand orphans the way per-id DELETEs would.
    "spellvisualkitmodelattach":  dict(order=0, kind="B", dest="dbc"),
    # Effect names for assets the client ships but no stock row names (spellvisuals.py,
    # profile effectname_block, ACI-527): block-owned like the attach rows.
    "spellvisualeffectname":      dict(order=0, kind="B", dest="dbc"),
    "vehicle":                    dict(order=0, kind="A", pk="id", dest="dbc"),
    "vehicleseat":                dict(order=0, kind="A", pk="id", dest="dbc"),
    # Cata key locks our Lock.dbc lacks, item index remapped (gameobjects.py, ACI-499).
    "lock":                       dict(order=0, kind="A", pk="id", dest="dbc", quote=True),
    # Cata spell focus objects of ported type-8 GOs (gameobjects.py, ACI-499).
    "spellfocusobject":           dict(order=0, kind="A", pk="id", dest="dbc"),
    # Cata WMOAreaTable rows for the port's placed WMOs (wmoareatable.py, ACI-567).
    "wmoareatable":               dict(order=0, kind="A", pk="id", dest="dbc"),
    # ZoneMusic rows those WMO/area rows name that nothing defines (zone_sounds.py, ACI-567).
    "zonemusic":                  dict(order=0, kind="A", pk="id", dest="dbc"),
}


class _RowA:
    __slots__ = ("base", "overlay", "zone", "note", "base_owner")

    def __init__(self):
        self.base = {}
        self.overlay = {}
        self.zone = ""
        self.note = None
        self.base_owner = None

    def final(self):
        row = dict(self.base)           # base defines column order
        for k, v in self.overlay.items():
            row[k] = v                  # override in place, or append overlay-only cols
        return row


class Collector:
    Raw = Raw   # so domains can wrap pre-rendered literals via ctx.col.Raw(...)

    def __init__(self, profile=None):
        self.profile = profile          # port profile (tag + feature for file names)
        self._a = {}      # table -> {pk -> _RowA}
        self._b = {}      # table -> {"deletes": [where], "rows": [(sortkey, cols)], "patches": []}
        self._ddl = {}    # table -> [create_sql]
        self._touched = set()

    # ---- Kind A: merged wide rows ----------------------------------------
    @staticmethod
    def _norm_key(table, pk):
        """pk2 tables key rows by (pk, pk2); a scalar key means (pk, 0)."""
        if TABLES.get(table, {}).get("pk2") is not None and not isinstance(pk, tuple):
            return (pk, 0)
        return pk

    def put(self, table, pk, cols, tier="base", zone="", owner=None, note=None):
        pk = self._norm_key(table, pk)
        self._touched.add(table)
        rows = self._a.setdefault(table, {})
        rec = rows.get(pk)
        if rec is None:
            rec = rows[pk] = _RowA()
        if tier == "base":
            if rec.base_owner is not None and owner is not None and rec.base_owner != owner:
                raise ValueError(
                    "double base ownership of %s pk=%r: %s vs %s"
                    % (table, pk, rec.base_owner, owner))
            for k, v in cols.items():
                if k in rec.base and rec.base[k] != v:
                    raise ValueError(
                        "conflicting base value %s.%s pk=%r: %r vs %r"
                        % (table, k, pk, rec.base[k], v))
            rec.base.update(cols)
            if owner is not None:
                rec.base_owner = owner
            rec.zone = zone or rec.zone
            if note is not None:
                rec.note = note
        else:  # overlay
            for k, v in cols.items():
                if k in rec.overlay and rec.overlay[k] != v:
                    raise ValueError(
                        "conflicting overlay value %s.%s pk=%r: %r vs %r"
                        % (table, k, pk, rec.overlay[k], v))
            rec.overlay.update(cols)

    def get(self, table, pk):
        """Merged column dict for one collected row so far, or None."""
        rec = self._a.get(table, {}).get(self._norm_key(table, pk))
        return rec.final() if rec else None

    def pks(self, table, zone=None, owner=None, owned=None):
        """PKs contributed to a Kind-A table, optionally filtered to a base zone
        and/or the domain that owns the base row. owned=True keeps only rows some
        base domain owns (i.e. rows we INSERT), excluding overlay-only recs that
        render as stock-row UPDATEs."""
        rows = self._a.get(table, {})
        return [pk for pk, rec in rows.items()
                if (zone is None or rec.zone == zone)
                and (owner is None or rec.base_owner == owner)
                and (owned is None or (rec.base_owner is not None) == owned)]

    # ---- Kind B: grouped rows --------------------------------------------
    def delete(self, table, where_sql):
        self._touched.add(table)
        d = self._b.setdefault(table, {"deletes": [], "rows": [], "patches": []})
        if where_sql not in d["deletes"]:
            d["deletes"].append(where_sql)

    def add(self, table, cols, sort_key=None):
        self._touched.add(table)
        d = self._b.setdefault(table, {"deletes": [], "rows": [], "patches": []})
        d["rows"].append((sort_key, dict(cols)))

    def patch(self, table, match_col, match_vals, cols):
        """Apply `cols` to already-added Kind-B rows whose match_col is in match_vals."""
        self._touched.add(table)
        d = self._b.setdefault(table, {"deletes": [], "rows": [], "patches": []})
        d["patches"].append((match_col, set(match_vals), dict(cols)))

    # ---- Kind C: DDL ------------------------------------------------------
    def ddl(self, table, create_sql):
        self._touched.add(table)
        self._ddl.setdefault(table, [])
        if create_sql not in self._ddl[table]:
            self._ddl[table].append(create_sql)

    # ---- render + flush ---------------------------------------------------
    def _render_a(self, table, cfg):
        # `quote`: the table name is a MySQL reserved word (`lock`). Opt-in per table so
        # every existing file stays byte-identical.
        tn = "`%s`" % table if cfg.get("quote") else table
        pk = cfg["pk"]
        pk2 = cfg.get("pk2")
        out = []
        updates = 0
        last_del = object()   # pk2 tables: one group DELETE per distinct pk value
        for key in sorted(self._a[table].keys(), key=lambda x: (isinstance(x, str), x)):
            rec = self._a[table][key]
            k1, k2 = key if pk2 else (key, None)
            if not rec.base:
                # overlay-only row (no base contributor): the row is not ours -> emit a
                # consolidated UPDATE of just the overlay columns (stock-row rule),
                # never a column-incomplete INSERT.
                if rec.overlay:
                    where = "%s = %s" % (pk, _esc(k1))
                    if pk2:
                        where += " AND %s = %s" % (pk2, _esc(k2))
                    out.append("UPDATE %s SET %s WHERE %s;\n" % (
                        tn,
                        ", ".join("`%s` = %s" % (k, _esc(v)) for k, v in rec.overlay.items()),
                        where))
                    updates += 1
                continue
            row = rec.final()
            if not row:
                continue
            row = dict(row)
            if pk not in row:
                row[pk] = k1
            if pk2 and pk2 not in row:
                row[pk2] = k2
            if rec.note:
                out.append("-- %s" % rec.note)
            if pk2:
                if k1 != last_del:
                    out.append("DELETE FROM %s WHERE %s = %s;" % (tn, pk, _esc(k1)))
                    last_del = k1
            else:
                out.append("DELETE FROM %s WHERE %s = %s;" % (tn, pk, _esc(key)))
            out.append("INSERT INTO %s SET" % tn)
            out.append(",\n".join("  `%s` = %s" % (k, _esc(v)) for k, v in row.items()) + ";\n")
        if updates:
            out.insert(0, "-- note: %d row(s) not owned here (no base contributor) -> consolidated UPDATE\n" % updates)
        return "\n".join(out) + "\n"

    def _render_b(self, table):
        d = self._b[table]
        out = []
        for w in d["deletes"]:
            out.append("DELETE FROM %s WHERE %s;" % (table, w))
        if d["deletes"]:
            out.append("")
        rows = [dict(c) for _, c in sorted(d["rows"], key=lambda r: (r[0] is None, r[0]))]
        for mcol, mvals, pcols in d["patches"]:
            for r in rows:
                if r.get(mcol) in mvals:
                    r.update(pcols)
        # group by identical column tuple -> one multi-row INSERT each
        groups = []
        for r in rows:
            cols = tuple(r.keys())
            if not groups or groups[-1][0] != cols:
                groups.append((cols, []))
            groups[-1][1].append(r)
        verb = "REPLACE" if TABLES[table].get("replace") else "INSERT"
        for cols, grp in groups:
            collist = ", ".join("`%s`" % c for c in cols)
            values = ",\n  ".join("(%s)" % ", ".join(_esc(r[c]) for c in cols) for r in grp)
            out.append("%s INTO %s (%s) VALUES\n  %s;\n" % (verb, table, collist, values))
        return "\n".join(out) + "\n"

    def _dest(self, table, cfg):
        feature = self.profile.feature if self.profile else "F-011"
        tag = cfg.get("tag", "AUTO," + feature)
        if cfg["dest"] == "dbc":
            return "dbc/[%s]_%s.sql" % (tag, table)
        return "sql/zz_[%s]_%02d_%s.sql" % (tag, cfg["order"], table)

    def flush(self, write):
        """Write one file per touched table. `write(rel_path, body)` does the I/O.
        Returns the list of relative paths written."""
        written = []
        for table in sorted(self._touched, key=lambda t: (TABLES[t]["dest"], TABLES[t]["order"], t)):
            cfg = TABLES[table]
            parts = []
            if table in self._ddl:
                parts.extend(self._ddl[table])
            if cfg["kind"] == "A":
                parts.append(self._render_a(table, cfg))
            else:
                parts.append(self._render_b(table))
            feature = self.profile.feature if self.profile else "F-011"
            body = ("-- %s %s (one file per table; rows carry final state)\n\n" % (feature, table)) + "\n".join(parts)
            rel = self._dest(table, cfg)
            write(rel, body)
            written.append(rel)
        return written
