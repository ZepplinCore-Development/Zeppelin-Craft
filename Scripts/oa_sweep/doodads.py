import sys,math,collections,csv; sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/project/Zeppelin-Craft')
from classify import W,PL,floor_under
from sw_probe import g, oa_hole
out=[];C=collections.Counter()
for k,(off,name,pos,q,sc) in enumerate(W.modd):
    x,y,z=PL.to_world(*pos)
    try: s,o=g(x,y)
    except Exception: C['notile']+=1; continue
    if o is None: continue
    f=floor_under(x,y,z)
    cls='nowmo' if f is None else ('indoor' if f[2]&0x2000 else 'outdoor' if f[2]&0x8 else 'other')
    if oa_hole(x,y): cls+='_hole'
    bury=o-z
    out.append((round(bury,3),k,name.split('\\')[-1],round(x,2),round(y,2),round(z,3),round(o,3),round(f[0],3) if f else '',cls,round(sc,2),q))
    C[(cls,'b>.05' if bury>0.05 else 'ok')]+=1
for k in sorted(C,key=str): print(k,C[k])
out.sort(reverse=True)
csv.writer(open('sw_wmo_doodads.tsv','w'),delimiter='\t').writerows(out)
