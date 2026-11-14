import sys,math
# view.py nx ny nz dx dy [dist] -> ".go xyz" line for a camera spot on the far side of the node from the doodad, facing the node
nx,ny,nz,dx,dy=map(float,sys.argv[1:6]); d=float(sys.argv[6]) if len(sys.argv)>6 else 7
ux,uy=nx-dx,ny-dy; L=math.hypot(ux,uy) or 1; ux/=L; uy/=L
vx,vy=nx+ux*d,ny+uy*d; o=math.atan2(ny-vy,nx-vx)%(2*math.pi)
print(f".go xyz {vx:.2f} {vy:.2f} {nz+1:.2f} {sys.argv[7] if len(sys.argv)>7 else 1} {o:.3f}")
