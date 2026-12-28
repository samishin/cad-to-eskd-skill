from pathlib import Path
import math,json,hashlib,tempfile,re
import cadquery as cq,fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,front,top,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def polar(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='6b39ae53c9fb54ac3a20cc7efe9c78f7b96b9566b2c5aa54d006b4bd8e7b2a66' and R['manufacturing_release_allowed'] is False,'requirements revision or release flag'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 cyl=[];cones=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  elif g=='CYLINDER':
   c=q.Cylinder();r=c.Radius();v=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'unexpected axis';cyl.append((r,v.X(),v.Y(),b.zmin,b.zmax,f.Area()))
  elif g=='CONE':c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord(),b.zmin,b.zmax))
  else:raise AssertionError('unexpected surface')
 ex=[(55,0,0,0,12,55*12*(2*math.pi-2*math.acos(48/55))),(10,0,0,1,11,2*math.pi*10*10),(3.5,-30,20,0,8,2*math.pi*3.5*8),(6,-30,20,8,12,2*math.pi*6*4),(4.5,24,-28,0,7,2*math.pi*4.5*7),(7,24,-28,7,12,2*math.pi*7*5)]
 for r,w,a,span in [(28,6,20,80),(40,8,195,60)]:
  for rr in (r-w/2,r+w/2):ex.append((rr,0,0,0,12,rr*math.radians(span)*12))
  for aa in (a,a+span):x,y=polar(r,aa);ex.append((w/2,x,y,0,12,math.pi*w/2*12))
 assert len(cyl)==len(ex) and all(any(eq(a,b) for a in cyl) for b in ex),'cylinder radius, cap address or actual arc sweep/area'
 ce=[(45,0,0,11,0,1),(45,0,0,1,11,12)];assert len(cones)==2 and all(any(eq(a,b) for a in cones) for b in ce),'entry chamfer size or address'
 y=math.sqrt(55**2-48**2);pl=[(-55,48,-55,55,0,0),(-55,48,-55,55,12,12),(48,48,-y,y,0,12),(-36,-24,14,26,8,8),(17,31,-35,-21,7,7)]
 assert len(planes)==len(pl) and all(any(eq(a,b) for a in planes) for b in pl),'flat, shoulder plane or extent mismatch'
 cap=55**2*math.acos(48/55)-48*y;area=math.pi*55**2-cap;sa=[28*math.radians(80)*6+math.pi*3**2,40*math.radians(60)*8+math.pi*4**2];expected=(area-sum(sa))*12-math.pi*(10**2*12+3.5**2*8+6**2*4+4.5**2*7+7**2*5)-2*math.pi*((10**2+10*11+11**2)/3-10**2)
 assert abs(s.Volume()-expected)<1e-4,'volume from independently integrated curved slots'
 void=[(0,0,6),(*polar(28,60),6),(*polar(40,225),6),(-30,20,4),(-25,20,10),(24,-28,4),(30,-28,10),(49,0,6)];mat=[(*polar(28,10),6),(*polar(28,110),6),(*polar(40,185),6),(*polar(40,265),6),(-25,20,4),(30,-28,4),(47,0,6)]
 assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a,b,c=views(s)[2:];assert [len(closed_loops(q['section'])) for q in (a,b,c)]==[3,3,4] and [len(q['full']['sharp']) for q in (a,b,c)]==[21,26,28],'section loops/visible edges'
 return s,{'faces':len(s.Faces()),'arc_slot_and_bore_cylinders':cyl,'chamfer_cones':cones,'true_arc_slot_areas_mm2':sa,'outline_area_mm2':area,'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':[3,3,4],'full_visible_edges':[21,26,28]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((540,400,588,414))=='','graph9 blank'
  def visible(box):
   words=p.get_text('words',clip=fitz.Rect(*[q*U for q in box]));assert words
   for w in words:
    pp=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*w[:4]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pp.samples),'visible marking'
  def checktext(box,v):assert v==txt(box),('text address',box,txt(box),v);visible(box)
  for box,v in [((21,67,29,79),'12±0,1'),((188,97,207,104),'⌀110±0,2'),((186,343,200,350),'48±0,1'),((181,219,195,227),'20°±1°'),((157,194,171,201),'80°±1°'),((88,233,101,241),'15°±1°'),((93,271,107,279),'60°±1°'),((231,140,235,147),'1'),((49,315,54,322),'2'),((45,157,49,164),'3'),((241,301,246,308),'4'),((540,108,557,115),'⌀14±0,1'),((541,160,556,167),'⌀9±0,1'),((568,130,576,142),'5±0,1'),((508,232,522,239),'⌀20H7'),((505,187,529,194),'2×1±0,1×45°'),((357,232,377,239),'Ra1,6'),((382,276,390,288),'4±0,1'),((497,265,513,272),'⌀12±0,1'),((497,306,512,313),'⌀7±0,1'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,65,123,181,306];ys=[360,368,376,384,392,400,408];rows=[('Паз','R±0,1','b±0,1','Форма'),('1','28','6','Полукруглыеконцы'),('2','40','8','Полукруглыеконцы'),('Отв.','X±0,1','Y±0,1','Размеры'),('3','-30','20','см.Г'),('4','24','-28','см.Б-Б')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,329,588,335.6),'1.R—радиусосипаза,b—ширинапоперёкоси.'),((404,336,588,341.6),'2.Xвправо,Yвверхотосицентральногоотверстия.'),((404,342,588,347.6),'3.Ra3,2—пазыиотверстия3и4.'),((404,348,588,353.6),'4.Неуказанные±0,2мм,углы±1°.Заусенцыудалить.'),((404,354,588,359.6),'5.Учебнаягеометрия.Недляпроизводства.')]:checktext(box,v)
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='12±0,1');scaps=[v for t,v in texts if t in ('А-А','Б-Б','В-В','А','Б','В','Г') and v>4.5];assert len(scaps)==11 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
  thick=[];thin=[];arrows=[];paths=p.get_drawings()
  for r in paths:
   w=(r.get('width') or 0)/U
   if r['type']=='f' and r.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in r['items'] if o[0]=='l' for q in o[1:]])
   for it in r['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:]);
    if .49<=w<=.62:thick.append(q)
    if .17<=w<=.32:thin.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
  dims=[((28,61),(28,85)),((145,349),(241,349)),((575,131),(575,141)),((389,274),(389,290))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for xx in (30,266):
   for yy in (190,286):arrow_at((xx,yy),(0,-1))
  rt=math.sqrt(3)/2
  for sg in (-1,1):arrow_at((145+sg*118*.5,230-sg*118*rt),(-rt,-.5))
  u=math.sqrt(2);leads=[(top((0,55)),(180,103)),(top(polar(31,60)),(220,146)),(top(polar(44,225)),(65,321)),(top((-30-6/u,20+6/u)),(57,163)),(top((24+7/u,-28-7/u)),(230,307)),(B((31,10)),(531,114)),(B((28.5,3)),(531,166)),(C((10,6)),(495,238)),(C((10.5,11.5)),(496,193)),(C((-10,6)),(379,239)),(D((-24,10)),(484,271)),(D((-26.5,4)),(484,312))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  center=(145,230)
  def arc_check(radius,start,end):
   a,b=map(math.radians,(start,end));direction=1 if end>start else -1;startp=(center[0]+radius*math.cos(a),center[1]+radius*math.sin(a));endp=(center[0]+radius*math.cos(b),center[1]+radius*math.sin(b));arcp=[]
   for dr in paths:
    if abs((dr.get('width') or 0)/U-.22)>.025:continue
    cs=[it for it in dr['items'] if it[0]=='c']
    if not cs:continue
    q=lambda p:(p.x/U,p.y/U)
    if math.dist(q(cs[0][1]),startp)>.07 or math.dist(q(cs[-1][4]),endp)>.07:continue
    for it in cs:
     p0,p1,p2,p3=[q(v) for v in it[1:]]
     for i in range(11):
      t=i/10;v=[(1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)];assert abs(math.dist(v,center)-radius)<.04,'angular dimension curve radius'
    arcp.append(dr)
   assert len(arcp)==1,('true angular dimension path',radius,start,end)
   for angle,sg in ((a,-direction),(b,direction)):
    tip=(center[0]+radius*math.cos(angle),center[1]+radius*math.sin(angle));arrow_at(tip,(-sg*math.sin(angle),sg*math.cos(angle)))
  for rr,st,en in [(36,0,-20),(30,-20,-100),(43,180,165),(55,165,105)]:arc_check(rr,st,en)
  # Independently validate curved chain-line radii, phase, endpoints and physical dash/gap lengths.
  chain=[]
  for rr,st,span in [(56,20,80),(80,195,60)]:
   intervals=[]
   for dr in paths:
    if abs((dr.get('width') or 0)/U-.2)>.015:continue
    cs=[it for it in dr['items'] if it[0]=='c']
    if not cs:continue
    p0,p1=(cs[0][1],cs[-1][4]);q=lambda p:(p.x/U,p.y/U);a,b=q(p0),q(p1)
    if abs(math.dist(a,center)-rr)>.05 or abs(math.dist(b,center)-rr)>.05:continue
    deg=lambda q:math.degrees(math.atan2(center[1]-q[1],q[0]-center[0]))%360
    x,y=deg(a),deg(b)
    if st-.1<=x<=st+span+.1 and st-.1<=y<=st+span+.1:intervals.append((x,y))
   iv=sorted(intervals);assert len(iv)>=7 and abs(iv[0][0]-st)<.1 and abs(iv[-1][1]-st-span)<.1,'curved centreline endpoints'
   lengths=[rr*math.radians(b-a) for a,b in iv];gaps=[rr*math.radians(iv[i+1][0]-iv[i][1]) for i in range(len(iv)-1)]
   assert all(abs(v-1.5)<.08 for v in gaps) and all(abs(v-1.2)<.08 for v in lengths[1::2]) and all(v>2.4 for v in lengths[::2]),'curved centreline dash phase';chain.append(len(iv))
  f,t,a,b,c=views(s);fs=[f,t,a['full'],b['full'],c['full'],a['full']]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B,C,D])];allpts[-1]=[q for q in allpts[-1] if math.dist(q,(435,290))<35]
  def grid(lines):
   cells={}
   for a,b in lines:
    for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
     for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
   return cells
  gr=grid(thick)
  def candidates(q,g):i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in g.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q,gr)) for q in points),('true projected edge missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  def frac(x,y,dx=3.,dy=3.):return sum(ink((x+i*dx/10,y+j*dy/10),0) for i in range(10) for j in range(10))/100
  for x,y in [(350,73),(405,143),(400,213),(405,306)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(372,65),(487,134),(428,210),(440,305)]:assert frac(x,y)<.055,('void hatched',x,y)
  crosses=[check_cross(p,top((0,0))),check_cross(p,top((-30,20))),check_cross(p,top((24,-28)))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(p) for p in allpts],'linear_dims':len(dims),'true_angle_dimensions':4,'curved_axis_strokes':chain,'leader_addresses':len(leads),'centre_crosses':3,'table_cells':24,'section_and_aux_cap_height_mm':scaps,'dim_cap_height_mm':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0123.step';pdf=ROOT/'SPURV-0123.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('outer_radius','thickness','flat_x','center_dia','center_chamfer','slot1_radius','slot1_width','slot1_start','slot1_span','slot2_radius','slot2_width','slot2_start','slot2_span','hole1_x','hole1_y','hole1_dia','hole1_counter_dia','hole1_counter_depth','hole2_x','hole2_y','hole2_dia','hole2_counter_dia','hole2_counter_depth'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('false_section','small_section','thickness','outer_dia','flat_position','slot1_start','slot1_span','slot2_start','slot2_span','swap_slots','swap_holes','reverse','hole2_counter','hole2_dia','hole2_depth','center_fit','center_chamfer','center_ra','detail_scale','hole1_depth','hole1_counter','hole1_dia','slot1_radius','slot1_width','slot2_radius','slot2_width','hole1_x','hole2_y','missing_slot_axis','wrong_angle_curve'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(126,378,163,383)),('fake_org',None),('fake_divider',None)]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(ss.Volume()-s.Volume())<1e-6 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
