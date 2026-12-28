"""Actual BRep openings, true tapered rib planes/stations and analytic section evidence."""
import math,hashlib
from pathlib import Path
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,read,closed_loops,views
from section_geometry import cut_projection
from analytic import inside,thickness,rib_boundary,area_cut_x,volume,RIB
REQ='b20ec9480b7e6c4caf50368ea4eb771fec35564f7e8987c9f700eb8982505c04'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.0004):return abs(a-b)<t
def classify(c,p):
 c.Perform(gp_Pnt(*map(float,p)),1e-6);r=c.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p);return r==TopAbs_IN
def points():
 ps=[]
 for x,y,r in [(37,40,12),(8,7,3),(122,7,3),(8,73,3),(122,73,3)]:
  for z in (.1,2.1,4,7.9):
   for t in range(0,360,20):
    a=math.radians(t)
    for dr in (-.11,.11):ps.append((x+(r+dr)*math.cos(a),y+(r+dr)*math.sin(a),z))
 for x in (75.9,76.1,111.9,112.1):
  for y in (27.1,32,40,49,52.9):
   for z in (.1,4,7.9):ps.append((x,y,z))
 for y in (26.9,27.1,52.9,53.1):
  for x in (76.1,88,100,111.9):
   for z in (.1,4,7.9):ps.append((x,y,z))
 for r in RIB:
  for t in (.001,.02,.1,.25,.5,.75,.9,.98,.999):
   x=r['x_min']+(r['x_max']-r['x_min'])*t;lo,hi=rib_boundary(r,x)
   for y in (lo-.11,lo+.11,hi-.11,hi+.11):
    for z in (8.1,(8+r['z_max'])/2,r['z_max']-.1):ps.append((x,y,z))
   for z in (r['z_max']-.1,r['z_max']+.1):ps.append((x,r['center_y'],z))
  for x in (r['x_min']-.1,r['x_min']+.1,r['x_max']-.1,r['x_max']+.1):
   for z in (8.1,r['z_max']-.1):ps.append((x,r['center_y'],z))
 for p in [(57,40,4),(70,40,4),(37,25,4),(94,25,4),(115,40,4),(65,40,4),(37,40,9),(94,40,9),(60,12,7.9),(60,68,7.9)]:ps.append(p)
 return ps
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def ribpart(r,x):
 n=max(0,min(x,r['x_max'])-r['x_min']);length=r['x_max']-r['x_min'];a,b=r['width_at_min'],r['width_at_max']
 return (a*n+(b-a)*n*n/(2*length))*(r['z_max']-8)
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ,'authority bytes'
 s=read(path);exp=volume()['net_total'];assert near(s.Volume(),exp,.001),('analytic volume',s.Volume(),exp)
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,130,0,80,0,19)))
 vs=cq.Solid.makeBox(130,80,8).cut(s).Solids();assert len(vs)==6,('actual independent bounded windows/holes',len(vs))
 vc=[BRepClass3d_SolidClassifier(v.wrapped) for v in vs];addresses=[('W1',37,40,math.pi*144*8),('W2',94,40,36*26*8),('H1',8,7,math.pi*9*8),('H2',122,7,math.pi*9*8),('H3',8,73,math.pi*9*8),('H4',122,73,math.pi*9*8)]
 seen=set();voids=[]
 for key,x,y,ev in addresses:
  hits=[i for i,c in enumerate(vc) if all(classify(c,(x,y,z)) for z in (.1,4,7.9))]
  assert len(hits)==1 and hits[0] not in seen;idx=hits[0];seen.add(idx);v=vs[idx]
  assert near(v.Volume(),ev,.001),('addressed void volume',key,v.Volume(),ev)
  openings=[]
  for f in v.Faces():
   b=f.BoundingBox()
   if f.geomType()=='PLANE' and near(b.zmin,b.zmax):
    assert near(b.zmin,0) or near(b.zmin,8)
    assert near(f.Area(),ev/8,.001);openings.append({'z_mm':b.zmin,'area_mm2':f.Area()})
  assert len(openings)==2;voids.append({'id':key,'volume_mm3':v.Volume(),'actual_openings':openings})
 cyl=[];w2=[];top=[];sides=[]
 for f in s.Faces():
  b=f.BoundingBox();g=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   q=g.Cylinder();c=q.Location().Coord();d=q.Axis().Direction().Coord();assert near(abs(d[2]),1)
   cyl.append((round(q.Radius(),6),round(c[0],6),round(c[1],6),round(b.zmin,6),round(b.zmax,6)))
  elif f.geomType()=='PLANE':
   q=g.Plane();n=q.Axis().Direction().Coord();p=q.Location().Coord()
   if near(b.zmin,0) and near(b.zmax,8):
    if near(b.xmin,b.xmax) and (near(b.xmin,76) or near(b.xmin,112)):
     assert near(b.ymin,27) and near(b.ymax,53) and near(f.Area(),26*8,.001);w2.append(('X',round(b.xmin,6)))
    if near(b.ymin,b.ymax) and (near(b.ymin,27) or near(b.ymin,53)):
     assert near(b.xmin,76) and near(b.xmax,112) and near(f.Area(),36*8,.001);w2.append(('Y',round(b.ymin,6)))
   if near(b.zmin,b.zmax) and any(near(b.zmin,r['z_max']) for r in RIB):
    r=next(r for r in RIB if near(b.zmin,r['z_max']));pts=[v.Center().toTuple() for v in f.Vertices()]
    assert len(pts)==4
    for x,w in ((r['x_min'],r['width_at_min']),(r['x_max'],r['width_at_max'])):
     ys=sorted(p[1] for p in pts if near(p[0],x));assert len(ys)==2 and near(ys[1]-ys[0],w) and near(sum(ys)/2,r['center_y']),('actual rib top endpoints',r['id'],x,ys,w)
    assert near(f.Area(),(r['x_max']-r['x_min'])*(r['width_at_min']+r['width_at_max'])/2,.001)
    top.append({'id':r['id'],'actual_vertices_mm':pts,'area_mm2':f.Area()})
   if near(b.zmin,8) and any(near(b.zmax,r['z_max']) for r in RIB) and abs(n[1])>.9:
    r=next(r for r in RIB if near(b.zmax,r['z_max']));sl=(r['width_at_max']-r['width_at_min'])/(2*(r['x_max']-r['x_min']))
    assert near(abs(n[0]/n[1]),abs(sl),1e-6) and near(n[2],0) and near(b.xmin,r['x_min']) and near(b.xmax,r['x_max'])
    assert near(f.Area(),(r['z_max']-8)*(r['x_max']-r['x_min'])*math.sqrt(1+sl*sl),.001)
    sides.append({'id':r['id'],'normal':n,'actual_area_mm2':f.Area()})
  else:raise AssertionError(('unexpected surface',f.geomType()))
 assert sorted(cyl)==sorted([(12,37,40,0,8),(3,8,7,0,8),(3,122,7,0,8),(3,8,73,0,8),(3,122,73,0,8)])
 assert sorted(w2)==[('X',76),('X',112),('Y',27),('Y',53)] and len(top)==2 and len(sides)==4
 cl=BRepClass3d_SolidClassifier(s.wrapped);ps=points()
 for p in ps:assert classify(cl,p)==inside(p),('actual material/void witness',p)
 # Normal thickness across the actual x sections, independently of top-plane geometry.
 stations=[]
 for x in (20.1,37,60,94,111.9):
  g=cut_projection(s,0,x,1,(0,1,0));ls=closed_loops(g['section'])
  for r in RIB:
   ys=[p[0] for l in ls for p in l if near(p[1],r['z_max'])]
   assert len(ys)>=2 and near(max(ys)-min(ys),thickness(r,x)) and near((min(ys)+max(ys))/2,r['center_y']),('actual cross-rib width',r['id'],x,ys)
   stations.append({'id':r['id'],'x_mm':x,'actual_width_y_mm':max(ys)-min(ys),'analytic_width_y_mm':thickness(r,x)})
 gs=views(s);base=volume()['net_base'];ar=math.pi*144*8;h=math.pi*9*8
 ex={'A':(area_cut_x(37)['total_mm2'],37*80*8-ar/2-2*h+sum(ribpart(r,37) for r in RIB)),
     'B':(area_cut_x(94)['total_mm2'],94*80*8-ar-18*26*8-2*h+sum(ribpart(r,94) for r in RIB)),
     'C':(1994,130*68*8-ar-36*26*8-2*h+3816/2+7084),
     'D':(2052,130*12*8-2*h+7084/2)}
 sec=[]
 for k,(a,v) in ex.items():
  g=gs[k];l=closed_loops(g['section']);aa=sum(area(q) for q in l)
  assert near(aa,a,.01) and near(g['remaining_volume_mm3'],v,.001),('actual full cuts',k,aa,a,g['remaining_volume_mm3'],v)
  sec.append({'section':k,'actual_area_mm2':aa,'analytic_area_mm2':a,'actual_halfspace_mm3':g['remaining_volume_mm3'],'analytic_halfspace_mm3':v,'closed_loops':len(l)})
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':exp,'actual_bounded_through_voids':voids,'true_cylinders':cyl,'true_rectangle_planes':w2,'true_rib_top_planes':top,'true_rib_side_planes':sides,'actual_width_stations':stations,'actual_material_probes':len(ps),'sections':sec,'manufacturing_release_allowed':False}
