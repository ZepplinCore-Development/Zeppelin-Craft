import sys,csv,math,collections; sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/project/Zeppelin-Craft')
from wmo import Wmo,Placed
from cli.lib.adt_placement import world_from_adt
P='/workspace/project/Zeppelin-Craft/zpaks/patch-open-azeroth/mpq/parsed-assets/WORLD/WMO/AZEROTH/BUILDINGS/STORMWIND/STORMWIND.WMO'
W=Wmo(P); PL=Placed(W,world_from_adt((16527.373046875, 101.95702362060547, 25998.30078125)),38.5+180)
def floor_under(x,y,z):
    fs=[f for f in PL.floors(x,y) if f[0]<=z+0.3 and f[0]>=z-3]
    return max(fs) if fs else None
if __name__=='__main__':
    rows=list(csv.reader(open('sw_result.tsv'),delimiter='\t')); h=rows[0]
    out=[h+['wmo_floor','gflags','cls']]; C=collections.Counter()
    for r in rows[1:]:
        x,y,z=float(r[5]),float(r[6]),float(r[7]); bury=float(r[0]); hole=r[13]=='1'
        f=floor_under(x,y,z)
        if f is None: cls='nowmo'
        else: cls='indoor' if f[2]&0x2000 else ('outdoor' if f[2]&0x8 else 'other')
        if hole: cls+='_hole'
        out.append(r+[round(f[0],3) if f else '', hex(f[2]) if f else '', cls])
        b='bur>0.05' if bury>0.05 else 'ok'
        C[(cls,b)]+=1
    csv.writer(open('sw_class.tsv','w'),delimiter='\t').writerows(out)
    for k in sorted(C): print(k,C[k])
