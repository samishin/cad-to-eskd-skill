from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,D,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def polar(x,y,r,a):a=math.radians(a);return (x+r*math.cos(a),y+r*math.sin(a))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='51d5018619b0d5498d5881bc0136eec07aaac11a460590c4c8bc3c76c180a057' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-56,56,-32,32,0,26)),'actual oblong and boss extents'
 cyl=[];planes=[]
 for f in s.Faces():
  a=f._geomAdaptor()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();ax=c.Axis();p=ax.Location();n=ax.Direction();u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped);bb=f.BoundingBox()
   assert abs(n.Z())>.999999,'actual cylinders parallel Z'
   cyl.append((c.Radius(),p.X(),p.Y(),math.degrees(u1-u0),bb.zmin,bb.zmax,f.Area()))
  else:
   assert f.geomType()=='PLANE',('unexpected face',f.geomType())
   bb=f.BoundingBox();planes.append((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax,f.Area(),f.Center().toTuple()))
 def expect(e,why):assert any(eq(a,e,1e-4) for a in cyl),(why,e)
 for x in (-24,24):expect((32,x,0,180,0,12,32*math.pi*12),'true oblong end cylinder centers/radius/length')
 for r,z0,z1 in ((23,12,26),(10,0,21),(14,21,26)):expect((r,14,-3,360,z0,z1,2*math.pi*r*(z1-z0)),'offset independent boss/bore/step axis')
 for r in (16,20):expect((r,14,-3,90,24,26,math.pi*r),'actual local groove walls')
 for r,x,y in ((3,-30,15),(4,-30,-15),(2.5,43,8)):expect((r,x,y,360,0,12,2*math.pi*r*12),'true hole axes and through extents')
 for x in (-40,-30):expect((3,x,2,180,0,12,3*math.pi*12),'slot true semicircular ends')
 assert len(cyl)==12 and len(planes)==11,('face topology',len(cyl),len(planes))
 for y in (-32,32):assert any(eq(p[:6],(-24,24,y,y,0,12)) and abs(p[6]-576)<1e-5 for p in planes),'true base tangent straight side'
 for y in (-1,5):assert any(eq(p[:6],(-40,-30,y,y,0,12)) and abs(p[6]-120)<1e-5 for p in planes),'true slot straight wall'
 for ang in (35,125):
  x,y=polar(14,-3,18,ang);assert any(eq(p[4:6],(24,26)) and abs(p[6]-8)<1e-5 and eq(p[7],(x,y,25)) for p in planes),'actual radial groove side'
 assert any(eq(p[4:6],(24,24)) and abs(p[6]-math.pi/4*(20**2-16**2))<1e-5 for p in planes),'actual groove floor'
 assert any(eq(p[4:6],(21,21)) and abs(p[6]-math.pi*(14**2-10**2))<1e-5 for p in planes),'true counterbore annular step floor'
 def inside(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for a in (5,34.8,35.2,60,90,124.8,125.2,170,270):
  local=35<a<125
  for r in (15.95,16.05,18,19.95,20.05):
   x,y=polar(14,-3,r,a)
   assert inside(x,y,23.95), 'floor material below groove'
   assert inside(x,y,24.05)!= (local and 16<r<20),'exact local angular and radial groove address'
   assert inside(x,y,25.9)!= (local and 16<r<20),'true sector not full annulus'
 for a in (0,90,180,270):
  for r,z,good in ((9.95,15,False),(10.05,15,True),(13.95,23,False),(14.05,23,True),(22.95,25,True),(23.05,25,False)):
   assert inside(*polar(14,-3,r,a),z)==good,'independent boss and bore wall'
 for x,y,r in ((-30,15,3),(-30,-15,4),(43,8,2.5)):
  assert not inside(x,y,6) and inside(x+r+.05,y,6),'real through hole'
 for x in (-39,-35,-31):
  assert not inside(x,2,6) and inside(x,5.05,6) and not inside(x,4.95,6),'slot width and through'
 assert not inside(-42.95,2,6) and inside(-43.05,2,6) and not inside(-27.05,2,6) and inside(-26.95,2,6),'slot length'
 expected=(48*64+math.pi*32**2)*12+math.pi*23**2*14-math.pi*10**2*26-math.pi*(14**2-10**2)*5-math.pi/4*(20**2-16**2)*2-math.pi*(3**2+4**2+2.5**2)*12-(10*6+math.pi*3**2)*12
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);vol=p.Mass()
 assert abs(vol-expected)<.001 and abs(s.Volume()-expected)<.001,('analytic volume',vol,expected)
 v=views(s);loops=[len(closed_loops(v[k]['section'])) for k in (2,3)];assert loops==[2,2]
 return s,{'faces':len(s.Faces()),'cylinders':cyl,'volume_mm3':vol,'theoretical_mm3':expected,'section_loops':loops,'local_groove_stations':45,'boss_bore_stations':24,'centers':{'O1':(0,0),'O2':(14,-3)}},v
def check_pdf(path,s,geo):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0186',name='Фланец со смещённым поясом',scale='2:1',material=None,revision='01')
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x=None,y=None,h=None):
   v=[(b,z) for q,b,z in traces if q==t and (x is None or b[0]-.25<=x<=b[2]+.25) and (y is None or b[1]-.25<=y<=b[3]+.25)]
   assert len(v)==1,('addressed text',t,x,y,v)
   b,z=v[0]
   if h is not None:assert abs(z-h)<.02,('font height',t,z,h)
   assert any(k<140 for k in p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in b]),colorspace=fitz.csGRAY,alpha=False).samples)
   return z,b
  for t,x,y in [('48±0,2',150,157),('R32±0,2',43,170),('⌀46±0,2',483,39),('⌀20±0,2',483,119),('⌀28±0,2',483,60),('14±0,1',578,72),('12±0,2',578,98),('16±0,1',440,146),('20±0,1',444,157),('5±0,1',372.5,163),('2±0,1',507,163),('Ra 3,2',552,20)]:mark(t,x,y,3.5)
  for t,x,y in [('А-А',455,32),('Б-Б',430,133),('В',484,245),('В',288,134),('А',29,261),('А',271,261),('Б',190,173),('Б',190,315)]:
   h,b=mark(t,x,y,7);gs=[font['glyf'][font.getBestCmap()[ord(c)]] for c in t];actual=max(v.yMax for v in gs)/font['head'].unitsPerEm/CAP*h;assert 6.85<actual<7.15,('physical label glyph',t,actual)
  mark('(1:1)',492,246,3.5)
  rows=[('Поз.','X±0,1','Y±0,1','Размер','Тип'),('1','-30','15','⌀6±0,1','Скв.'),('2','-30','-15','⌀8±0,1','Скв.'),('3','43','8','⌀5±0,1','Скв.'),('4','-35','2','16±0,1×6±0,1','Скв.')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):mark(t,[44,86.5,141.5,210.5,278][j],344+10*i,3.2)
  for t,x,y in [('1',113,197),('2',113,285),('3',259,211),('4',121.5,252),('К1',237,204),('К2',160.5,199),('О1',145,236),('О2',190,256)]:mark(t,x,y,3.5)
  tt=[(322,'1. О1: начало X,Y; X вправо, Y вверх. R32: обе крайние дуги.'),(329,'2. О2: X14±0,1 мм, Y-3±0,1 мм.'),(336,'3. К1 от +X 35°±0,5°, К2 от К1 90°±0,5°.'),(343,'4. Углы от О2 против часовой стрелки. 16 и 20 от О2.'),(350,'5. Паз 4: длина по X, ширина по Y.'),(357,'6. Материал, посадки и нагрузки не назначены. Не для производства.')]
  tt_boxes=[]
  for y,t in tt:
   h,b=mark(t,472.2,y-1,3)
   assert abs(b[0]-472)<.08 and b[2]<588 and b[1]>=318 and b[3]<360,('TT physical within x404..589 above form1',b)
   tt_boxes.append(b)
  assert len(tt_boxes)==6 and all(tt_boxes[i][3]<tt_boxes[i+1][1] for i in range(5)),'TT lines separated'

  lines=[];arrows=[];cubic=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='l':lines.append((tuple((v.x/U,v.y/U) for v in it[1:]),wd))
    if it[0]=='c':cubic.append(it)
  index={}
  def bucket(q):return (math.floor(q[0]*10),math.floor(q[1]*10))
  for (x,y),z in lines:
   index.setdefault(bucket(x),[]).append((x,y,z));index.setdefault(bucket(y),[]).append((y,x,z))
  def exact(a,b,w):
   i,j=bucket(a)
   return any(abs(w-z)<.015 and math.dist(a,x)<.045 and math.dist(b,y)<.045 for di in (-1,0,1) for dj in (-1,0,1) for x,y,z in index.get((i+di,j+dj),()))
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(v,z)<.06 for z in pts) for v in exp) for pts in arrows),('physical arrow',t,d)
  for x in (29,271):arrow((x,251),(0,-1))
  for y in (174,316):arrow((178,y),(-1,0))
  arrow((279,113),(0,-1))
  for i,(x,y,rr) in enumerate(((-30,15,3),(-30,-15,4),(43,8,2.5)),1):
   h=T((x,y));tip=T((x+rr,y));b=(h[0]+13,h[1]+13 if i==2 else h[1]-14)
   assert exact(b,tip,.22);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
  for tip,b in [(T((-27,2)),(112,256)),(T(polar(14,-3,18,35)),(228,208)),(T(polar(14,-3,18,125)),(153,203))]:
   assert exact(b,tip,.22);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
  counts={}
  for name,k,fn in [('front',0,F),('top',1,T),('A',2,A),('B',3,B),('bottom_aux',4,D)]:
   gg=geo[k]['full'] if k in (2,3) else geo[k];n=0
   for line in gg['sharp']+gg['silhouette']:
    for a,b in zip(line,line[1:]):
     assert exact(fn(a),fn(b),.6),('missing projected contour',name,a,b);n+=1
   counts[name]=n
   if k in (2,3):
    for loop in closed_loops(geo[k]['section']):
     for a,b in zip(loop,loop[1:]):assert exact(fn(a),fn(b),.6),'section intersection boundary'
  # Independent exact-address witness for the A-A bore label. Use the
  # actual PDF text extent and original untrimmed phase as references.
  _,bb=mark('⌀20±0,2',483,119,3.5)
  aa_axis=sorted(tuple(sorted((a[1],b[1]))) for (a,b),wd in lines
      if abs(wd-.2)<.01 and max(abs(a[0]-483),abs(b[0]-483))<.035
      and min(a[1],b[1])>=66.95 and max(a[1],b[1])<=120.05)
  assert aa_axis and aa_axis[-1][1]<=bb[1]-.20,'A-A axis intersects bore dimension field'
  from centerlines import center_segments
  original=[(a[1],b[1]) for a,b in center_segments((483,67),(483,120),anchors=[(483,69),(483,110)])]
  assert len(aa_axis)==len(original),'A-A excess axis removal'
  assert all(max(abs(a-x),abs(b-y))<.03 for (a,b),(x,y) in zip(aa_axis[:-1],original[:-1])),'A-A axis phase changed'
  assert abs(aa_axis[-1][0]-original[-1][0])<.03 and aa_axis[-1][1]>bb[1]-.45,'A-A excess axis removal'
  # Actual centre-line of the auxiliary bottom view: exact endpoint and rhythmic strokes.
  axis=[]
  for (a,b),wd in lines:
   if abs(wd-.2)<.01 and abs(a[0]-487)<.03 and abs(b[0]-487)<.03 and abs(a[1]-b[1])>.1 and min(a[1],b[1])>=242.9 and max(a[1],b[1])<=321.1:
    axis.append(tuple(sorted((a[1],b[1]))))
  axis.sort();assert len(axis)==13 and abs(axis[0][0]-243)<.03 and abs(axis[-1][1]-317)<.03,('aux centreline physical endpoint',axis)
  assert all(abs(axis[i+1][0]-axis[i][1]-1.5)<.03 for i in range(12)),'centreline equal gaps'
  assert all(abs(axis[i][1]-axis[i][0]-1.2)<.03 for i in range(1,13,2)),'centreline short strokes'
  assert all(6.3<axis[i][1]-axis[i][0]<7.6 for i in range(0,13,2)),'centreline approximately equal long strokes'
  assert axis[6][0]<281 and axis[6][1]>283 and axis[-1][1]-314>2.95,'intersection on long stroke and 3 mm beyond contour'
  # Independent analytic arcs from two original coordinate origins in physical PDF.
  segs=np.array([p for p,z in lines if abs(z-.6)<.01]);aa=segs[:,0,:];bb=segs[:,1,:];vv=bb-aa;dd=np.sum(vv*vv,axis=1)
  def dist(q):
   t=np.clip(np.sum((q-aa)*vv,axis=1)/np.maximum(dd,1e-20),0,1);return float(np.min(np.linalg.norm(aa+t[:,None]*vv-q,axis=1)))
  errs=[]
  for x,y,r,start,end in [(102,245,64,90,270),(198,245,64,-90,90),(178,251,46,0,360),(178,251,28,0,360),(178,251,20,0,360),(178,251,32,35,125),(178,251,40,35,125)]:
   e=max(dist(np.array([x+r*math.cos(math.radians(a)),y-r*math.sin(math.radians(a))])) for a in range(start,end+1,5));assert e<.02,('analytic arc vs actual paper contour',e,x,y,r);errs.append(e)
  hatchink=[]
  for r in [(350,90,369,106),(382,200,395,217)]:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[x*U for x in r]),colorspace=fitz.csGRAY,alpha=False);hatchink.append(sum(i<120 for i in pix.samples))
  assert min(hatchink)>100,('actual hatch absent',hatchink)
  for r in [(472,78,478,84),(411,197,418,205),(458,175.5,462,176.5)]:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[x*U for x in r]),colorspace=fitz.csGRAY,alpha=False);assert sum(i<120 for i in pix.samples)<10,('hatch in void',r)
  h=(540,26);a=(540-5.25/math.sqrt(3),26-5.25);b=(540+10.5/math.sqrt(3),15.5);c=(582,15.5)
  assert exact(a,h,.45) and exact(h,b,.45) and exact(b,c,.45),'general Ra physical symbol'
  assert not any(t in ('(',')') and box[0]>520 and box[1]<40 for t,box,z in traces),'no exception bracket'
  return {'form1':stamp,'view_segments':counts,'analytic_arc_max_errors_paper_mm':errs,'hatch_pixels':hatchink,'section_and_aux_label_height_mm':7,'general_ra':'3,2','addressed_table_cells':25,'technical_requirements_physical_boxes_mm':tt_boxes,'aux_centerline_intervals_mm':axis,'aa_axis_end_mm':aa_axis[-1][1]}
def main(heavy=False):
 s,a,v=check_model(ROOT/'SPURV-0186.step');b=check_pdf(ROOT/'SPURV-0186.pdf',s,v)
 report={'status':'pass','step':sha(ROOT/'SPURV-0186.step'),'pdf':sha(ROOT/'SPURV-0186.pdf'),'requirements':sha(ROOT/'requirements.json'),'cad':a,'pdf_proof':b,'manufacturing_release_allowed':False,'complete_normative_review':False}
 if heavy:
  neg={}
  with tempfile.TemporaryDirectory() as td:
   td=Path(td);repeat=td/'repeat.pdf';render(ROOT/'SPURV-0186.step',repeat);assert sha(repeat)==report['pdf'];report['repeat_pdf_exact']=True
   for k in ('length','radius','boss_d','bore','cb','boss_height','base_t','groove_inner','groove_outer','cbdepth','gdepth','h1x','h1d','h2y','h2d','h3x','h3d','sx','sy','slot','swap_holes','slot_tag','swap_groove','boss_x','ga','small_A','wrong_B','omit_hatch','rough_value','rough_scale','tt_old','axis_old','tt_missing','bore_axis_restore','bore_axis_excess'):
    q=td/(k+'.pdf');render(ROOT/'SPURV-0186.step',q,k)
    try:check_pdf(q,s,v)
    except AssertionError as e:neg['PDF:'+k]=str(e)
    else:raise AssertionError(('accepted wrong PDF',k))
   for k in ('base_half_straight','base_end_radius','base_thickness','boss_x','boss_y','boss_radius','boss_height','bore_radius','bore_counterbore_radius','bore_counterbore_depth','groove_r_inner','groove_r_outer','groove_start_angle','groove_sweep','groove_depth','slot_x','slot_y','slot_length','slot_width','hole1_x','hole1_y','hole1_diameter','hole2_x','hole2_y','hole2_diameter','hole3_x','hole3_y','hole3_diameter'):
    q=td/(k+'.step');model(q,k)
    try:check_model(q)
    except AssertionError as e:neg['STEP:'+k]=str(e)
    else:raise AssertionError(('accepted wrong STEP',k))
  report['negative_cases']=neg;assert len(neg)==63
 print(json.dumps(report,ensure_ascii=False,indent=2,default=str))
if __name__=='__main__':main('--heavy' in sys.argv)
