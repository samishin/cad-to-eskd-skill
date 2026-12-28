from pathlib import Path
import math,json,hashlib,tempfile,sys
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,V,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='6f165484a0183939abdb429ca7e6aedab9a199a0915e6e38a7c7cf0ff2029ec9' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-50,50,-35,35,0,28)),'actual tray extents'
 corners=[];torus=[];bends=[];holes=[];planes=[]
 for f in s.Faces():
  a=f._geomAdaptor()
  if f.geomType()=='TORUS':
   c=a.Torus();ax=c.Axis();p=ax.Location();n=ax.Direction();u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped)
   assert abs(n.Z())>.999999,'actual toroidal axis'
   torus.append((c.MajorRadius(),c.MinorRadius(),p.X(),p.Y(),p.Z(),math.degrees(u1-u0),math.degrees(v1-v0),f.Area()))
  elif f.geomType()=='CYLINDER':
   c=a.Cylinder();ax=c.Axis();p=ax.Location();n=ax.Direction();u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped);r=c.Radius();bb=f.BoundingBox()
   if r>7:
    assert abs(n.Z())>.999999;corners.append((r,p.X(),p.Y(),math.degrees(u1-u0),bb.zmin,bb.zmax,f.Area()))
   elif math.degrees(u1-u0)<100:
    axis='X' if abs(n.X())>.999999 else 'Y';assert abs(n.X())>.999999 or abs(n.Y())>.999999
    bends.append((r,axis,p.Y() if axis=='X' else p.X(),p.Z(),math.degrees(u1-u0),abs(v1-v0),f.Area()))
   else:
    axis='Z' if abs(n.Z())>.999999 else 'Y';assert abs(n.Z())>.999999 or abs(n.Y())>.999999
    holes.append((r,axis,p.X(),p.Y() if axis=='Z' else p.Z(),bb.zmin if axis=='Z' else bb.ymin,bb.zmax if axis=='Z' else bb.ymax,f.Area()))
  else:
   assert f.geomType()=='PLANE',('unexpected face',f.geomType())
   bb=f.BoundingBox();planes.append((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax,f.Area(),f.Center().toTuple()))
 assert len(torus)==8 and all(any(eq(a,e,1e-4) for a in torus) for e in [(6,k,x,y,6,90,90,math.pi/2*k*(6*math.pi/2+k)) for k in (4,6) for x in (-38,38) for y in (-23,23)]),'eight true concentric quarter toroidal blend patches'
 assert len(corners)==8 and all(any(eq(a,e) for a in corners) for e in [(r,x,y,90,6,28,math.pi/2*r*22) for r in (10,12) for x in (-38,38) for y in (-23,23)]),'eight true cylindrical rounded vertical corners'
 assert len(bends)==8 and all(any(a[1]==axis and eq((a[0],*a[2:]),(r,coord,6,90,L,math.pi/2*r*L)) for a in bends) for r in (4,6) for axis,coord,L in [('X',-29,76),('X',29,76),('Y',-44,46),('Y',44,46)]),'eight true cylindrical straight bottom bend patches'
 assert len(holes)==3 and all(any(a[1]==axis and eq((a[0],*a[2:]),(r,x,z,lo,hi,2*math.pi*r*(hi-lo))) for a in holes) for r,axis,x,z,lo,hi in [(3,'Z',-22,-10,0,2),(4,'Z',18,9,0,2),(3,'Y',22,17,-35,-33)]),'true through holes normal to respective faces'
 for x in (-15,-3):assert any(eq(p[:6],(x,x,33,35,20,28)) and abs(p[6]-16)<1e-5 for p in planes),'true notch sides'
 assert any(eq(p[:6],(-15,-3,33,35,20,20)) and abs(p[6]-24)<1e-5 for p in planes),'true notch floor'
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 # Four corners, three azimuth stations, three meridional stations; actual offset thickness.
 for sx in (-1,1):
  for sy in (-1,1):
   for t in (15,45,75):
    a=math.radians(t)
    for phi in (15,45,75):
     b=math.radians(phi)
     def P(k):r=6+k*math.cos(b);return (sx*(38+r*math.cos(a)),sy*(23+r*math.sin(a)),6-k*math.sin(b))
     assert ins(*P(5)) and not ins(*P(3.95)) and not ins(*P(6.05)),'true constant corner torus gauge'
    def p(r):return (sx*(38+r*math.cos(a)),sy*(23+r*math.sin(a)),12)
    assert ins(*p(11)) and not ins(*p(9.95)) and not ins(*p(12.05)),'vertical cylindrical corner gauge'
 for dr in (-1,1):
  for t in (-15,0,15):
   for phi in (15,45,75):
    a=math.radians(phi)
    def p(k):return (dr*(44+k*math.cos(a)),t,6-k*math.sin(a))
    def q(k):return (t,dr*(29+k*math.cos(a)),6-k*math.sin(a))
    assert ins(*p(5)) and not ins(*p(3.95)) and not ins(*p(6.05))
    assert ins(*q(5)) and not ins(*q(3.95)) and not ins(*q(6.05)),'straight bend gauge'
 for x in (-30,0,30):
  for y in (-18,0,18):assert ins(x,y,1) and not ins(x,y,-.05) and not ins(x,y,2.05),'flat bottom gauge'
 assert not ins(-9,34,25) and ins(-9,34,19.95) and ins(-15.05,34,25) and ins(-2.95,34,25),'open notch true extents'
 for x,y,r in ((-22,-10,3),(18,9,4)):assert not ins(x,y,1) and ins(x+r+.05,y,1)
 assert not ins(22,-34,17) and ins(22,-34,20.05),'side wall hole'
 def vol(l,w,h,r,b):
  AA=l*w-(4-math.pi)*r*r;PP=2*(l+w-4*r)+2*math.pi*r
  return AA*h-PP*b*b*(1-math.pi/4)+math.pi*b**3*(5/3-math.pi/2)
 expected=vol(100,70,28,12,6)-vol(96,66,26,10,4)-12*2*8-2*math.pi*(3**2+4**2+3**2)
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);v0=p.Mass()
 assert abs(v0-expected)<.001 and abs(s.Volume()-expected)<.001,('analytic offset volume',v0,expected)
 v=views(s);loops=[len(closed_loops(v[k]['section'])) for k in (2,3)];assert loops==[1,2]
 return s,{'faces':len(s.Faces()),'torus_surfaces':torus,'vertical_corner_cylinders':corners,'bottom_cylindrical_blends':len(bends),'through_holes':holes,'volume_mm3':v0,'theoretical_mm3':expected,'section_loops':loops,'toroidal_gauge_stations':36,'corner_gauge_stations':12,'straight_blend_stations':36,'flat_bottom_gauge_stations':9},v
def check_pdf(path,s,geo):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0191',name='Чашка прямоугольная',scale='2:1',material=None,revision='01')
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x=None,y=None,h=None):
   v=[(b,z) for q,b,z in traces if q==t and (x is None or b[0]-.25<=x<=b[2]+.25) and (y is None or b[1]-.25<=y<=b[3]+.25)]
   assert len(v)==1,('addressed text',t,x,y,v)
   b,z=v[0]
   if h is not None:assert abs(z-h)<.02,('font height',t,z,h)
   assert any(k<140 for k in p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in b]),colorspace=fitz.csGRAY,alpha=False).samples)
   return z,b
  for t,x,y in [('28±0,2',31,82),('100±0,2',150,317),('70±0,2',31,236),('R12±0,1',277.5,145),('12±0,1',132,144),('8±0,1',527,62),('R4±0,1',406,87),('2±0,1',350,72),('Ra 3,2',552,20)]:mark(t,x,y,3.5)
  for t,x,y in [('А-А',440,33),('Б-Б',440,150),('В',484,262),('В',276,172),('А',156,156),('А',116,311),('Б',43,265),('Б',257,265)]:
   h,b=mark(t,x,y,7);gs=[font['glyf'][font.getBestCmap()[ord(c)]] for c in t];actual=max(v.yMax for v in gs)/font['head'].unitsPerEm/CAP*h;assert 6.85<actual<7.15,('physical label glyph',t,actual)
  mark('(1:1)',492,262,3.5)
  rows=[('Поз.','X±0,1','Y/Z±0,1','Диаметр','Поверхн.'),('1','-22','-10','⌀6±0,1','Дно'),('2','18','9','⌀8±0,1','Дно'),('3','22','17','⌀6±0,1','Стенка')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):mark(t,[44,86.5,141.5,210.5,278][j],344+10*i,3.2)
  for t,x,y in [('1',130,238),('2',210,227),('3',216.5,61)]:mark(t,x,y,3.5)
  TT=[(310,'1. О на виде сверху: начало X,Y; X вправо, Y вверх.'),(318,'2. Для 3: Z от наружной плоскости дна. Все отверстия сквозные.'),(326,'3. Вырез в стенке +Y: середина X-9±0,1 мм.'),(334,'4. R12: все наружные углы. R4: все внутренние гибы дна.'),(342,'5. Материал, вытяжка, развёртка и пружинение не назначены.'),(350,'6. Учебная геометрия, не для производства.')]
  ttboxes=[]
  for y,t in TT:
   _,b=mark(t,410.2,y-1,3);assert abs(b[0]-410)<.08 and b[2]<588 and b[1]>=305 and b[3]<360,'TT physical location above form1'
   ttboxes.append(b)
  lines=[];arrows=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='l':lines.append((tuple((v.x/U,v.y/U) for v in it[1:]),wd))
  index={}
  def bucket(q):return (math.floor(q[0]*10),math.floor(q[1]*10))
  for (x,y),z in lines:index.setdefault(bucket(x),[]).append((x,y,z));index.setdefault(bucket(y),[]).append((y,x,z))
  def exact(a,b,w):
   i,j=bucket(a);return any(abs(w-z)<.015 and math.dist(a,x)<.045 and math.dist(b,y)<.045 for di in (-1,0,1) for dj in (-1,0,1) for x,y,z in index.get((i+di,j+dj),()))
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(v,z)<.06 for z in pts) for v in exp) for pts in arrows),('physical arrow',t,d)
  for y in (157,312):arrow((132,y),(-1,0))
  for x in (43,257):arrow((x,256),(0,-1))
  arrow((265,193),(0,1));arrow((370,76),(1,0));arrow((374,76),(-1,0))
  for i,(x,y,rr) in enumerate(((-22,-10,3),(18,9,4)),1):
   h=T((x,y));tip=T((x+rr,y));b=(h[0]+14,h[1]+13 if i==2 else h[1]-14)
   assert exact(b,tip,.22);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
  tip=F((25,17));assert exact(tip,(207,64),.22);arrow(tip,(tip[0]-207,tip[1]-64))
  counts={}
  for name,k,fn in [('front',0,F),('top',1,T),('A',2,A),('B',3,B),('rear_aux',4,V)]:
   gg=geo[k]['full'] if k in (2,3) else geo[k];n=0
   for line in gg['sharp']+gg['silhouette']:
    for a,b in zip(line,line[1:]):
     assert exact(fn(a),fn(b),.6),('missing projected contour',name,a,b);n+=1
   counts[name]=n
   if k in (2,3):
    for loop in closed_loops(geo[k]['section']):
     for a,b in zip(loop,loop[1:]):assert exact(fn(a),fn(b),.6),'section intersection boundary'
  # Independent analytic plan corner arcs and true section meridian circles.
  segs=np.array([p for p,z in lines if abs(z-.6)<.01]);aa=segs[:,0,:];bb=segs[:,1,:];vv=bb-aa;dd=np.sum(vv*vv,axis=1)
  def dist(q):
   t=np.clip(np.sum((q-aa)*vv,axis=1)/np.maximum(dd,1e-20),0,1);return float(np.min(np.linalg.norm(aa+t[:,None]*vv-q,axis=1)))
  errs=[]
  for x,y,r,start,end in [(226,190,24,0,90),(74,190,24,90,180),(74,282,24,180,270),(226,282,24,270,360),(226,190,20,0,90),(74,190,20,90,180),(74,282,20,180,270),(226,282,20,270,360),(382,98,12,180,270),(382,98,8,180,270),(498,98,12,270,360),(498,98,8,270,360)]:
   e=max(dist(np.array([x+r*math.cos(math.radians(a)),y-r*math.sin(math.radians(a))])) for a in range(start,end+1,5));assert e<.02,('analytic arc vs actual paper contour',e,x,y,r);errs.append(e)
  hatchink=[]
  for r in [(405,106.7,422,108.8),(404,224.7,421,226.9)]:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[x*U for x in r]),colorspace=fitz.csGRAY,alpha=False);hatchink.append(sum(i<120 for i in pix.samples))
  assert min(hatchink)>50,('actual hatch absent',hatchink)
  for r in [(430,85,442,90),(394,224.7,397,226.8),(507,57,509,68)]:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[x*U for x in r]),colorspace=fitz.csGRAY,alpha=False);assert sum(i<120 for i in pix.samples)<10,('hatch in void',r)
  h=(540,26);a=(540-5.25/math.sqrt(3),26-5.25);b=(540+10.5/math.sqrt(3),15.5);c=(582,15.5)
  assert exact(a,h,.45) and exact(h,b,.45) and exact(b,c,.45),'general Ra physical symbol'
  assert not any(t in ('(',')') and box[0]>520 and box[1]<40 for t,box,z in traces),'no exception bracket'
  return {'form1':stamp,'view_segments':counts,'analytic_arc_max_errors_paper_mm':errs,'hatch_pixels':hatchink,'section_and_aux_label_height_mm':7,'general_ra':'3,2','addressed_table_cells':20,'technical_requirements_physical_boxes_mm':ttboxes}
def main(heavy=False):
 s,a,v=check_model(ROOT/'SPURV-0191.step');b=check_pdf(ROOT/'SPURV-0191.pdf',s,v)
 report={'status':'pass','step':sha(ROOT/'SPURV-0191.step'),'pdf':sha(ROOT/'SPURV-0191.pdf'),'requirements':sha(ROOT/'requirements.json'),'cad':a,'pdf_proof':b,'manufacturing_release_allowed':False,'complete_normative_review':False}
 if heavy:
  neg={}
  with tempfile.TemporaryDirectory() as td:
   td=Path(td);repeat=td/'repeat.pdf';render(ROOT/'SPURV-0191.step',repeat);assert sha(repeat)==report['pdf'];report['repeat_pdf_exact']=True
   for k in ('height','length','width','corner','notch_width','notch_depth','bottom_r','gauge','h1x','h1y','h1d','h2x','h2y','h2d','h3x','h3z','h3d','swap_holes','side_tag','notch_x','small_A','wrong_B','omit_hatch','rough_value','rough_scale'):
    q=td/(k+'.pdf');render(ROOT/'SPURV-0191.step',q,k)
    try:check_pdf(q,s,v)
    except AssertionError as e:neg['PDF:'+k]=str(e)
    else:raise AssertionError(('accepted wrong PDF',k))
   for k in ('length','width','height','thickness','outer_corner_radius','inner_bottom_radius','notch_x','notch_width','notch_depth','side_hole_x','side_hole_z','side_hole_diameter','bottom1_x','bottom1_y','bottom1_diameter','bottom2_x','bottom2_y','bottom2_diameter'):
    q=td/(k+'.step');model(q,k)
    try:check_model(q)
    except AssertionError as e:neg['STEP:'+k]=str(e)
    else:raise AssertionError(('accepted wrong STEP',k))
  report['negative_cases']=neg;assert len(neg)==43
 print(json.dumps(report,ensure_ascii=False,indent=2,default=str))
if __name__=='__main__':main('--heavy' in sys.argv)
