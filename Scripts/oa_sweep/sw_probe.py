import sys, math
from pathlib import Path
sys.path.insert(0,'/workspace/project/Zeppelin-Craft')
from cli.lib.adt_placement import AdtFile
S=Path('/workspace/project/Zeppelin-Tools/Asset Library/STOCK/files')
O=Path('/workspace/project/Zeppelin-Craft/zpaks/patch-open-azeroth/mpq/parsed-assets/WORLD/MAPS/AZEROTH')
def tile(x,y):
    return int(32-y/533.3333), int(32-x/533.3333)
def stock(tx,ty):
    for p in ['patch-3','patch-2','patch','common-2','common']:
        for q in (S/p).glob(f'**/[Ww]orld/[Mm]aps/[Aa]zeroth/Azeroth_{tx}_{ty}.adt'):
            return AdtFile(q.read_bytes())
cache={}
def g(x,y):
    t=tile(x,y)
    if t not in cache: cache[t]=(stock(*t),AdtFile((O/f'AZEROTH_{t[0]}_{t[1]}.ADT').read_bytes()))
    s,o=cache[t]
    return s._terrain_triangle(x,y)[0], o._terrain_triangle(x,y)[0]
if __name__=="__main__":
  for a in sys.argv[1:]:
    x,y,z=map(float,a.split(','))
    s,o=g(x,y); print(a, tile(x,y), 'stock',round(s,3),'oa',round(o,3),'d',round(o-s,3),'spawn-oa',round(z-o,3))

import struct
from cli.lib.adt_placement import CHUNK_SIZE
def in_hole(adt,x,y):
    step=CHUNK_SIZE/8.0
    for payload in adt.mcnks():
        px,py,pz=struct.unpack_from('<3f',payload,0x68)
        fx,fy=(px-x)/step,(py-y)/step
        if 0<=fx<=8 and 0<=fy<=8:
            r,c=min(int(fx),7),min(int(fy),7)
            holes=struct.unpack_from('<H',payload,0x3C)[0]
            return bool(holes & (1<<((r//2)*4+(c//2))))
    return None
def oa_hole(x,y):
    g(x,y); return in_hole(cache[tile(x,y)][1],x,y)
