"""Independent nominal halfspaces/membership and invariant volumes; stdlib only."""
import math
from itertools import product

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def unit(a):return mul(a,1/math.sqrt(dot(a,a)))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
A=(0,22,20); U=unit((3,1,1)); B=(64,13,68); W=unit((0,1,-3)); EA=unit((0,1,-1)); EB=(1,0,0)
D=30*math.sqrt(11)
volumes=(math.pi*(36*D+64*18),math.pi*25*16,28*16*12)
NOMINAL_VOLUME=90*80*68-sum(volumes)
def coord(p,c,u):
    v=sub(p,c);t=dot(v,u);d2=dot(v,v)-t*t
    return t,math.sqrt(max(0,d2))
def member(p):
    x,y,z=p
    if not (0<x<90 and 0<y<80 and 0<z<68):return False
    t,r=coord(p,A,U);v,r2=coord(p,B,W)
    return not (r<(10 if t<18 else 6) or r2<5 and v<16 or x<28 and y>64 and z<12)
def probes():
    points=[]
    for c,u,e,spans in [(A,U,EA,[(7,10),(12,10),(24,6),(40,6),(75,6),(90,6)]),(B,W,EB,[(4,5),(8,5),(12,5)])]:
        f=cross(u,e)
        for t,r in spans:
            for k in range(16):
                th=k*math.pi/8;rad=add(mul(e,math.cos(th)),mul(f,math.sin(th)))
                for delta in (-.12,.12):points.append(add(add(c,mul(u,t)),mul(rad,r+delta)))
    for t in (17.85,18.15):
        for k in range(12):
            th=k*math.pi/6;rad=add(mul(EA,math.cos(th)),mul(cross(U,EA),math.sin(th)))
            points.append(add(add(A,mul(U,t)),mul(rad,8)))
    for t in (15.85,16.15):
        for k in range(12):
            th=k*math.pi/6;rad=add(mul(EB,math.cos(th)),mul(cross(W,EB),math.sin(th)))
            points.append(add(add(B,mul(W,t)),mul(rad,3)))
    for p in product((.15,10,27.85,28.15,40),(63.85,64.15,72,79.85),(.15,11.85,12.15,20)):points.append(p)
    return [(p,member(p)) for p in points if all(0<a<b for a,b in zip(p,(90,80,68)))]
if __name__=='__main__':
    ps=probes();assert len(ps)>350 and any(v for _,v in ps) and not all(v for _,v in ps)
    assert abs(dot(U,EA))<1e-12 and abs(dot(W,EB))<1e-12
    print('nominal volume',NOMINAL_VOLUME,'void volumes',volumes,'probe points',len(ps),'scope nominal arithmetic only')
