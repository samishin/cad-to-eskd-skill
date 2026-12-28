from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def radial(c,r,a):a=math.radians(a);return c[0]+r*math.cos(a),c[1]+r*math.sin(a)
def add(a,b):return a[0]+b[0],a[1]+b[1]
def tangent(a,l):a=math.radians(a);return -l*math.sin(a),l*math.cos(a)
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':101,'base_width':72,'thickness':2.2,'first_inner_r':5,'first_sweep':85,'web_length':21,'hem_inner_r':3,'hem_sweep':175,'return_length':15}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('slot','x',34),('slot','z',-13),('slot','length',20),('slot','width',7),('hole','x',74),('hole','z',-16),('hole','diameter',6)]:
  if mutation==group+'_'+k:n[group][k]=v
 L,W,t,r1,a,l,r2,b,d=[n[k] for k in ('length','base_width','thickness','first_inner_r','first_sweep','web_length','hem_inner_r','hem_sweep','return_length')]
 c1=(-W,-r1);aa=90+a;bb=aa+b;o1=radial(c1,r1+t,aa);i1=radial(c1,r1,aa);oe=add(o1,tangent(aa,l));ie=add(i1,tangent(aa,l));c2=radial(oe,-(r2+t),aa)
 o2=radial(c2,r2+t,bb);i2=radial(c2,r2,bb);of=add(o2,tangent(bb,d));inf=add(i2,tangent(bb,d))
 w=cq.Workplane('YZ').moveTo(0,t).lineTo(-W,t).threePointArc(radial(c1,r1+t,90+a/2),o1).lineTo(*oe).threePointArc(radial(c2,r2+t,aa+b/2),o2).lineTo(*of).lineTo(*inf).lineTo(*i2).threePointArc(radial(c2,r2,aa+b/2),ie).lineTo(*i1).threePointArc(radial(c1,r1,90+a/2),(-W,0)).lineTo(0,0).close()
 s=w.extrude(L).val()
 q=n['slot'];slot=cq.Workplane(cq.Plane(origin=cq.Vector(q['x'],-W-r1-t-1,q['z']),xDir=cq.Vector(1,0,0),normal=cq.Vector(0,1,0))).slot2D(q['length'],q['width']).extrude(t+2).val();s=s.cut(slot)
 q=n['hole'];y=-70.8 if mutation!='wrong_face' else -77
 s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,4.5,cq.Vector(q['x'],y,q['z']),cq.Vector(0,1,0))).clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,32,1,(0,1,0)),cut_projection(s,0,72,1,(0,1,0)),hlr(s,(0,1,0),(-1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0160.step')
