"""I-485: write the node-move SQL from relocate.py output.

python3 gen_sql.py <relocate.json> <out.sql>
One UPDATE per stock gameobject guid (position only; rotation and pool membership unchanged).
"""
import json
import sys

nodes = sorted(json.load(open(sys.argv[1])), key=lambda n: (n['map'], n['guid']))
out = ["-- I-485: herb / ore nodes moved out of the doodad M2 that hid them",
       "-- (zep world terrain nodes: herb INSIDE at any depth, ore INSIDE >= 1 yd; calibrated in F-219),",
       "-- plus two CLIP nodes seen half-hidden in game: Truesilver 216491, Terocone 40373.",
       "-- New spot = nearest client ground clear of every doodad mesh, bush leaf card and rock ledge overhead,",
       "-- on the navmesh, no water / WMO / gameobject within 2.5 yd (Scripts/node_overlap/relocate.py).",
       "-- Position only; rotation and pool membership unchanged.",
       ""]
for n in nodes:
    if not n['new']:
        out.append(f"-- {n['guid']} {n['name']}: no clear spot found, left in place")
        continue
    x, y, z = n['new'][:3]
    ox, oy, oz = n['old']
    out.append(f"-- {n['name']} (map {n['map']}): was {ox:.2f} {oy:.2f} {oz:.2f}, moved {n['new'][3]:.1f} yd")
    out.append(f"UPDATE gameobject SET position_x = {x:.4f}, position_y = {y:.4f}, position_z = {z:.4f} "
               f"WHERE guid = {n['guid']};")
open(sys.argv[2], 'w').write('\n'.join(out) + '\n')
print(sum(1 for n in nodes if n['new']), 'updates,', sum(1 for n in nodes if not n['new']), 'left')
