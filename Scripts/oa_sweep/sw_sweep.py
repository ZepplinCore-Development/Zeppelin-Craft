import sys, csv
sys.path.insert(0,'/workspace/project/Zeppelin-Craft'); sys.path.insert(0,'/workspace/project/Zeppelin-Craft/Scripts/oa_sweep')
from sw_probe import g
rows=list(csv.reader(open(sys.argv[1]),delimiter='\t'))[1:]
out=[]
for r in rows:
    k,guid,e,x,y,z,mt,p,fe,name=r[:10]
    x,y,z=float(x),float(y),float(z)
    try: s,o=g(x,y)
    except Exception as ex: continue
    if s is None or o is None: continue
    out.append((round(o-z,3),k,guid,e,name,round(x,2),round(y,2),z,round(s,2),round(o,3),mt,p,fe))
out.sort(reverse=True)
w=csv.writer(open(sys.argv[2],'w'),delimiter='\t')
w.writerow('bury kind guid entry name x y z stock oa mt path fe'.split())
w.writerows(out)
import collections
b=collections.Counter()
for o in out:
    d=o[0]
    b['>3' if d>3 else '1.5-3' if d>1.5 else '0.5-1.5' if d>0.5 else '0.1-0.5' if d>0.1 else '0.03-0.1' if d>0.03 else '-0.3-0.03' if d>-0.3 else '<-0.3']+=1
print(b)
