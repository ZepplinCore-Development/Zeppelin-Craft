import sys,math,struct,collections,csv,re; sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/project/Zeppelin-Craft')
from pathlib import Path
from classify import W,PL
from sw_probe import g
ROOTS=[Path('/workspace/project/Zeppelin-Craft/zpaks/zep-models/mpq/parsed-assets'),Path('/workspace/project/Zeppelin-Craft/zpaks/patch-open-azeroth/mpq/parsed-assets')]
ST=Path('/workspace/project/Zeppelin-Tools/Asset Library/STOCK/files')
idx={}
for mpq in ['common','common-2','expansion','lichking','patch','patch-2','patch-3']:
    for p in (ST/mpq).rglob('*.[mM]2'): idx[str(p.relative_to(ST/mpq)).upper()]=p
def m2(name):
    rel=re.sub(r'\.MD[XL]$','.M2',name.upper().replace('\\','/'))
    for r in ROOTS:
        if (r/rel).exists(): return (r/rel).read_bytes()
    p=idx.get(rel); return p.read_bytes() if p else None
BBOX={}
def bbox(name):
    if name not in BBOX:
        d=m2(name); BBOX[name]=struct.unpack_from('<6f',d,0xA0) if d and d[:4]==b'MD20' else None
    return BBOX[name]
def qrot(q,v):
    x,y,z,w=q; vx,vy,vz=v
    # v' = q v q*
    tx=2*(y*vz-z*vy); ty=2*(z*vx-x*vz); tz=2*(x*vy-y*vx)
    return (vx+w*tx+(y*tz-z*ty), vy+w*ty+(z*tx-x*tz), vz+w*tz+(x*ty-y*tx))
SKIP=re.compile(r'BUSH|MUSHROOM|TREE|GRASS|FLOWER|IVY|VINE|BIRD|FERN|PLANT|LEAF|LEAVES|WEED|SHRUB|CLOUD|FX|LIGHTSHAFT|INSTANCEPORTAL',re.I)
def floor_at(lx,ly,lz):
    # WMO outdoor/any floor in local space nearest at/below lz+0.3 within 3 yd -> world z
    fs=[f for f in PL.floors(*PL.to_world(lx,ly,0)[:2]) if f[0]-PL.p[2]<=lz+0.3 and f[0]-PL.p[2]>=lz-3]
    return max(fs) if fs else None
rows=[];C=collections.Counter()
for k,(off,name,pos,q,sc) in enumerate(W.modd):
    base=name.split('\\')[-1]
    if SKIP.search(name): continue
    x,y,z=PL.to_world(*pos)
    try: s,o=g(x,y)
    except Exception: continue
    if o is None or o-z<-3 or o-z>3: continue
    fo=floor_at(*pos)
    if fo is None or not (fo[2]&0x8) or fo[2]&0x2000: continue   # outdoor floor under origin only
    b=bbox(name)
    pts=[(0,0)]
    if b:
        x0,y0,z0,x1,y1,z1=b
        for u in (0,0.25,0.5,0.75,1):
            for v in (0,0.25,0.5,0.75,1):
                lp=qrot(q,(x0+(x1-x0)*u, y0+(y1-y0)*v, z0)); pts.append((lp[0]*sc,lp[1]*sc,lp[2]*sc))
    best=-9; bz=None
    for p in pts:
        lx,ly=pos[0]+p[0],pos[1]+p[1]
        lz=pos[2]+(p[2] if len(p)>2 else 0)
        f=floor_at(lx,ly,max(lz,pos[2]))
        if f is None or not (f[2]&0x8) or f[2]&0x2000 or abs(f[0]-fo[0])>0.5: continue
        wx,wy,_=PL.to_world(lx,ly,0)
        try: _,ow=g(wx,wy)
        except Exception: continue
        if ow is None: continue
        d=ow-f[0]
        if d>best: best=d
    lift=round(best,3)
    rows.append((lift,k,base,round(x,2),round(y,2),round(z,3),round(o-z,3),bool(b),round(sc,2)))
    C['lift>0.05' if lift>0.05 else 'ok']+=1
rows.sort(reverse=True)
csv.writer(open('sw_doodad_lift.tsv','w'),delimiter='\t').writerows(rows)
print(C)
print(collections.Counter(r[2] for r in rows if r[0]>0.05).most_common(40))
