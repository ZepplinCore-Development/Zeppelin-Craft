"""Offline pictures of node spots inside a WMO (zep world terrain nodes-add --wall --preview, ACI-557).

A small z-buffer renderer over lib.wmo_mesh.WmoMesh: flat shaded, rock grey, everything else (timber,
rails, coal, posts) orange, the spot a green 1.2 yd pyramid. The camera stands on the open side and
looks at the nearest wall, never inside the rock (nodes-shot's camera does end up there in a cave).
It shows PLACEMENT; the vein's own model and the light still need the real client.
"""
import math

import numpy as np

W,H=420,320


def view(w, i, spot):
    """PIL image of one spot, seen from the open side."""
    from PIL import Image, ImageDraw
    x,y,z=spot; h=w.hits(x,y,z+.8,32,20); a0,d0,_=min(h,key=lambda t:t[1])
    best=None
    for a,_,_ in h:
        off=abs(math.remainder(a-a0-math.pi,2*math.pi))
        if off>1.2: continue
        d=min(9,min(w.hits(x,y,z+k,32,20)[round(a/(2*math.pi)*32)%32][1] for k in(1,2,3))-.8)
        if d>=3 and (best is None or d-3*off>best[0]): best=(d-3*off,a,d)
    if best is None:
        best=(0,a0+math.pi,3.0)
    _,a,d=best; e=np.array([x+d*math.cos(a),y+d*math.sin(a),z+2.6]); f=np.array([x,y,z+1.2])-e; f/=np.linalg.norm(f)
    r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f)
    ids=w._near(e[0],e[1],35); t=w.t[ids]; col=np.where(w.rock[ids][:,None],[150,140,125],[230,90,40])
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    sh=.35+.65*np.abs(n@np.array([.4,.3,.86])); col=col*sh[:,None]
    v=np.array([[-.6,-.6,0],[.6,-.6,0],[.6,.6,0],[-.6,.6,0],[0,0,1.2]])+[x,y,z]
    ex=np.array([v[[0,1,4]],v[[1,2,4]],v[[2,3,4]],v[[3,0,4]]]); t=np.concatenate([t,ex]); col=np.concatenate([col,np.array([[0,220,90],[0,170,70],[0,200,80],[0,140,60]])])
    c=np.stack([(t-e)@r,(t-e)@u,(t-e)@f],-1); F=W/2/math.tan(math.radians(42))
    zb=np.zeros((H,W)); im=np.zeros((H,W,3))
    def cl(p):
        o=[]
        for k in range(3):
            A,B=p[k],p[(k+1)%3]
            if A[2]>.1:o.append(A)
            if (A[2]>.1)!=(B[2]>.1):o.append(A+(B-A)*(.1-A[2])/(B[2]-A[2]))
        return [np.array([o[0],o[j],o[j+1]]) for j in range(1,len(o)-1)]
    for k in np.nonzero(c[:,:,2].max(1)>.1)[0]:
        for p in ([c[k]] if c[k,:,2].min()>.1 else cl(c[k])):
            q=1/p[:,2]; X=W/2+F*p[:,0]*q; Y=H/2-F*p[:,1]*q
            x0,x1=max(0,int(X.min())),min(W-1,int(X.max())+1); y0,y1=max(0,int(Y.min())),min(H-1,int(Y.max())+1)
            if x0>x1 or y0>y1: continue
            D=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
            if abs(D)<1e-9: continue
            gy,gx=np.mgrid[y0:y1+1,x0:x1+1]
            l0=((Y[1]-Y[2])*(gx-X[2])+(X[2]-X[1])*(gy-Y[2]))/D; l1=((Y[2]-Y[0])*(gx-X[2])+(X[0]-X[2])*(gy-Y[2]))/D; l2=1-l0-l1
            q_=l0*q[0]+l1*q[1]+l2*q[2]; s=zb[y0:y1+1,x0:x1+1]; m=(l0>=0)&(l1>=0)&(l2>=0)&(q_>s)
            s[m]=q_[m]; im[y0:y1+1,x0:x1+1][m]=col[k]
    I=Image.fromarray(im.clip(0,255).astype('uint8')); ImageDraw.Draw(I).text((5,5),f'{i+1}: {x:.1f} {y:.1f} {z:.1f}',fill='yellow')
    return I


def sheet(w, spots, out):
    """Contact sheet (3 per row) of all spots."""
    from PIL import Image
    s=Image.new('RGB',(W*3,H*((len(spots)+2)//3)))
    for i,p in enumerate(spots):
        s.paste(view(w,i,p),(i%3*W,i//3*H))
    s.save(out)
