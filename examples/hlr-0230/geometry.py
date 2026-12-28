"""Educational nominal left-hand helix, swept with two unequal tangent straight legs."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def law(t,N,p,A):
 def q(x):return A*p*((x/A)**3-.5*(x/A)**4)
 if t<=A:return q(t)
 if t>=N-A:return p*(N-A)-q(N-t)
 return p*(t-A/2)
def slope(t,N,p,A):
 u=min(t,N-t)/A
 return p if u>=1 else p*(3*u*u-2*u*u*u)
def parameters(m=None):
 return (12 if m!='radius' else 12.2,2.5 if m!='wire' else 2.7,3.25 if m!='turns' else 3.125,-1 if m!='hand' else 1,5 if m!='pitch' else 5.2,.25 if m!='ramp' else .2,14 if m!='leg1' else 15,21 if m!='leg2' else 20)
def build(target,mutation=None):
 r,d,N,h,p,A,L1,L2=parameters(mutation)
 a=lambda t:h*2*math.pi*t
 def ctr(t):return V(r*math.cos(a(t)),r*math.sin(a(t)),law(t,N,p,A))
 def tangent(t):return V(-h*r*2*math.pi*math.sin(a(t)),h*r*2*math.pi*math.cos(a(t)),slope(t,N,p,A)).normalized()
 n=round(N*96);ts=[i*N/n for i in range(n+1)];pts=[ctr(t) for t in ts]
 if mutation=='redistributed':pts=[v+V(0,0,.22*math.sin(math.pi*t/N)**2*math.sin(2*math.pi*t/N)) for t,v in zip(ts,pts)]
 b0,b1=pts[0]-tangent(0)*L1,pts[-1]+tangent(N)*L2
 c=cq.Edge.makeSpline(pts,tangents=(tangent(0)*(2*math.pi*r),tangent(N)*(2*math.pi*r)),parameters=ts,scale=False)
 spine=cq.Wire.assembleEdges([cq.Edge.makeLine(b0,pts[0]),c,cq.Edge.makeLine(pts[-1],b1)])
 wire=cq.Workplane(cq.Plane(origin=b0,xDir=V(0,0,1),normal=tangent(0))).circle(d/2).val()
 s=cq.Solid.sweep(wire,[],spine,makeSolid=True,isFrenet=True,transitionMode='transformed')
 assert s.isValid() and len(s.Solids())==1,'invalid sweep'
 cq.exporters.export(s,str(target));return s
def read(p):return cq.importers.importStep(str(p)).val()
if __name__=='__main__':
 p=ROOT/'SPURV-0230.step';s=build(p)
 for f in read(p).Faces():print(f.geomType(),f.Area(),f.Center())
