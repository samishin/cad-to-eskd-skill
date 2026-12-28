from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def xy(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='5f203a26c2bc1086345de910f93e982c17379101cc4cf1ebcb61eec361324266' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(54*math.cos(math.radians(115)),54,0,54,-12,18)),'actual formed sector extents'
 theta=math.radians(115);torus=[];lip=[];holes=[];planes=[]
 for f in s.Faces():
  a=f._geomAdaptor()
  if f.geomType()=='TORUS':
   c=a.Torus();ax=c.Axis();p=ax.Location();n=ax.Direction();u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped)
   assert abs(n.Z())>.999999 and eq((p.X(),p.Y()),(0,0)),'toroidal axis'
   torus.append((c.MajorRadius(),c.MinorRadius(),p.Z(),math.degrees(u1-u0),math.degrees(v1-v0),f.Area()))
  elif f.geomType()=='CYLINDER':
   c=a.Cylinder();ax=c.Axis();p=ax.Location();n=ax.Direction();u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped);r=c.Radius();bb=f.BoundingBox()
   assert abs(n.Z())>.999999,'cylinder axes at Z'
   if r>15:lip.append((r,p.X(),p.Y(),math.degrees(u1-u0),bb.zmin,bb.zmax,f.Area()))
   else:holes.append((r,p.X(),p.Y(),bb.zmin,bb.zmax,f.Area()))
  else:
   assert f.geomType()=='PLANE',('unexpected face',f.geomType())
   bb=f.BoundingBox();d=a.Axis().Direction();planes.append((bb.zmin,bb.zmax,d.X(),d.Y(),d.Z(),f.Area(),f.Center().toTuple()))
 assert len(torus)==4 and all(any(eq(a,e,1e-4) for a in torus) for e in [(r,k,z,115,90,theta*k*(r*math.pi/2+sgn*k)) for r,z,sgn in ((24,-4,-1),(48,6,1)) for k in (4,6)]),'four actual quarter torus surfaces/major/minor radii/sweep'
 assert len(lip)==4 and all(any(eq(a,e) for a in lip) for e in [(r,0,0,115,z0,z1,theta*r*(z1-z0)) for r,z0,z1 in ((18,-12,-4),(20,-12,-4),(52,6,18),(54,6,18))]),'true opposite sector lip cylinders'
 assert len(holes)==2 and all(any(eq(a,e) for a in holes) for e in [(2.5,*xy(32,30),0,2,10*math.pi),(3,*xy(40,80),0,2,12*math.pi)]),'polar through-hole axes and thickness'
 assert len(planes)==6
 area=theta/2*(48**2-24**2)-math.pi*(2.5**2+3**2)
 for z in (0,2):assert any(eq(p[:2],(z,z)) and abs(p[5]-area)<1e-5 for p in planes),'true flat plate area and gauge'
 for z,r0,r1 in ((-12,18,20),(18,52,54)):
  assert any(eq(p[:2],(z,z)) and abs(p[5]-theta/2*(r1*r1-r0*r0))<1e-5 for p in planes),'actual lip end annular sector'
 assert sum(abs(p[4])<1e-7 and abs(p[5]-(88+10*math.pi))<1e-5 for p in planes)==2,'two planar sector ends actual meridian area'
 def ins(r,a,z):return s.isInside(cq.Vector(*xy(r,a),z),1e-7)
 for a in (5,55,100,114.8):
  for m in (8,30,55,82):
   beta=math.radians(m)
   for r,z,sgn in ((24,-4,-1),(48,6,1)):
    def at(k):return (r+sgn*k*math.sin(beta),a,z-sgn*k*math.cos(beta))
    assert ins(*at(5)) and not ins(*at(3.95)) and not ins(*at(6.05)),'actual opposed toroidal constant gauge'
  for r in (26,36,46):
   assert ins(r,a,1) and not ins(r,a,-.05) and not ins(r,a,2.05),'flat constant gauge'
  for r,z in ((19,-6),(19,-11.9),(53,8),(53,17.9)):
   assert ins(r,a,z) and not ins(r-1.05,a,z) and not ins(r+1.05,a,z),'lip cylindrical constant gauge'
 for a in (-.2,115.2):assert not ins(36,a,1),'sector angular endpoints'
 for r,a,rr in ((32,30,2.5),(40,80,3)):
  x,y=xy(r,a);assert not ins(r,a,1) and s.isInside(cq.Vector(x+rr+.1,y,1),1e-7),'true through-hole'
 expected=theta*(3304+360*math.pi)-2*math.pi*(2.5**2+3**2)
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);vol=p.Mass()
 assert abs(vol-expected)<.001 and abs(s.Volume()-expected)<.001,('analytic volume',vol,expected)
 v=views(s);loops=len(closed_loops(v[2]['section']));assert loops==1
 return s,{'faces':len(s.Faces()),'torus_surfaces':torus,'lip_cylinders':lip,'through_holes':holes,'volume_mm3':vol,'theoretical_mm3':expected,'section_loops':loops,'toroidal_gauge_stations':32,'flat_gauge_stations':12,'lip_gauge_stations':16},v
def check_pdf(path,s,geo):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0182',name='Сектор с отбортовками',scale='2:1',material=None,revision='01')
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x=None,y=None,h=None):
   v=[(b,z) for q,b,z in traces if q==t and (x is None or b[0]-.25<=x<=b[2]+.25) and (y is None or b[1]-.25<=y<=b[3]+.25)]
   assert len(v)==1,('addressed text',t,x,y,v)
   b,z=v[0]
   if h is not None:assert abs(z-h)<.02,('font height',t,z,h)
   assert any(k<140 for k in p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in b]),colorspace=fitz.csGRAY,alpha=False).samples)
   return z,b
  for t,x,y in [('115°±0,5°',188,151),('24±0,1',373,78),('48±0,1',421,243),('R4±0,1',455,191),('R4±0,1',489,127),('2±0,1',476.5,147),('12±0,2',565,119),('8±0,2',375,199),('Ra 3,2',552,20)]:mark(t,x,y,3.5)
  for t,x,y in [('А-А',454,58),('Б',315,317),('Б',253,134),('А',132,149),('А',132,276)]:
   h,b=mark(t,x,y,7);gs=[font['glyf'][font.getBestCmap()[ord(c)]] for c in t];actual=max(v.yMax for v in gs)/font['head'].unitsPerEm/CAP*h;assert 6.85<actual<7.15,('physical label glyph',t,actual)
  mark('(4:1)',467,59,3.5);mark('(1:1)',323,319,3.5)
  rows=[('Поз.','R±0,1','Угол±0,5°','Диаметр'),('1','32','30°','⌀5±0,1'),('2','40','80°','⌀6±0,1')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):mark(t,[44,86.5,143,211.5][j],326+10*i,3.2)
  for t,x,y in [('1',147.4,216),('2',164.9,197)]:mark(t,x,y,3.5)
  assert any(t=='5. Учебная геометрия, не для производства.' for t,b,h in traces)
  assert any(t=='1. Оба отгиба 90°±0,5°; один вверх, другой вниз.' for t,b,h in traces)
  lines=[];arrows=[];cubic=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='l':lines.append((tuple((v.x/U,v.y/U) for v in it[1:]),wd))
    if it[0]=='c':cubic.append(it)
  def exact(a,b,w):
   return any(abs(w-z)<.015 and ((math.dist(a,x)<.045 and math.dist(b,y)<.045) or (math.dist(a,y)<.045 and math.dist(b,x)<.045)) for (x,y),z in lines)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(v,z)<.06 for z in pts) for v in exp) for pts in arrows),('physical arrow',t,d)
  arrow((120,150),(-1,0));arrow((120,277),(-1,0));arrow((244,105),(0,-1))
  for num,r,theta,rr in ((1,32,30,2.5),(2,40,80,3)):
   x,y=xy(r,theta);h=T((x,y));tip=T((x-rr,y)) if num==1 else T((x+rr,y));b=(h[0]-17,h[1]-14) if num==1 else (h[0]+20,h[1]+13)
   assert exact(b,tip,.22);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
  counts={}
  for name,k,fn in [('front',0,F),('top',1,T),('bottom_aux',3,B)]:
   n=0
   for line in geo[k]['sharp']+geo[k]['silhouette']:
    for a,b in zip(line,line[1:]):
     assert exact(fn(a),fn(b),.6),('missing projected contour',name,a,b);n+=1
   counts[name]=n
  n=0
  for loop in closed_loops(geo[2]['section']):
   for a,b in zip(loop,loop[1:]):
    assert exact(A(a),A(b),.6),'section intersection boundary';n+=1
  counts['removed_section']=n
  # Independent true projected arc samples, including both toroidal meridian pairs at 4:1.
  segs=np.array([p for p,z in lines if abs(z-.6)<.01]);aa=segs[:,0,:];bb=segs[:,1,:];vv=bb-aa;dd=np.sum(vv*vv,axis=1)
  def dist(q):
   t=np.clip(np.sum((q-aa)*vv,axis=1)/np.maximum(dd,1e-20),0,1);return float(np.min(np.linalg.norm(aa+t[:,None]*vv-q,axis=1)))
  errs=[]
  for x,y,r,start,end in [(120,267,108,0,115),(120,267,104,0,115),(120,267,36,0,115),(421,183,16,90,180),(421,183,24,90,180),(517,143,16,-90,0),(517,143,24,-90,0)]:
   e=max(dist(np.array([x+r*math.cos(math.radians(a)),y-r*math.sin(math.radians(a))])) for a in range(start,end+1,5));assert e<.02,('analytic arc vs actual paper contour',e,x,y,r);errs.append(e)
  # Visible hatch pixels, not unrendered vector lines, and white outside body.
  pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(435*U,160.5*U,450*U,165.5*U),colorspace=fitz.csGRAY,alpha=False);hatchink=sum(i<120 for i in pix.samples);assert hatchink>100,'actual hatch absent'
  pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(445*U,174*U,460*U,182*U),colorspace=fitz.csGRAY,alpha=False);assert sum(i<120 for i in pix.samples)<5,'hatch outside body'
  h=(540,26);a=(540-5.25/math.sqrt(3),26-5.25);b=(540+10.5/math.sqrt(3),15.5);c=(582,15.5)
  assert exact(a,h,.45) and exact(h,b,.45) and exact(b,c,.45),'general Ra physical symbol'
  assert not any(t in ('(',')') and box[0]>520 and box[1]<40 for t,box,z in traces),'no exception bracket'
  return {'form1':stamp,'view_segments':counts,'analytic_arc_max_errors_paper_mm':errs,'hatch_pixels':hatchink,'section_and_aux_label_height_mm':7,'general_ra':'3,2','addressed_table_cells':12}
def main(heavy=False):
 s,a,v=check_model(ROOT/'SPURV-0182.step');b=check_pdf(ROOT/'SPURV-0182.pdf',s,v)
 report={'status':'pass','step':sha(ROOT/'SPURV-0182.step'),'pdf':sha(ROOT/'SPURV-0182.pdf'),'requirements':sha(ROOT/'requirements.json'),'cad':a,'pdf_proof':b,'manufacturing_release_allowed':False,'complete_normative_review':False}
 if heavy:
  neg={}
  with tempfile.TemporaryDirectory() as td:
   td=Path(td);repeat=td/'repeat.pdf';render(ROOT/'SPURV-0182.step',repeat);assert sha(repeat)==report['pdf'];report['repeat_pdf_exact']=True
   for k in ('sector','inner_tangent','outer_tangent','inner_bend','outer_bend','gauge','inner_lip','outer_lip','hole_r1','hole_a1','hole_d1','hole_r2','hole_a2','hole_d2','swap_holes','wrong_A','omit_hatch','rough_value','rough_scale'):
    q=td/(k+'.pdf');render(ROOT/'SPURV-0182.step',q,k)
    try:check_pdf(q,s,v)
    except AssertionError as e:neg['PDF:'+k]=str(e)
    else:raise AssertionError(('accepted wrong PDF',k))
   for k in ('thickness','angle','inner_tangent','outer_tangent','inner_bend_r','outer_bend_r','inner_lip','outer_lip','hole1_r','hole1_theta','hole1_diameter','hole2_r','hole2_theta','hole2_diameter'):
    q=td/(k+'.step');model(q,k)
    try:check_model(q)
    except AssertionError as e:neg['STEP:'+k]=str(e)
    else:raise AssertionError(('accepted wrong STEP',k))
  report['negative_cases']=neg;assert len(neg)==33
 print(json.dumps(report,ensure_ascii=False,indent=2,default=str))
if __name__=='__main__':main('--heavy' in sys.argv)
