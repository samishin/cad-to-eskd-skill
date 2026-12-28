from pathlib import Path
import math,json,hashlib,tempfile,re
import cadquery as cq,fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,front,top,A,B,C,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def geometry(path):
 assert sha(ROOT/'requirements.json')=='a0cd62dffb65303aa341e4a7c1219baef7b3a9e525cc1ae621d8b364566a65be','requirements revision'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 planes=[];cyl=[]
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  elif g=='CYLINDER':c=q.Cylinder();cyl.append((*c.Axis().Location().Coord()[:2],c.Radius(),abs(c.Axis().Direction().Z()),b.zmin,b.zmax))
  else:raise AssertionError('unexpected surface')
 ex=[(0,0,48,1,0,16),(0,0,40,1,16,21),(0,0,32,1,16,21),(-13,0,13,1,16,30),(-13,0,6,1,0,22),(-13,0,9,1,22,30),(20,8,5,1,0,16)]
 assert len(cyl)==len(ex) and all(any(eq(a,b) for a in cyl) for b in ex),'cylinder radius, address or depth'
 span=math.sqrt(48**2-42**2);pl=[(-48,42,-48,48,0,0),(-48,42,-48,48,16,16),(42,42,-span,span,0,16),(-40,40,-40,40,21,21),(-22,-4,-9,9,22,22),(-32,32,-32,32,16,16),(-26,0,-13,13,30,30)]
 assert len(planes)==len(pl) and all(any(eq(a,b) for a in planes) for b in pl),'flat, shoulder, plane extent'
 cap=48**2*math.acos(42/48)-42*span;expected=(math.pi*48**2-cap)*16+math.pi*(40**2-32**2)*5+math.pi*13**2*14-math.pi*(6**2*22+9**2*8+5**2*16)
 assert abs(s.Volume()-expected)<1e-4,'volume';void=[(-13,0,z) for z in (.1,16,21.9,22.1,29.9)]+[(-5,0,22.1),(20,8,.1),(20,8,15.9),(43,0,8),(33,0,21.1)];mat=[(-5,0,21.9),(-2,0,27),(35,0,20.9),(41,0,15.9),(20,2,8),(20,8,16.1)]
 # Last point above base inside free space; keep void explicitly instead.
 mat.pop();void.append((20,8,16.1));assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a,b=views(s)[2:];la,lb=len(closed_loops(a['section'])),len(closed_loops(b['section']));assert la==lb==2 and len(a['full']['sharp'])!=len(b['full']['sharp']),'section loops or full projection'
 return s,{'faces':len(s.Faces()),'planes':len(planes),'cylinders':cyl,'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':[la,lb],'full_visible_edges':[len(a['full']['sharp']),len(b['full']['sharp'])]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def pdfcheck(path,s):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((540,400,588,414))=='','graph9 blank'
  def checktext(box,v):
   assert v==txt(box),('text address',box,txt(box),v)
   pp=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in box]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pp.samples),'visible marking'
  for box,v in [((28,102,36,116),'16±0,1'),((248,88,256,102),'30±0,1'),((183,43,200,50),'⌀26±0,1'),((78,191,83,198),'1'),((221,193,225,200),'2'),((69,339,87,346),'⌀96±0,2'),((180,345,194,352),'42±0,1'),((426,31,435,38),'⌀80'),((427,46,443,53),'⌀64±0,1'),((541,82,549,94),'5±0,1'),((540,62,561,69),'Ra1,6'),((532,236,548,243),'⌀10±0,1'),((515,260,530,267),'⌀18±0,1'),((515,318,530,325),'⌀12H7'),((444,275,452,287),'8±0,1'),((342,318,365,325),'Ra1,6'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,65,116,166,305];ys=[364,374,384,394];rows=[('Отв.','X±0,1','Y±0,1','Размеры'),('1','-13','0','см.В'),('2','20','8','см.Б-Б')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,340,585,347.8),'1.Осиивыступаиотверстия1совпадают.'.replace('Осии','Оси')),((404,348,585,354.5),'2.Неуказанные±0,2мм.Заусенцыудалить.'),((404,354,585,359.5),'3.Учебнаягеометрия.Недляпроизводства.')]:checktext(box,v)
  traces={''.join(chr(c[0]) for c in tr['chars']):tr for tr in p.get_texttrace()};assert all(k in traces for k in ('⌀80','+0,01','-0,03')),'stacked deviation exact signs';up,lo=(traces[k] for k in ('+0,01','-0,03'));ux,uy=[v/U for v in up['chars'][0][2]];lx,ly=[v/U for v in lo['chars'][0][2]];assert abs(ux-lx)<.02 and abs(ly-uy-2.75)<.02 and 435<ux<436 and abs(up['size']*CAP/U-2.5)<.02 and abs(lo['size']*CAP/U-2.5)<.02,'stacked deviation baselines'
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='16±0,1');scaps=[v for t,v in texts if t in ('А-А','Б-Б','А','Б','В') and v>4.5];assert len(scaps)==8 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
  thick=[];thin=[];arrows=[]
  for r in p.get_drawings():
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
  dims=[((35,93),(35,125)),((255,65),(255,125)),((145,351),(229,351)),((355,37),(515,37)),((371,52),(499,52)),((548,83),(548,93)),((451,265),(451,297))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for x in (33,254):
   for y in (240,224):arrow_at((x,y),(0,-1))
  rt=math.sqrt(2);leads=[(front((0,30)),(178,49)),(top((-13-9/rt,9/rt)),(92,197)),(top((20+5/rt,8+5/rt)),(211,199)),(top((-48/rt,-48/rt)),(65,345)),(A((40,18.5)),(536,69)),(B((25,8)),(523,242)),(C((-4,26)),(498,266)),(C((-7,16)),(498,324)),(C((-19,17)),(369,325))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  fs=views(s);fs=[fs[0],fs[1],fs[2]['full'],fs[3]['full'],fs[2]['full']];allpts=[];grid={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
  def candidates(q):i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for k,(g,fn) in enumerate(zip(fs,[front,top,A,B,C])):
   pp=[]
   for row in g['sharp']+g['silhouette']:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));pp += [(a[0]+(b[0]-a[0])*(j+.39)/n,a[1]+(b[1]-a[1])*(j+.39)/n) for j in range(n)]
   if k==4:pp=[q for q in pp if math.dist(q,(431,293))<47]
   assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pp),('true HLR contour',k);allpts.append(pp)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  assert all(sum(map(ink,pp))/len(pp)>.97 for pp in allpts),'render contour'
  def frac(x,y):return sum(ink((x+i*.4,y+j*.4),0) for i in range(10) for j in range(10))/100
  for x,y in [(350,105),(510,110),(350,210),(505,215),(387,302),(470,301)]:assert frac(x,y)>.025,('material hatch',x,y)
  for x,y in [(410,94),(478,211),(440,278),(442,319)]:assert frac(x,y)<.04,('void hatched',x,y)
  for c in [top((-13,0)),top((20,8)),top((0,0))]:v=check_cross(p,c);assert check_raster_cross(p,v['center_mm'])
  return {'true_HLR_samples':[len(p) for p in allpts],'dimensions':len(dims),'leader_addresses':len(leads),'table_cells':12,'section_letter_caps':scaps,'dimension_cap':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0102.step';pdf=ROOT/'SPURV-0102.pdf';s,g=geometry(step);v=pdfcheck(pdf,s);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('base_radius','base_height','ring_outer','ring_inner','ring_height','flat','boss_x','boss_y','boss_radius','boss_height','bore1_radius','counterbore_radius','counterbore_floor','bore2_x','bore2_y','bore2_radius'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:geometry(p),'STEP:'+label))
  for label in ('false_section','small_section','height','boss_dia','swapped','reverse','flat_position','wrong_tolerance','ring_ra','bore2_dia','overscale','bore1_counter','bore1_fit','counter_depth','boss_address','second_address'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:pdfcheck(p,s),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=geometry(p);render(p,pp);pdfcheck(pp,ss);assert abs(ss.Volume()-s.Volume())<1e-6 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
