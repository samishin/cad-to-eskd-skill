from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,G,A,B,C,D,E,polar,loc,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross
from pdf_label_font_ratio import heights
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def volume(s):p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);return p.Mass(),er
GROUPS=[(0,4,16,.6),(180,4,16,.6),(105,7,18,1),(250,5,17,.8)]
def theoretical():
 disk=lambda h:h*math.sqrt(144-h*h)+144*math.asin(h/12)
 removed=sum(w*d-disk(w/2)-2*(1-math.pi/4)*r*r for a,w,d,r in GROUPS)
 return math.pi*(28**2*8+23**2*31+(23**2+23*22+22**2)/3-18.5**2*5-12**2*35)-removed*35
def check_model(path):
 assert sha(ROOT/'requirements.json')=='8f95c44f4651946f012c21193dfd1f24b8cbd197da7677e3c1a1a64e4727c463' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid'
 main=[];root=[];bores=[];cones=[];planes=[];vertical=[]
 for f in s.Faces():
  g=f.geomType();b=f.BoundingBox();q=f._geomAdaptor()
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();assert abs(a.Direction().Z())>.999999,'cylinder direction'
   r,x,y,z0,z1,ar=c.Radius(),a.Location().X(),a.Location().Y(),b.zmin,b.zmax,f.Area()
   if math.hypot(x,y)<1e-6:
    if abs(r-12)<1e-6:bores.append((r,z0,z1,ar))
    else:main.append((r,z0,z1,ar))
   else:root.append((r,x,y,z0,z1,ar))
  elif g=='CONE':
   c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord(),b.zmin,b.zmax))
  else:
   assert g=='PLANE',g
   if b.zmax-b.zmin>1e-6:vertical.append(([v.Center().toTuple() for v in f.Vertices()],f.Area()))
   else:planes.append((b.zmin,f.Area()))
 ex=[(28,0,8,2*math.pi*28*8),(23,8,39,2*math.pi*23*31),(18.5,0,5,2*math.pi*18.5*5)]
 assert len(main)==3 and all(any(eq(a,e) for a in main) for e in ex),'coaxial diameter/stage'
 assert len(cones)==1 and eq(cones[0],(45,0,0,62,39,40)),'actual outer chamfer'
 exp=[]
 for a,w,d,r in GROUPS:
  th=math.radians(a)
  for sg in (-1,1):
   x=(d-r)*math.cos(th)-sg*(w/2-r)*math.sin(th);y=(d-r)*math.sin(th)+sg*(w/2-r)*math.cos(th)
   exp.append((r,x,y,5,40,math.pi/2*r*35))
 assert len(root)==8 and all(any(eq(a,e) for a in root) for e in exp),'rounded root centres/radii/phase/height'
 # Exactly 4 remaining bore arcs, total arc length derived independently.
 expectarea=12*35*(2*math.pi-sum(2*math.asin(w/24) for a,w,d,r in GROUPS))
 assert len(bores)==4 and all(eq(q[:3],(12,5,40)) for q in bores) and abs(sum(q[3] for q in bores)-expectarea)<1e-4,'circular bore interruptions'
 # Every side wall and floor verified in its own local angular frame.
 verified=[]
 for a,w,d,r in GROUPS:
  theta=math.radians(a);co,si=math.cos(theta),math.sin(theta);h=w/2;start=math.sqrt(144-h*h);exp=[(start,d-r,-h,-h,5,40,(d-r-start)*35),(start,d-r,h,h,5,40,(d-r-start)*35),(d,d,-h+r,h-r,5,40,(w-2*r)*35)]
  for expected in exp:
   hits=[]
   for vv,area in vertical:
    q=[(co*x+si*y,-si*x+co*y,z) for x,y,z in vv]
    ext=tuple(v for k in range(3) for v in (min(p[k] for p in q),max(p[k] for p in q)))+(area,)
    if eq(ext,expected):hits.append(ext)
   assert len(hits)==1,('addressed slot wall/floor',a,expected,hits);verified.append((a,hits[0]))
 assert len(vertical)==12
 # Independent probes inside groove, beyond actual flat, beyond side, and within counterbore.
 def inside(a,r,t,z):
  th=math.radians(a);return s.isInside(cq.Vector(r*math.cos(th)-t*math.sin(th),r*math.sin(th)+t*math.cos(th),z),1e-7)
 for a,w,d,r in GROUPS:
  for z in (5.1,20,39.9):
   assert not inside(a,d-.1,0,z) and inside(a,d+.1,0,z),'root depth'
   assert not inside(a,13,w/2-.1,z) and inside(a,13,w/2+.1,z),'slot width'
  assert not inside(a,18.3,0,4.9) and inside(a,18.7,0,4.9),'counterbore'
 assert sorted(round(z,5) for z,ar in planes)==[0,5,8,40],'actual planes'
 v,err=volume(s);assert abs(v-theoretical())<1e-4 and abs(s.Volume()-theoretical())<1e-4,('independent volume',v,s.Volume(),theoretical())
 f,g,a,b,c,d=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b,c,d)];assert loops==[2,2,2,2] and [len(q['full']['sharp']) for q in (a,b,c,d)]==[43,26,44,38]
 return s,{'faces':len(s.Faces()),'coaxial_cylinders':main,'rounded_corner_cylinders':root,'bore_arc_faces':bores,'slot_wall_local_frames':verified,'outer_chamfer':cones,'volume_mm3':v,'formula_mm3':theoretical(),'occt_error':err,'cadquery_default_volume_mm3':s.Volume(),'section_loops':loops,'full_HLR_edges':[43,26,44,38]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 from pdf_roughness_witness import check_general_finish
 check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
  ms=[('⌀56±0,1',50,50),('⌀46±0,1',159.5,43),('⌀37±0,1',294,45),('⌀24±0,05',448.5,74),('1',143,79),('1',45,105),('3',61.5,135),('2',365.5,46),('105°*',108,79),('250°*',383,109),('+X',118,86),('7±0,1',569,95),('2 скр. R1±0,1',568,54),('40±0,1',26,212),('8±0,1',161,244),('Гл. 5±0,1',159.5,261),('1±0,1×45°',170,175),('1',144,194),('2',297.5,194),('3',445.5,194),('Ra 3,2',306,263),('* Размеры для справок.',43,349),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.5)
  for t,x,y in [('А',34,107),('А',156,107),('В',122,151),('В',90.8,33),('Г',104.6,34),('Г',62.8,148),('Е',242,23),('Е',183,237),('Б-Б',395,23),('Д',110,63),('Д (5:1)',535,46),('А-А',95,162),('В-В',245,162),('Г-Г',395,162),('Б',32,200),('Б',158,200)]:mark(t,x,y,5.81 if t in ('Д','Д (5:1)') else 7)
  for tr in p.get_texttrace():
   t=''.join(chr(c[0]) for c in tr['chars'])
   if t in ('Д','Д (5:1)'):
    h=heights(p,tr,'letters',{});assert h is not None and 6.95<=h<=7.05,('actual Д full outline height',h)
  rows=[('Паз','Углы±1°','b±0,1','L±0,1','R±0,1','Кол.'),('1','0; 180°','4','16','0,6','2'),('2','105°','см. Д','18','см. Д','1'),('3','250°','5','17','0,8','1')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[41,89,142.5,186.5,230,283.5][i],309+10*j,3.3)
  for t,y in [('1. Пазы сквозные от верхнего торца до расточки.',313),('2. Углы от +X против часовой стрелки (верхний вид).',319),('3. L — расстояние от оси до плоского дна паза.',325),('4. R — два скругления корня каждого паза.',331),('5. Ra 1,6 — цилиндрические стенки отверстия.',337),('6. Ra 3,2 — поверхности пазов и расточки.',343),('7. Неуказанные ±0,2 мм, углы ±1°.',349),('8. Учебный нестандартный профиль. Не для производства.',355)]:mark(t,435,y,3.1)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  thick=[];thin=[];general=[];cent=[];arrows=[];paths=p.get_drawings()
  for z in paths:
   wd=(z.get('width') or 0)/U
   if z['type']=='f' and z.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in z['items'] if o[0]=='l' for q in o[1:]])
   for it in z['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
    if .195<=wd<=.205:cent.append(q)
    if .325<=wd<=.34:general.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  for a,b in [((520.25,16),(524,22)),((524,22),(530.75,10.3)),((530.75,10.3),(560,10.3))]:assert exact(a,b,general),'general roughness 1.5x vector sign'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  vds=[(572,77.5,112.5),(29,172,252),(164,236,252)]
  for x,a,b in vds:
   assert exact((x,a),(x,b),thin),('dimension',x,a,b);arrow((x,a),(0,-1));arrow((x,b),(0,1))
  for ang in (0,105,250):
   a=math.radians(ang);u=(math.cos(a),-math.sin(a));dr=(-math.sin(a),-math.cos(a))
   for sg in (-1,1):
    q=(95+sg*61*u[0],95+sg*61*u[1]);arrow(q,dr)
    assert exact((q[0]-3*u[0],q[1]-3*u[1]),(q[0]+3*u[0],q[1]+3*u[1]),thick),'section trace'
  for x in (32,158):arrow((x,212),(0,1))
  arrow((181,245),(0,-1));arrow((124,95),(1,0))
  leads=[(F(polar(28,135)),(35,52)),(F(polar(23,45)),(143,46)),(G(polar(18.5,45)),(278,48)),(B(polar(12,40)),(432,76)),(F(polar(16,0)),(137,82)),(F(polar(16,180)),(51,108)),(F(polar(17,250)),(70,137)),(B(polar(18,105)),(373,49)),
   (E(loc(17+1/math.sqrt(2),2.5+1/math.sqrt(2),105)),(552,57)),(A((17.2,5)),(142,263)),(A((22.5,39.5)),(153,177)),(A((16,23)),(137,196)),(C((18,23)),(289,196)),(D((17,23)),(437,196)),(C((18.5,2.5)),(295,267))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  # Independently validate angle arc endpoints and monotonically increasing sweep across all cubic segments.
  for cx,r,ang in [(95,14,105),(395,16,250)]:
   aa=math.radians(ang);st=(cx+r,95);en=(cx+r*math.cos(aa),95-r*math.sin(aa));found=[]
   for z in paths:
    if abs((z.get('width') or 0)/U-.22)>.025:continue
    cs=[i for i in z['items'] if i[0]=='c']
    if not cs:continue
    f=lambda p:(p.x/U,p.y/U)
    if math.dist(f(cs[0][1]),st)>.08 or math.dist(f(cs[-1][4]),en)>.08:continue
    angles=[]
    for i in cs:
     for pt in (i[1],i[4]):
      x,y=f(pt);assert abs(math.hypot(x-cx,y-95)-r)<.08
      th=math.degrees(math.atan2(95-y,x-cx))%360;angles.append(0 if abs(th-360)<.1 else th)
    assert all(angles[i+1]>=angles[i]-.1 for i in range(len(angles)-1)) and abs(angles[-1]-ang)<.1
    found.append(z)
   assert len(found)==1,('angle arc',ang)
   arrow(st,(0,1));arrow(en,(-math.sin(aa),-math.cos(aa)))
  for x in (24,58,120,165,208,252,315):assert exact((x,302),(x,342),thin)
  for y in (302,312,322,332,342):assert exact((24,y),(315,y),thin)
  # Centreline dash pattern: independent stroke lengths and gaps at the three transverse views.
  for cx in (95,242,395):
   for axis in (0,1):
    intervals=[]
    for a,b in cent:
     if abs(a[1-axis]-(95 if axis==0 else cx))<.035 and abs(b[1-axis]-(95 if axis==0 else cx))<.035:
      lo,hi=sorted((a[axis],b[axis]));c0=cx if axis==0 else 95
      if c0-62-.05<=lo<hi<=c0+62+.05:intervals.append((lo,hi))
    intervals.sort();assert len(intervals)>6 and any(abs(hi-lo-1.2)<.05 for lo,hi in intervals) and any(hi-lo>6 for lo,hi in intervals),'centreline short/long strokes'
    assert all(abs(intervals[i+1][0]-intervals[i][1]-1.5)<.055 for i in range(len(intervals)-1)),('centreline phase',cx,axis)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,g,a,b,c,d=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(g,G),(a['full'],A),(c['full'],C),(d['full'],D)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B),(c,C),(d,D)]]+[samples(f['sharp']+f['silhouette'],E)];allpts[-1]=[v for v in allpts[-1] if math.dist(v,(535,95))<31]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q):
   i,j=[math.floor(k/5) for k in q]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,q in enumerate(allpts):assert q and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in q),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for q in allpts:assert sum(map(ink,q))/len(q)>.97,'raster contour'
  # Exact analytic root detail samples independent of HLR tessellation.
  for sg in (-1,1):
   for i in range(9):
    th=math.pi/2*i/8;v=E(loc(17+math.cos(th),sg*(2.5+math.sin(th)),105))
    assert any(dist(v,a,b)<.08 for a,b in candidate(v)) and ink(v,2),('root detail raster/vector anchor',v)
  def frac(x,y):return sum(ink((x+i*.3,y+j*.3),0) for i in range(10) for j in range(10))/100
  for x,y in [(52,200),(133,200),(202,200),(283,200),(352,200),(433,200),(357,80),(429,107)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(101,202),(91,244),(233,202),(401,202),(391,88),(405,104)]:assert frac(x,y)<.065,('void hatched',x,y)
  crosses=[check_cross(p,pt) for pt in ((95,95),(242,95),(395,95))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'linear_dims':len(vds),'leader_addresses':len(leads),'true_angle_arcs':2,'root_detail_analytic_anchors':18,'table_cells':24,'section_cap_mm':7,'dimension_cap_mm':3.5,'centre_crosses':3,'centreline_patterns':6,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0143.step';pdf=ROOT/'SPURV-0143.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  labels=['flange_r','flange_h','body_r','height','chamfer','bore','counterbore','cb_depth']
  labels += [f'group{i}_{j}' for i in (1,2,3) for j in ('width','flat_radial_distance','corner_R','angle1')]+['group1_angle2','missing_group1','missing_group2','missing_group3','missing_A_second','swap_B_C']
  for label in labels:
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['cadquery_default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('flange','body','counterbore','bore','swap_labels','angle','angle2','angle_arc_only','slot2_width','slot2_R','small_label','large_D','height','flange_h','cb_depth','chamfer','cb_ra','table_address','table_phase','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  rt=E(loc(17+1/math.sqrt(2),2.5+1/math.sqrt(2),105))
  for label,box in [('masked_table',(226,316,234,322)),('fake_org',None),('fake_divider',None),('masked_root',(rt[0]-2,rt[1]-2,rt[0]+2,rt[1]+2))]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
