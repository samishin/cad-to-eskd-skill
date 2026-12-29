import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='44995bacb470625da715cd88fbd98a9ff3d9ec9d291fc34f787dd7286b96ce17'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def face(pts):
 v=[V(*p)for p in pts];return cq.Face.makeFromWires(cq.Wire.makePolygon(v+[v[0]]))
def cavity(a,b,z0,z1):
 a=[(*p,z0) for p in a];b=[(*p,z1) for p in b];n=len(a);fs=[face(a[::-1]),face(b)]
 for i in range(n):
  j=(i+1)%n;fs.append(face([a[i],a[j],b[j],b[i]]))
 s=cq.Solid.makeSolid(cq.Shell.makeShell(fs)).clean();assert s.isValid() and len(s.Solids())==1
 return s
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];s=cq.Solid.makeBox(120 if m!='body_x' else 121,80,32)
 for k in ('P','Q'):
  z0,z1=r[k]['z'];a=[p.copy() for p in r[k]['bottom_xy']];b=[p.copy() for p in r[k]['top_xy']]
  if m==k+'_shift':a=[[x+2,y]for x,y in a];b=[[x+2,y]for x,y in b]
  if m==k+'_mirror':a=[[120-x,y]for x,y in a][::-1];b=[[120-x,y]for x,y in b][::-1]
  if m==k+'_stations':a,b=b,a
  if m=='P_floor' and k=='P':z0=11
  if m=='Q_floor' and k=='Q':z1=12
  if m=='P_through'and k=='P':z0=-1
  if m=='Q_through'and k=='Q':z1=33
  if m=='P_width'and k=='P':a=[[(x-16)*.9+16,y] for x,y in a];b=[[(x-20)*.9+20,y]for x,y in b]
  if m==k+'_missing':continue
  s=s.cut(cavity(a,b,z0,z1))
 if m!='C_missing':
  x,y=(62,60)if m=='C_shift'else(60,60)
  s=s.cut(cq.Solid.makeCylinder(6 if m=='C_d'else 5,30 if m=='C_blind'else 32,V(x,y,0)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def plan(s,n):
 g=hlr(s,(0,0,n),(1,0,0));cyfaces=[f for f in s.Faces() if f.geomType()=='CYLINDER']
 assert len(cyfaces)==1
 c=BRepAdaptor_Surface(cyfaces[0].wrapped).Cylinder();cx,y,_=c.Location().Coord();cy=y*n;r=c.Radius()
 assert abs(abs(c.Axis().Direction().Z())-1)<1e-8
 rims=[BRepAdaptor_Curve(e.wrapped).Circle() for e in cyfaces[0].Edges() if e.geomType()=='CIRCLE']
 assert len(rims)==2 and all(abs(q.Radius()-r)<1e-8 and math.dist(q.Location().Coord()[:2],(cx,y))<1e-8 for q in rims)
 rr=[]
 for key in ('sharp','silhouette'):
  for i,row in enumerate(g[key]):
   if len(row)>20 and abs(min(q[0]for q in row)-(cx-r))<.25 and abs(max(q[0]for q in row)-(cx+r))<.25 and abs(min(q[1]for q in row)-(cy-r))<.25 and abs(max(q[1]for q in row)-(cy+r))<.25:rr.append((key,i))
 assert len(rr)==1,('analytical circle projected HLR',rr)
 key,i=rr[0];g[key].pop(i);g['analytic_circle']=(cx,cy,r)
 return g
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),plan(s,1),plan(s,-1),cut_projection(s,1,22,-1,(1,0,0)),cut_projection(s,0,90,1,(0,1,0)),cut_projection(s,1,60,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0376.step')
