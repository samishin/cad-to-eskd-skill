"""Fixed civilian educational clipped disk; no rotary function, flow or loads."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def polar(r,a,z=0):
 t=math.radians(a);return V(r*math.cos(t),r*math.sin(t),z)
def sector(r0,r1,a0,a1,z0,z1):
 mid=(a0+a1)/2
 p0,p1,p2,p3=polar(r0,a0,z0),polar(r1,a0,z0),polar(r1,a1,z0),polar(r0,a1,z0)
 e=[cq.Edge.makeLine(p0,p1),cq.Edge.makeThreePointArc(p1,polar(r1,mid,z0),p2),cq.Edge.makeLine(p2,p3),cq.Edge.makeThreePointArc(p3,polar(r0,mid,z0),p0)]
 w=cq.Wire.assembleEdges(e)
 return cq.Solid.extrudeLinear(w,[],V(0,0,z1-z0)).clean()
def outer(mut=''):
 s=cq.Solid.makeCylinder(49 if mut=='outer_radius' else 50,16,V(0,0,0))
 if mut=='no_flat':return s
 if mut=='mirror_flat':return s.intersect(cq.Solid.makeBox(100,102,16,V(-46,-51,0))).clean()
 return s.intersect(cq.Solid.makeBox(97,102,16,V(-51,-51,0))).clean()
PARAMS={'P':(20,32,20,100,11,16),'Q':(26,38,60,145,0,7),'W':(22,36,200,245,0,16)}
def make_model(path,mut=''):
 s=outer(mut)
 s=s.cut(cq.Solid.makeCylinder(9 if mut=='center_radius' else 10,16,V(0,0,0)))
 for name,v in PARAMS.items():
  r0,r1,a0,a1,z0,z1=v
  if mut=='no_'+name:continue
  if mut=='mirror_PQ' and name in ('P','Q'):z0,z1=16-z1,16-z0
  if mut=='Q_shift' and name=='Q':a0,a1=110,195
  if mut=='Q_connect' and name=='Q':z1=12
  if mut=='W_blind' and name=='W':z1=12
  if mut=='P_through' and name=='P':z0=0
  if mut=='P_radius' and name=='P':r0=21
  if mut=='W_shift' and name=='W':a0,a1=195,240
  if mut=='P_angle' and name=='P':a0=25
  if mut=='Q_radius' and name=='Q':r1=37
  if mut=='P_chord' and name=='P':
   pts=[polar(r0,a0,z0),polar(r1,a0,z0),polar(r1,a1,z0),polar(r0,a1,z0)]
   tool=cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts,close=True),[],V(0,0,z1-z0))
  else:tool=sector(r0,r1,a0,a1,z0,z1)
  s=s.cut(tool)
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def radial_cut(s,az):
 # Real BRep intersection after rigid z rotation. Observer = az+90; xdir=-radial direction, vertical screen +Z.
 q=s.rotate(V(0,0,0),V(0,0,1),-az)
 return cut_projection(q,1,0,1,(-1,0,0))
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),L=hlr(s,(0,0,-1),(1,0,0)),A=radial_cut(s,80),B=radial_cut(s,222.5))
if __name__=='__main__':make_model(ROOT/'SPURV-0371.step')
