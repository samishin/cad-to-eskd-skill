from pathlib import Path
import math,json,hashlib,tempfile,re
import cadquery as cq,fitz
from geometry import ROOT,R,model,views,closed_loops,trig,radial,tangent
from drawing import render,front,top,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def geometry(path):
 assert sha(ROOT/'requirements.json')=='cdbbce30deeeead90c1c47c6aa81dda538b5710ec290cfd4350d8a94f4a97c54','requirements revision'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bend=[];holes=[];planes=[];rt=math.sqrt(2)
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':
   n=q.Axis().Direction();planes.append(((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),tuple(abs(z) for z in n.Coord())))
  elif g=='CYLINDER':
   c=q.Cylinder();r=c.Radius();v=c.Axis().Location();d=c.Axis().Direction()
   if abs(d.Y())>.999999:bend.append((1,r,v.X(),v.Z(),b.ymin,b.ymax))
   elif abs(d.X())>.999999 and r>3.1:bend.append((0,r,v.Y(),v.Z(),b.xmin,b.xmax))
   elif abs(d.X())>.999999:holes.append((0,r,v.Y(),v.Z(),b.xmin,b.xmax))
   elif abs(d.Z())>.999999:holes.append((2,r,v.X(),v.Y(),b.zmin,b.zmax))
   else:holes.append((3,r,v.X(),(v.Y()+v.Z())/rt,abs(d.Y()),abs(d.Z())))
  else:raise AssertionError('unexpected surface')
 ex=[(1,3,0,5,5,40),(1,5,0,5,5,40),(0,4,60,6,45,92),(0,6,60,6,45,92)]
 assert len(bend)==len(ex) and all(any(eq(a,b) for a in bend) for b in ex),'bend radius, actual axis, extent'
 eh=[(0,3,23,14,-5,-3),(2,3.5,20,50,0,2),(2,5,88,25,0,2),(3,4,70,66/rt+12,1/rt,1/rt)]
 assert len(holes)==len(eh) and all(any(eq(a,b) for a in holes) for b in eh),'hole/notch axis, radius or extent'
 pl=[(0,100,0,60,2,2),(0,100,0,60,0,0),(-5,-5,5,40,5,23),(-3,-3,5,40,5,23),(45,92,60+4/rt,60+26/rt,6-4/rt,6+18/rt),(45,92,60+6/rt,60+28/rt,6-6/rt,6+16/rt),(88,100,20,20,0,2),(88,100,30,30,0,2)]
 for ext in pl:assert any(eq(ext,g) for g,n in planes),('flat plane, flange length or notch address',ext)
 assert sum(eq(n,(0,1/rt,1/rt)) for g,n in planes)>=2,'true 135° flange planes'
 expected=2*(100*60-math.pi*3.5**2-12*10-math.pi*5**2/2)+35*((5**2-3**2)*math.pi/4+18*2)-math.pi*3**2*2+47*((6**2-4**2)*math.pi/8+22*2)-math.pi*4**2*2
 assert abs(s.Volume()-expected)<1e-4,'volume'
 void=[(20,50,1),(87,25,1),(99,25,1),(-4,23,14),(70,60+5/rt+12/rt,6-5/rt+12/rt)];mat=[(20,45,1),(82,25,1),(99,31,1),(-4,28,14),(75,60+5/rt+12/rt,6-5/rt+12/rt)]
 assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a,b=views(s)[2:4];assert len(closed_loops(a['section']))==len(closed_loops(b['section']))==2 and len(a['full']['sharp'])==28 and len(b['full']['sharp'])==20,'section loops/visible edges'
 return s,{'faces':len(s.Faces()),'bends':bend,'holes_and_notch':holes,'flange_internal_angles_deg':[90,135],'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':[2,2],'full_visible_edges':[28,20]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def pdfcheck(path,s):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((540,400,588,414))=='','graph9 blank'
  def visible(box):
   words=p.get_text('words',clip=fitz.Rect(*[q*U for q in box]));assert words
   for w in words:
    pp=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*w[:4]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pp.samples),'visible marking'
  def checktext(box,v):assert v==txt(box),('text address',box,txt(box),v);visible(box)
  for box,v in [((157,48,173,55),'100±0,2'),((33,241,41,255),'60±0,2'),((139,171,144,178),'1'),((192,276,205,283),'R5±0,1'),((103,61,117,68),'45±0,1'),((195,61,209,68),'47±0,1'),((43,256,51,270),'35±0,1'),((43,297,51,309),'5±0,1'),((325,106,339,113),'R3±0,1'),((334,65,342,79),'18±0,2'),((371,74,385,81),'90°±1°'),((570,79,578,91),'2±0,1'),((509,192,524,206),'22±0,2'),((469,175,484,183),'135°±1°'),((453,218,468,225),'R4±0,1'),((530,258,535,265),'2'),((426,294,431,301),'3'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,64,114,176,232,306];ys=[346,356,366,376,386,396];rows=[('Отв.','Коорд.1','Коорд.2','Размер','Поверхность'),('1','X=20','Y=50','⌀7±0,1','Основание'),('2','X=70','s=12','⌀8±0,1','ОтгибВ'),('3','Y=23','s=9','⌀6±0,1','ОтгибГ'),('Паз','X=88','Y=25','см.вид','Основание')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,330,588,336.5),'1.X,Yотлевогоинижнегокраёвоснования.'),((404,336.4,588,342.5),'sвдольпрямойполкиоткасаниявнутреннегогиба.'),((404,342.5,588,348.6),'2.Ra3,2—отверстияикромкипаза.'),((404,349,588,354.6),'3.Неуказанные±0,2мм,углы±1°.Заусенцыудалить.'),((404,354.4,588,359.6),'4.Развёртканеназначена.Недляпроизводства.')]:checktext(box,v)
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='100±0,2');scaps=[v for t,v in texts if t in ('А-А','Б-Б','А','Б','В','Г') and v>4.5];assert len(scaps)==10 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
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
  dims=[((65,54),(265,54)),((40,188),(40,308)),((65,67),(155,67)),((155,67),(249,67)),((50,228),(50,298)),((50,298),(50,308)),((341,54),(341,90))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  assert exact((577,90),(577,106),thin);arrow_at((577,96),(0,1));arrow_at((577,100),(0,-1))
  rt=math.sqrt(2);si=co=1/rt
  for t,d in [((30,262),(0,-1)),((278,262),(0,-1)),((205,139),(-1,0)),((205,319),(-1,0)),((335,72),(1,0)),((531,175),(-si,-co))]:arrow_at(t,d)
  y,z=60+4/rt+12/rt,6-4/rt+12/rt;proj=(y+z)/rt;cc=C((-70,proj));dd=D((-23,14))
  leads=[(top((20+3.5/rt,50+3.5/rt)),(132,177)),(top((88-5/rt,25-5/rt)),(213,282)),(A((-3/rt,5-3/rt)),(344,112)),(B((60+4*math.sin(math.pi/8),6-4*math.cos(math.pi/8))),(474,224)),((cc[0]+4/rt,cc[1]-4/rt),(520,264)),((dd[0]+3/rt,dd[1]-3/rt),(419,300))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  p0=(60+6/rt,6-6/rt);p1=(p0[0]+22/rt,p0[1]+22/rt);a0,b0=B(p0),B(p1);q0=(a0[0]+13/rt,a0[1]+13/rt);q1=(b0[0]+13/rt,b0[1]+13/rt);assert exact(q0,q1,thin),'true flange length';arrow_at(q0,(-co,si));arrow_at(q1,(co,-si))
  def arc_check(center,r,start,end):
   cx,cy=center;a,b=map(math.radians,(start,end));direction=1 if end>start else -1;expected_start=(cx+r*math.cos(a),cy+r*math.sin(a));expected_end=(cx+r*math.cos(b),cy+r*math.sin(b));matches=[]
   for dr in paths:
    if abs((dr.get('width') or 0)/U-.22)>.025:continue
    cs=[it for it in dr['items'] if it[0]=='c']
    if not cs:continue
    q=lambda p:(p.x/U,p.y/U);startp=q(cs[0][1]);endp=q(cs[-1][4]);
    if math.dist(startp,expected_start)>.07 or math.dist(endp,expected_end)>.07:continue
    for it in cs:
     p0,p1,p2,p3=[q(v) for v in it[1:]]
     for i in range(11):
      t=i/10;v=[(1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)];assert abs(math.dist(v,center)-r)<.04,'angular dimension curve radius'
    matches.append(dr)
   assert len(matches)==1,('angular dimension path',center,start,end,len(matches))
   for angle,sg in ((a,-direction),(b,direction)):
    tip=(cx+r*math.cos(angle),cy+r*math.sin(angle));arrow_at(tip,(-sg*math.sin(angle),sg*math.cos(angle)))
  arc_check(A((-3,2)),20,0,-90);arc_check(B((60+8/rt-4,2)),24,180,315)
  f,t,a,b,c,d=views(s);fs=[f,t,a['full'],b['full'],c,d]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B,C,D])];smooth=[sampled(q['smooth'],fn) for q,fn in zip(fs,[front,top,A,B,C,D])]
  def grid(lines):
   cells={}
   for a,b in lines:
    for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
     for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
   return cells
  gr=grid(thick);gt=grid(thin)
  def candidates(q,g):i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in g.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q,gr)) for q in points),('true projected edge missing',i)
  for i,points in enumerate(smooth):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q,gt)) for q in points),('tangent transition missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  for pp in smooth:
   if pp:assert sum(map(ink,pp))/len(pp)>.92,'raster tangent'
  def frac(x,y,dx=1.,dy=1.):return sum(ink((x+i*dx/10,y+j*dy/10),0) for i in range(10) for j in range(10))/100
  for x,y in [(410,97),(400,208),(356,58)]:assert frac(x,y,3,1.5)>.02,('sheet hatch missing',x,y)
  for x,y in [(410,90),(400,198),(356,70)]:assert frac(x,y,2,1.5)<.065,('void hatched',x,y)
  crosses=[check_cross(p,top((20,50))),check_cross(p,top((88,25))),check_cross(p,cc),check_cross(p,dd)];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(p) for p in allpts],'smooth_HLR_samples':[len(p) for p in smooth],'linear_dims':len(dims)+2,'true_angle_dimensions':2,'leader_addresses':len(leads),'centre_crosses':4,'table_cells':25,'section_and_aux_cap_height_mm':scaps,'dim_cap_height_mm':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0105.step';pdf=ROOT/'SPURV-0105.pdf';s,g=geometry(step);v=pdfcheck(pdf,s);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('width','length','thickness','left_radius','left_length','left_start','left_end','left_hole_y','left_hole_s','left_hole_dia','back_angle','back_radius','back_length','back_start','back_end','back_hole_x','back_hole_s','back_hole_dia','base_hole_x','base_hole_y','base_hole_dia','notch_x','notch_y','notch_r'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:geometry(p),'STEP:'+label))
  for label in ('false_section','small_section','aux_scale','length','width','swap_hole','notch_radius','reverse','span','left_radius','thickness','back_length','back_angle','back_radius','back_address','hole_dia','left_address','notch_address'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:pdfcheck(p,s),'PDF:'+label))
  for label,box in [('masked_table',(126,369,163,375)),('fake_org',None),('fake_divider',None)]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:pdfcheck(p,s),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=geometry(p);render(p,pp);pdfcheck(pp,ss);assert abs(ss.Volume()-s.Volume())<1e-6 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
