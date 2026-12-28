"""Civil educational bushing: two non-threaded finite internal spiral channels."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
ROOT=Path(__file__).parent
V=cq.Vector
L=88;B=20;O=32;FLAT=30
SPEC=((10,32,24,1,30,1.5),(50,76,36,-1,210,2))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ctr(spec,x):
 a,b,p,h,t,r=spec;phi=math.radians(t)+h*2*math.pi*(x-a)/p
 return V(x,B*math.cos(phi),B*math.sin(phi))
def tangent(spec,x):
 a,b,p,h,t,r=spec;phi=math.radians(t)+h*2*math.pi*(x-a)/p;k=h*2*math.pi*B/p
 return V(1,-k*math.sin(phi),k*math.cos(phi)).normalized()
def build(path,mutation=None):
 spec=[list(x) for x in SPEC]
 if mutation=='hand':spec[1][3]=1
 if mutation=='pitch':spec[0][2]=26
 if mutation=='phase':spec[1][4]=220
 if mutation=='start':spec[0][0]=11
 if mutation=='end':spec[1][1]=75
 if mutation=='radius':spec[0][5]=2
 if mutation=='swap_radii':spec[0][5],spec[1][5]=spec[1][5],spec[0][5]
 if mutation=='swap_pitch':spec[0][2],spec[1][2]=spec[1][2],spec[0][2]
 s=cq.Solid.makeCylinder(O,L,V(0,0,0),V(1,0,0)).cut(cq.Solid.makeCylinder(B,L,V(0,0,0),V(1,0,0)))
 if mutation!='no_flat':s=s.cut(cq.Solid.makeBox(L+2,10,70,V(-1,FLAT,-35)))
 for i,q in enumerate(spec):
  if mutation=='missing2' and i==1:continue
  a,b,p,h,phi,r=q
  spine=cq.Wire.makeHelix(p,b-a,B,lefthand=h<0)
  # Z-axis to X-axis, local X→Y, Y→Z. Rotate about (1,1,1).
  spine=spine.rotate(V(0,0,0),V(1,1,1),120).rotate(V(0,0,0),V(1,0,0),phi).translate(V(a,0,0))
  assert (spine.startPoint()-ctr(q,a)).Length<1e-5 and (spine.endPoint()-ctr(q,b)).Length<1e-5
  c=ctr(q,a);rad=V(0,c.y,c.z).normalized()
  profile=cq.Workplane(cq.Plane(origin=c,xDir=rad,normal=tangent(q,a))).circle(r).val()
  tool=cq.Solid.sweep(profile,[],spine,makeSolid=True,isFrenet=True,transitionMode='transformed')
  assert tool.isValid()
  s=s.cut(tool)
  assert s.isValid(),i
 s=s.clean();assert len(s.Solids())==1
 cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
if __name__=='__main__':
 p=ROOT/'SPURV-0248.step';s=build(p)
 for f in read(p).Faces(): print(f.geomType(),round(f.Area(),5),f.Center())
