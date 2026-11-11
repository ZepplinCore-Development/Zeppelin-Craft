import sys,json,csv; sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/project/Zeppelin-Craft')
from sw_probe import g
from classify import floor_under
fix=json.load(open('fix.json'))
STOCKZ={12526:94.2291,79689:94.6159,79693:94.2269,79694:94.1006,86166:94.312,86167:94.312,96027:None,96028:94.312,96040:94.312,96053:94.1602,96058:93.8889,120692:94.4371,120784:94.312}
rows={int(r['guid']):r for r in csv.DictReader(open('sw_class.tsv'),delimiter='\t') if r['kind']=='cr'}
out=[x for x in fix if not (x[0]=='cr' and x[1] in STOCKZ)]
for gid,sz in STOCKZ.items():
    r=rows[gid]; x,y=float(r['x']),float(r['y'])
    if sz is None: sz=float(r['z'])-0.0  # pedestal: I-109 did not change it (z>target)
    s,o=g(x,y); f=floor_under(x,y,sz)
    base=f[0] if f else sz
    nz=round(sz+max(0,o-base),4)
    out.append(('cr',gid,int(r['entry']),r['name'],x,y,sz,nz,f'stock z {sz} on WMO floor {base:.3f} -> OA ground {o:.3f} (was set by I-109 radius fix)'))
out.sort(key=lambda t:(t[0],t[1]))
json.dump(out,open('fix_final.json','w'))
print(len(out))
