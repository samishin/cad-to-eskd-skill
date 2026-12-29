import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
from OCP.Geom import Geom_BezierCurve
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='5dabe89b4852bb443f55e706133e916cb4f7014057b5910a8d59e507c1b5fc87'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def bez(pts):
 arr=TColgp_Array1OfPnt(1,3)
 for i,p in enumerate(pts,1):arr.SetValue(i,gp_Pnt(*p))
 return cq.Edge(BRepBuilderAPI_MakeEdge(Geom_BezierCurve(arr)).Edge())
def body(r,m=None):
 P=[p.copy()for p in r['P_waist']['quadratic_bezier_zr']];Q=[p.copy()for p in r['Q_bulge']['quadratic_bezier_zr']]
 if m=='P_flat':P[1][1]=24
 if m=='P_wrong':P[1][1]=15
 if m=='Q_flat':Q[1][1]=24
 if m=='Q_wrong':Q[1][1]=31
 if m=='P_reverse':P[1][1]=34
 if m=='Q_reverse':Q[1][1]=18
 if m=='P_shift':P=[[z+1,rr]for z,rr in P]
 if m=='Q_shift':Q=[[z-1,rr]for z,rr in Q]
 def v(q):return V(q[1],0,q[0])
 def l(a,b):return cq.Edge.makeLine(v(a),v(b))
 def cr(p,faceted):
  pts=[v(q)for q in p]
  if faceted:
   a,b,c=pts;rr=[(1-t)**2*a+2*t*(1-t)*b+t*t*c for t in (0,.25,.5,.75,1)];return[cq.Edge.makeLine(a,b)for a,b in zip(rr,rr[1:])]
  return[bez([q.toTuple()for q in pts])]
 z=97 if m=='length'else 96
 edges=[l((0,0),(0,24)),l((0,24),P[0]),*cr(P,m=='P_facet'),l(P[-1],Q[0]),*cr(Q,m=='Q_facet'),l(Q[-1],(z,24)),l((z,24),(z,0)),l((z,0),(0,0))]
 w=cq.Wire.assembleEdges(edges);return cq.Solid.revolve(w,[],360,V(0,0,0),V(0,0,1))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];s=body(r,m)
 if m!='L_missing':
  x,y=(-6,-5)if m=='L_mirror'else(6,-5)
  s=s.cut(cq.Solid.makeCylinder(5 if m=='L_r'else 4,96 if m=='L_through'else 15 if m=='L_depth'else 14,V(x,y,0)))
 if m!='R_missing':
  x,y=(-7,-4)if m=='R_mirror'else(-7,4)
  z=81 if m=='R_depth'else 0 if m=='R_through'else 82
  s=s.cut(cq.Solid.makeCylinder(6 if m=='R_r'else 5,96-z,V(x,y,z)))
 if m!='F_missing':
  z=43 if m=='F_shift'else 44
  f=cq.Solid.makeBox(20,80,8 if m!='F_length'else 9,V(19 if m=='F_depth'else 20,-40,z))
  if m=='F_rotate':f=f.rotate(V(0,0,0),V(0,0,1),90)
  s=s.cut(f)
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def oblique_cut(s,n):
 theta=math.degrees(math.atan2(n[0],n[1]));r=s.rotate(V(0,0,0),V(0,0,1),theta)
 g=cut_projection(r,1,0,1,(0,0,1));g['source_normal']=n;g['rotation_degrees']=theta;return g
def views(s):
 return hlr(s,(0,1,0),(0,0,1)),hlr(s,(0,0,1),(0,-1,0)),hlr(s,(0,0,-1),(0,1,0)),oblique_cut(s,(5,6,0)),oblique_cut(s,(4,7,0)),cut_projection(s,2,48,1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0380.step')
