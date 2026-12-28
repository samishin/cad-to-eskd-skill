"""Actual analytic toroidal transitions and localized mutually perpendicular flat cuts."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq
from scipy.integrate import quad
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,A,B,E
from paper_form1_layout import verify_form1
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='1f8585fdcefd079baf2d782d36db4b6c8d00f2254bfd1531e46f8c1ba1631353'
near=lambda a,b,t=.0004:abs(a-b)<t
def check_authority(path):
 r=json.loads(Path(path).read_text());assert r.get('designation')=='СПУРВ.0312' and r.get('revision')=='01' and r.get('manufacturing_release_allowed') is False
 assert sha(Path(path))==REQHASH,'authority changed'
def radius(z):
 if z<8:return 22+math.sqrt(max(0,8**2-(z-8)**2))
 if z>59:return 25+math.sqrt(max(0,5**2-(z-59)**2))
 return 30
def segment(r,d):
 return 0 if r<=d else r*r*math.acos(d/r)-d*math.sqrt(r*r-d*d)
def check_model(path):
 check_authority(ROOT/'requirements.json')
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-30,30,-30,30,0,64))),'bounds'
 lstart=8-math.sqrt(64-16);uend=59+math.sqrt(25-4)
 vlo=quad(lambda z:segment(radius(z),26),lstart,6.5,epsabs=1e-8)[0];vup=quad(lambda z:segment(radius(z),27),60.5,uend,epsabs=1e-8)[0]
 base=sum(quad(lambda z:math.pi*(radius(z)**2-100),a,b,epsabs=1e-8)[0] for a,b in ((0,8),(8,59),(59,64)))
 vol=base-vlo-vup;props=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True,False);actual=props.Mass();assert near(actual,vol,.005) and near(s.Volume(),vol,.15),('independent volume',actual,s.Volume(),vol)
 tor=[f for f in s.Faces() if f.geomType()=='TORUS'];cy=[f for f in s.Faces() if f.geomType()=='CYLINDER'];pl=[f for f in s.Faces() if f.geomType()=='PLANE'];assert len(tor)==2 and len(cy)==2 and len(pl)==6
 areas=[];analytic_areas=[];actual_flat=[]
 for M,m,z0,lo,hi,d,zL,zH in ((22,8,8,-math.pi/2,0,26,0,6.5),(25,5,59,0,math.pi/2,27,60.5,64)):
  def integr(t):
   r=M+m*math.cos(t);z=z0+m*math.sin(t)
   cut=2*math.acos(d/r) if zL<z<zH and r>d else 0
   return m*r*(2*math.pi-cut)
  bounds=[lo,hi]
  for z in (zL,zH):
   t=math.asin((z-z0)/m)
   if lo<t<hi:bounds.append(t)
  for t in (math.acos((d-M)/m),-math.acos((d-M)/m)):
   if lo<t<hi:bounds.append(t)
  bounds=sorted(set(bounds));area=sum(quad(integr,l,r,epsabs=1e-7)[0] for l,r in zip(bounds,bounds[1:]))
  ff=[]
  for f in tor:
   c=f._geomAdaptor().Torus();p=c.Axis().Location();dr=c.Axis().Direction()
   if all(near(a,b) for a,b in zip((c.MajorRadius(),c.MinorRadius(),p.X(),p.Y(),p.Z(),abs(dr.Z())),(M,m,0,0,z0,1))) and near(f.Area(),area,.005):ff.append(f)
  assert len(ff)==1,('true interrupted torus',M,m,z0,area);areas.append(ff[0].Area());analytic_areas.append(area)
 for r,z,Z in ((30,8,59),(10,0,64)):
  assert sum(near(f._geomAdaptor().Cylinder().Radius(),r) and near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,Z) and near(f.Area(),2*math.pi*r*(Z-z),.003) for f in cy)==1,'untouched cylinder address'
 flat_areas=[quad(lambda z:2*math.sqrt(max(0,radius(z)**2-26**2)),lstart,6.5,epsabs=1e-8)[0],quad(lambda z:2*math.sqrt(max(0,radius(z)**2-27**2)),60.5,uend,epsabs=1e-8)[0]]
 for normal,c,z,Z,area in (((1,0,0),26,lstart,6.5,flat_areas[0]),((0,-1,0),-27,60.5,uend,flat_areas[1])):
  ff=[f for f in pl if math.dist(f.normalAt().toTuple(),normal)<.0001 and near(f.Center().x if normal[0] else f.Center().y,c) and near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,Z) and near(f.Area(),area,.003)]
  assert len(ff)==1,('actual flat plane and address',normal,c,z,Z,area);actual_flat.append(ff[0].Area())
 for z,normal,area in ((6.5,(0,0,-1),segment(radius(6.5),26)),(60.5,(0,0,1),segment(radius(60.5),27))):
  assert sum(math.dist(f.normalAt().toTuple(),normal)<.0001 and near(f.Center().z,z) and near(f.Area(),area,.003) for f in pl)==1,'actual flat stop plane'
 count=0
 def test(x,y,z):
  nonlocal count
  r=math.hypot(x,y);q=radius(z)
  if min(abs(r-10),abs(r-q),abs(x-26),abs(y+27))<1e-6:return
  want=10<r<q and not (z<6.5 and x>26) and not(z>60.5 and y<-27)
  assert s.isInside(cq.Vector(x,y,z),1e-7)==want,('actual material/void',x,y,z,want);count+=1
 for z in (.1,lstart-.02,lstart+.02,3,6.45,6.55,7.95,8.05,35,58.95,59.05,60.45,60.55,62,uend-.02,uend+.02,63.95):
  q=radius(z)
  for deg in range(0,360,5):
   t=math.radians(deg)
   for r in (9.95,10.05,q-.05,q+.05):test(r*math.cos(t),r*math.sin(t),z)
  for x in (25.95,26.05):
   for y in (-10,0,10):test(x,y,z)
  for y in (-27.05,-26.95):
   for x in (-10,0,10):test(x,y,z)
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[3:]]==[2,2]
 return s,{'solid_volume_mm3':actual,'default_volume_mm3':s.Volume(),'adaptive_integral_error_estimate':er,'analytic_volume_mm3':vol,'actual_torus_areas_mm2':areas,'analytic_torus_areas_mm2':analytic_areas,'actual_flat_areas_mm2':actual_flat,'analytic_flat_areas_mm2':flat_areas,'actual_flat_z_limits':[[lstart,6.5],[60.5,uend]],'removed_flat_volumes_mm3':[vlo,vup],'actual_material_void_probes':count,'actual_section_loops':[2,2],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А2',designation='СПУРВ.0312',name='Ролик с лысками',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('⌀60','64','⌀20','R8','R5','6,5','3,5','26','27','А–А','Б–Б','В','нижняя по +X, верхняя по -Y.'):assert q in txt,('missing text',q)
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
 paths=p.get_drawings(extended=True);lines={}
 def key(a,b):return tuple(round((i+j)/.2) for i,j in zip(a,b))
 for q in paths:
  for it in q.get('items',[]):
   if it[0]=='l' and q.get('type') in ('s','fs'):
    a0,b0=[(v.x/U,v.y/U) for v in it[1:]]
    lines.setdefault(key(a0,b0),[]).append((a0,b0,(q.get('width') or 0)/U))
 def has(a,b,w):
  i,j=key(a,b)
  return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.012 for x in range(i-1,i+2) for y in range(j-1,j+2) for v in lines.get((x,y),[]))
 v=(metrics or {}).get('actual_views') or views(s);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['sharp']+v[2]['silhouette'],E)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[3:],(A,B))]:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==2,'actual hatch clipping'
 for a,b in (((40,43),(160,43)),((26,67),(26,195)),((384,182),(384,195)),((398,67),(398,74)),((300,228),(352,228)),((426,38),(480,38))):assert has(a,b,.3),'actual dimension line'
 for tip,bend,end,label in ((T((0,10)),(153,265),(190,265),'⌀20'),(A((-22-8/math.sqrt(2),8-8/math.sqrt(2))),(215,220),(182,220),'R8'),(B((25+5/math.sqrt(2),59+5/math.sqrt(2))),(563,44),(586,44),'R5')):
  assert has(tip,bend,.3) and has(bend,end,.3)
  assert any(tstr(q)==label and abs((q['bbox'][0]+q['bbox'][2])/2/U-(bend[0]+end[0])/2)<.5 and abs(q['bbox'][3]/U-bend[1])<7 for q in tr),'actual radius/diameter address'
 # Radius arrow actual radial direction, not generic leader arbitrary tangent.
 for tip,bend,c in ((A((-22-8/math.sqrt(2),8-8/math.sqrt(2))),(215,220),A((-22,8))),(B((25+5/math.sqrt(2),59+5/math.sqrt(2))),(563,44),B((25,59)))):
  dx,dy=tip[0]-bend[0],tip[1]-bend[1];u,w=tip[0]-c[0],tip[1]-c[1];assert abs(dx*w-dy*u)<.002,'nonradial radius line'
 def dark(box):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<100 for v in z.samples)
 for q in ((250,110,260,120),(330,150,340,160),(430,110,440,120),(510,150,520,160)):assert dark(q)>100,('actual hatch missing',q)
 for q in ((287,110,294,120),(467,110,474,120)):assert dark(q)==0,('actual void hatch leaked',q)
 assert sum(tstr(q)=='СПУРВ.0312' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':2,'actual_radius_diameter_leaders':3,'actual_dimension_lines':6}
if __name__=='__main__':
 p=ROOT/'SPURV-0312.step';s,m=check_model(p);print('CAD',m['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0312.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['height','outer_d','bore','lower_R','upper_R','lower_chamfer','upper_chamfer','no_lower_flat','no_upper_flat','lower_flat_offset','upper_flat_offset','lower_flat_end','upper_flat_start','lower_mirror','upper_mirror','lower_swap_direction','upper_swap_direction']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','wrong_section','wrong_flat_depth','wrong_radius']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))
