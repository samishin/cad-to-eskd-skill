import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
from OCP.Geom import Geom_BezierCurve
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='889c7c58153bafc5bace66f793941380b205a9bab64d504ff814e28bb0e08f75'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def bez(pts):
 arr=TColgp_Array1OfPnt(1,3)
 for i,p in enumerate(pts,1):arr.SetValue(i,gp_Pnt(*p))
 return cq.Edge(BRepBuilderAPI_MakeEdge(Geom_BezierCurve(arr)).Edge())
def extraction(poles,start,width,openz,axis,facet=False):
 pts=[(x,start,z)if axis==1 else (start,x,z)for x,z in poles]
 top=[(p[0],p[1],openz)for p in (pts[0],pts[-1])]
 if facet:
  a,b,c=map(lambda p:V(*p),pts);cr=[(1-t)**2*a+2*t*(1-t)*b+t*t*c for t in (0,.25,.5,.75,1)]
  edges=[cq.Edge.makeLine(a,b)for a,b in zip(cr,cr[1:])]
 else:edges=[bez(pts)]
 for a,b in [(pts[-1],top[-1]),(top[-1],top[0]),(top[0],pts[0])]:edges.append(cq.Edge.makeLine(V(*a),V(*b)))
 w=cq.Wire.assembleEdges(edges);return cq.Solid.extrudeLinear(w,[],V(0,width,0)if axis==1 else V(width,0,0))
def capsule(xa,xb,y,r,h):
 a,b,c,d=V(xa,y-r,0),V(xb,y-r,0),V(xb,y+r,0),V(xa,y+r,0)
 w=cq.Wire.assembleEdges([cq.Edge.makeLine(a,b),cq.Edge.makeThreePointArc(b,V(xb+r,y,0),c),cq.Edge.makeLine(c,d),cq.Edge.makeThreePointArc(d,V(xa-r,y,0),a)])
 return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];s=cq.Solid.makeBox(120 if m!='body_x'else 121,80,24)
 P=[p.copy()for p in r['P_top_pocket']['quadratic_bezier_xz']];Q=[p.copy()for p in r['Q_bottom_pocket']['quadratic_bezier_yz']]
 if m=='reverse_P':P=[[15,32/3],[30,56/3],[45,32/3]] # same mean as original 40/3
 if m=='P_flat':P=[[x,40/3]for x,z in P]
 if m=='P_shift':P=[[x+4,z]for x,z in P]
 if m=='P_deep':P=[[x,z-1]for x,z in P]
 if m=='P_through':P=[[x,z-18]for x,z in P]
 if m=='Q_shift':Q=[[y-4,z]for y,z in Q]
 if m=='Q_flat':Q=[[y,8]for y,z in Q]
 if m=='Q_reverse':Q=[[42,10],[55,4],[68,10]]
 if m=='Q_shallow':Q=[[y,z-1]for y,z in Q]
 if m=='Q_through':Q=[[y,z+20]for y,z in Q]
 if m!='P_missing':s=s.cut(extraction(P,12,20,24,1,facet=m=='P_facet'))
 if m!='Q_missing':s=s.cut(extraction(Q,76,28,0,0,facet=m=='Q_facet'))
 if m!='C_missing':s=s.cut(capsule(64,90,19 if m=='C_shift'else 14,5 if m=='C_r'else 4,23 if m=='C_blind'else 24))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,22,-1,(1,0,0)),cut_projection(s,0,90,1,(0,1,0)),cut_projection(s,1,14,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0378.step')
