import struct, math
from pathlib import Path
def chunks(data, start=0):
    off=start
    while off+8<=len(data):
        m=data[off:off+4][::-1].decode('latin1'); s=struct.unpack_from('<I',data,off+4)[0]
        yield m, off+8, s; off+=8+s
class Wmo:
    def __init__(self, root_path):
        root_path=Path(root_path); d=root_path.read_bytes(); self.c={m:(o,s) for m,o,s in chunks(d)}; self.d=d
        o,s=self.c['MOGI']; self.gflags=[struct.unpack_from('<I',d,o+k*32)[0] for k in range(s//32)]
        self.groups=[]
        for gi in range(len(self.gflags)):
            gp=root_path.with_name(root_path.stem+f'_{gi:03d}'+root_path.suffix)
            if not gp.exists(): gp=root_path.with_name(root_path.stem+f'_{gi:03d}'+root_path.suffix.lower())
            g=gp.read_bytes(); sub={}
            for m,o2,s2 in chunks(g,12+8+68): sub.setdefault(m,(o2,s2))
            vo,vs=sub['MOVT']; io,is_=sub['MOVI']
            V=[struct.unpack_from('<3f',g,vo+k*12) for k in range(vs//12)]
            I=struct.unpack_from(f'<{is_//2}H',g,io)
            tris=[]
            # collision flags MOPY: skip render-only (no-collide)? keep all upward faces
            po,ps=sub.get('MOPY',(0,0))
            mopy=[(g[po+2*k],g[po+2*k+1]) for k in range(ps//2)]
            for k in range(0,len(I)-2,3):
                a,b,c=V[I[k]],V[I[k+1]],V[I[k+2]]
                u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
                n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]); ln=math.sqrt(sum(x*x for x in n))
                if ln>1e-9 and abs(n[2])/ln>=0.5:
                    fl=mopy[k//3][0] if k//3<len(mopy) else 0
                    tris.append((a,b,c,fl))
            gfl=struct.unpack_from('<I',g,12+8+8)[0]
            self.groups.append((gfl,tris))
        # doodads
        self.modn=self.d[self.c['MODN'][0]:self.c['MODN'][0]+self.c['MODN'][1]] if 'MODN' in self.c else b''
        o,s=self.c.get('MODD',(0,0))
        self.modd=[]
        for k in range(s//40):
            nm=struct.unpack_from('<I',d,o+k*40)[0]&0xFFFFFF
            pos=struct.unpack_from('<3f',d,o+k*40+4); q=struct.unpack_from('<4f',d,o+k*40+16); sc=struct.unpack_from('<f',d,o+k*40+32)[0]
            name=self.modn[nm:self.modn.index(b'\0',nm)].decode('latin1')
            self.modd.append((o+k*40,name,pos,q,sc))
        o,s=self.c.get('MODS',(0,0))
        self.mods=[(d[o+k*32:o+k*32+20].split(b'\0')[0].decode(),*struct.unpack_from('<2I',d,o+k*32+20)) for k in range(s//32)]
def bary_z(tri,x,y):
    (ax,ay,az),(bx,by,bz),(cx,cy,cz)=tri[:3]
    den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    if abs(den)<1e-12: return None
    l1=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/den; l2=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/den; l3=1-l1-l2
    if min(l1,l2,l3)<-1e-6: return None
    return l1*az+l2*bz+l3*cz
class Placed:
    def __init__(self,wmo,wpos,yaw_deg):
        self.w=wmo; self.p=wpos; self.t=math.radians(yaw_deg)
        # spatial grid of tris in local space
        self.grid={}
        for gi,(gfl,tris) in enumerate(wmo.groups):
            for t in tris:
                xs=[t[i][0] for i in range(3)]; ys=[t[i][1] for i in range(3)]
                for gx in range(int(math.floor(min(xs)/4)),int(math.floor(max(xs)/4))+1):
                    for gy in range(int(math.floor(min(ys)/4)),int(math.floor(max(ys)/4))+1):
                        self.grid.setdefault((gx,gy),[]).append((gi,t))
    def to_local(self,x,y,z):
        dx,dy=x-self.p[0],y-self.p[1]; c,s=math.cos(-self.t),math.sin(-self.t)
        return dx*c-dy*s, dx*s+dy*c, z-self.p[2]
    def to_world(self,lx,ly,lz):
        c,s=math.cos(self.t),math.sin(self.t)
        return self.p[0]+lx*c-ly*s, self.p[1]+lx*s+ly*c, self.p[2]+lz
    def floors(self,x,y):
        lx,ly,_=self.to_local(x,y,0); out=[]
        for gi,t in self.grid.get((int(math.floor(lx/4)),int(math.floor(ly/4))),[]):
            z=bary_z(t,lx,ly)
            if z is not None: out.append((z+self.p[2],gi,self.w.groups[gi][0],t[3]))
        return sorted(set(out))
