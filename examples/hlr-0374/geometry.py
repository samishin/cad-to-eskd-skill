import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='8aa1589bf6729c1975df8a44ba5a8b6281ecaa6598ba45eba2893dc2aa101baf'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def face(pts):
 v=[V(*p)for p in pts];return cq.Face.makeFromWires(cq.Wire.makePolygon(v+[v[0]]))
def solid_roof(m=None):
 n=[(0,0,24),(120,0,48),(120,80,56),(0,80,68)]
 if m=='roof_vertex':n[3]=(0,80,67)
 if m=='roof_planar':n[3]=(0,80,32)
 b=[(p[0],p[1],0)for p in n];fs=[face(b[::-1]),face([n[i]for i in(0,1,2)]),face([n[i]for i in(0,2,3)])]
 for i in range(4):j=(i+1)%4;fs.append(face([b[i],b[j],n[j],n[i]]))
 s=cq.Solid.makeSolid(cq.Shell.makeShell(fs)).clean();assert s.isValid()and len(s.Solids())==1,'actual valid faceted body';return s
def prism_xy(poly,z,h):
 w=cq.Wire.makePolygon([V(x,y,z)for x,y in poly]+[V(*poly[0],z)]);return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def prism_yz(poly,x,h):
 w=cq.Wire.makePolygon([V(x,y,z)for y,z in poly]+[V(x,*poly[0])]);return cq.Solid.extrudeLinear(w,[],V(h,0,0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];s=solid_roof(m)
 P=[list(p)for p in r['A']['vertical_through_triangle_xy']]
 if m=='A_shape':P[1][0]=93
 if m=='A_reflect':P=[[70+(94-x),y]for x,y in P][::-1]
 if m=='A_shift':P=[[x+1,y-2]for x,y in P]
 if m!='A_missing':s=s.cut(prism_xy(P,2 if m=='A_blind'else -1,80))
 Q=[list(p)for p in r['B']['trapezoid_yz']]
 if m=='B_shape':Q[2][0]=63
 if m=='B_shift_y':Q=[[y+1,z]for y,z in Q]
 if m!='B_missing':s=s.cut(prism_yz(Q,98 if m=='B_mirror'else 1 if m=='B_closed'else -1,23 if m=='B_mirror'else 23 if m=='B_closed'else 24 if m=='B_depth'else 23))
 if m!='C_missing':
  cx,cy=(40.5,56)if m=='C_equal_shift'else(35,55)
  if m=='C_connect':cx,cy=(18,55)
  if m=='C_other_facet':cx,cy=(88,35)
  z=-1 if m=='C_through'else 15 if m=='C_connect'else 34 if m=='C_floor'else 35
  s=s.cut(cq.Solid.makeCylinder(9 if m=='C_d'else 8,80,V(cx,cy,z)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1,'one actual civil educational body';cq.exporters.export(s,str(path),exportType='STEP')
def true_plan(s):
 g=hlr(s,(0,0,1),(1,0,0));cy=[f for f in s.Faces()if f.geomType()=='CYLINDER']
 assert len(cy)==1,'one analytical C cylinder'
 c=BRepAdaptor_Surface(cy[0].wrapped).Cylinder();x,y,_=c.Location().Coord();r=c.Radius();assert abs(abs(c.Axis().Direction().Z())-1)<1e-8
 ell=[e for e in cy[0].Edges()if e.geomType()=='ELLIPSE'];assert len(ell)==1,'true oblique mouth edge'
 err=max(abs(math.hypot(e.positionAt(k/360).x-x,e.positionAt(k/360).y-y)-r)for e in ell for k in range(361))
 assert err<1e-7,'exact circle projection of actual oblique ellipse'
 rr=[]
 for key in ('sharp','silhouette'):
  for i,row in enumerate(g[key]):
   if len(row)>20 and abs(min(q[0]for q in row)-(x-r))<.25 and abs(max(q[0]for q in row)-(x+r))<.25 and abs(min(q[1]for q in row)-(y-r))<.25 and abs(max(q[1]for q in row)-(y+r))<.25:rr.append((key,i,row))
 assert len(rr)==1,'one identified CAD HLR projected mouth'
 key,i,row=rr[0];approx=max(abs(math.hypot(q[0]-x,q[1]-y)-r)for q in row);assert approx<.5
 g[key].pop(i);g['analytic_circle']=(x,y,r);g['analytic_circle_source']={'actual_projected_ellipse_residual_mm':err,'HLR_polyline_radial_deviation_mm':approx,'source_HLR_samples':len(row),'basis':'true STEP cylindrical surface and analytical ellipse edge'}
 return g
def views(s):return hlr(s,(0,-1,0),(1,0,0)),true_plan(s),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,18,1,(-1,0,0)),cut_projection(s,1,55,1,(-1,0,0)),cut_projection(s,0,35,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0374.step')
