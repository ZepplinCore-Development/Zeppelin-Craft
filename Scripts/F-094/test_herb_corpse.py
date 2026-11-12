#!/usr/bin/env python3
"""F-219 Track A: kill a creature and gather its corpse (herb / mine / skin) with a running
`agent-wow char play <char>` session. Proves a mob's type_flags + skinloot work end to end.

  python3 Scripts/F-094/test_herb_corpse.py 900963 [--spell 32605]

32605 = Herb Gathering (creature, effect 95), 32606 = Mining, 8613+ = Skinning. The character
needs the matching skill (character_skills) high enough for the mob's level.
"""
import argparse
import sys
import time

sys.path.insert(0, "/workspace/project/Zeppelin-Tools/agent-wow/zeppelin/tests")
from rpc import StepFailed, call, run, step  # noqa: E402

WARRIOR = [dict(spell_id=s, every_ms=3000, min_power=150) for s in (78, 284, 285, 1608, 11564)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entry", type=int)
    ap.add_argument("--spell", type=int, default=32605)
    a = ap.parse_args()

    def steps():
        objs = call("interact.find", entry=a.entry, limit=1).get("objects", [])
        step("target visible", bool(objs), f"{objs[0]['x']:.1f} {objs[0]['y']:.1f} {objs[0]['z']:.1f} "
             f"dist {objs[0]['distance']:.1f}" if objs else "none")
        guid = objs[0]["guid"]
        for _ in range(8):
            r = call("combat.kill", guid=guid, abilities=WARRIOR, loot=True)
            if r.get("killed") or r.get("reason") not in ("budget",):
                break
        step("kill", bool(r.get("killed")), f"{r.get('reason')} our hp {r.get('our_health')}/{r.get('our_max_health')}")
        time.sleep(1.5)
        c = call("interact.cast", spell_id=a.spell, target={"guid": guid}, timeout_ms=8000)
        step(f"cast {a.spell} on corpse", bool(c.get("ok")), c.get("detail", ""))
        time.sleep(0.8)
        lt = call("interact.loot", target={"guid": guid})
        got = lt.get("received") or lt.get("items") or []
        step("gathered loot", bool(got), f"opened={lt.get('opened')} {lt.get('detail', '')} items={got}")

    return run(steps)


if __name__ == "__main__":
    sys.exit(main())
