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
def root_area(c,r,p,q):
 # Independent area from Green's theorem: exact planar disc arc + straight side + concave fillet arc.
 def arc(c,r,p,q):
  a,b=math.atan2(p[1]-c[1],p[0]-c[0]),math.atan2(q[1]-c[1],q[0]-c[0]);d=(b-a+math.pi)%(2*math.pi)-math.pi
  return .5*(c[0]*(q[1]-p[1])-c[1]*(q[0]-p[0])+r*r*d)
 t=tuple(z*28/(28+r) for z in c);return abs(arc((0,0),28,t,p)+.5*(p[0]*q[1]-p[1]*q[0])+arc(c,r,q,t))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='2678a0fa96c2d5b8c1b66adf7ff6c19cba09072b9b60b147ef59c43762658e58' and R['manufacturing_release_allowed'] is False,'requirements revision or release flag'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 cyl=[];cones=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  elif g=='CYLINDER':
   c=q.Cylinder();r=c.Radius();v=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'unexpected axis';cyl.append((r,v.X(),v.Y(),b.zmin,b.zmax))
  elif g=='CONE':c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord(),b.zmin,b.zmax))
  else:raise AssertionError('unexpected surface')
 xx=math.sqrt(31**2-12**2);ya=math.sqrt(30.5**2-20.5**2);yb=math.sqrt(30.5**2-.5**2)
 ex=[(28,0,0,0,12),(28,0,0,0,12),(9,46,0,0,12),(8,-10,43,0,12),(3,xx,-12,0,12),(3,xx,12,0,12),(2.5,-20.5,ya,0,12),(2.5,.5,yb,0,12),(12,0,0,1,11),(3.5,46,0,0,8),(6,46,0,8,12),(4.5,-10,43,0,11.5)]
 assert len(cyl)==len(ex) and all(eq(a,b) for a,b in zip(sorted(cyl),sorted(ex))),'disc/ear/fillet/bore radius or address'
 ce=[(45,0,0,13,0,1),(45,0,0,-1,11,12),(45,-10,43,7,11.5,12)]
 assert len(cones)==3 and all(any(eq(a,b) for a in cones) for b in ce),'entry chamfer size or address'
 pl=[(-28,55,-28,51,0,0),(-28,55,-28,51,12,12),(xx,46,9,9,0,12),(xx,46,-9,-9,0,12),(-18,-18,ya,43,0,12),(-2,-2,yb,43,0,12),(40,52,-6,6,8,8)]
 assert len(planes)==len(pl) and all(any(eq(a,b) for a in planes) for b in pl),'ear side/step plane mismatch'
 F=lambda x:.5*(x*math.sqrt(28**2-x*x)+28**2*math.asin(x/28));area=math.pi*28**2+2*9*46-(F(9)-F(-9))+math.pi*9**2/2+2*8*43-(F(-2)-F(-18))+math.pi*8**2/2
 rootareas=[]
 for sg in (-1,1):rootareas.append(root_area((xx,sg*12),3,(math.sqrt(28**2-9**2),sg*9),(xx,sg*9)))
 for cx,qx,cy in [(-20.5,-18,ya),(.5,-2,yb)]:rootareas.append(root_area((cx,cy),2.5,(qx,math.sqrt(28**2-qx**2)),(qx,cy)))
 area+=sum(rootareas);expected=area*12-math.pi*(12**2*12+3.5**2*8+6**2*4+4.5**2*12)
 for r0,c0 in [(12,1),(12,1),(4.5,.5)]:expected-=math.pi*c0*((r0*r0+r0*(r0+c0)+(r0+c0)**2)/3-r0*r0)
 assert abs(s.Volume()-expected)<1e-4,'volume from independently integrated planar outline'
 void=[(0,0,6),(46,0,2),(50,0,10),(-10,43,6),(46,10,6),(-19,43,6)];mat=[(50,0,2),(53,0,10),(-15,43,6),(26.5,9.5,6),(-18.1,21.8,6),(0,21,6)]
 assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a,b=views(s)[2:];assert [len(closed_loops(q['section'])) for q in (a,b)]==[3,3] and [len(q['full']['sharp']) for q in (a,b)]==[27,25],'section loops/visible edges'
 return s,{'faces':len(s.Faces()),'disc_ear_fillet_bore_cylinders':cyl,'chamfer_cones':cones,'root_fillet_integrated_areas_mm2':rootareas,'outline_area_mm2':area,'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':[3,3],'full_visible_edges':[27,25]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2,5:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((540,400,588,414))=='','graph9 blank'
  def visible(box):
   words=p.get_text('words',clip=fitz.Rect(*[q*U for q in box]));assert words
   for w in words:
    pp=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*w[:4]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pp.samples),'visible marking'
  def checktext(box,v):assert v==txt(box),('text address',box,txt(box),v);visible(box)
  for box,v in [((28,67,36,79),'12±0,1'),((261,255,265,262),'1'),((53,116,57,123),'2'),((51,312,67,319),'R28±0,1'),((280,193,294,200),'R9±0,1'),((157,110,172,117),'R8±0,1'),((223,179,241,186),'2×R3±0,1'),((33,152,54,159),'2×R2,5±0,1'),((361,112,376,119),'⌀24H7'),((562,222,577,229),'⌀9±0,1'),((549,168,572,175),'0,5±0,1×45°'),((435,264,458,271),'2×1±0,1×45°'),((330,314,353,321),'Ra1,6'),((567,266,583,273),'⌀12±0,1'),((568,314,582,321),'⌀7±0,1'),((460,275,468,286),'4±0,1'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,65,123,181,306];ys=[346,356,366,376];rows=[('Отв.','X±0,1','Y±0,1','Размеры'),('1','46','0','см.Г'),('2','-10','43','см.Б-Б')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,335,588,341.6),'1.Центрыконцовушейсовпадаютсосямиотв.1и2.'),((404,342,588,347.6),'2.Осьуха1вдольX,осьуха2вдольY.'),((404,348,588,353.6),'3.Ra3,2—отверстия1и2.Заусенцыудалить.'),((404,354,588,359.6),'4.Неуказанные±0,2мм,углы±1°.Недляпроизводства.')]:checktext(box,v)
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='12±0,1');scaps=[v for t,v in texts if t in ('А-А','Б-Б','А','Б','В','Г') and v>4.5];assert len(scaps)==10 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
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
  dims=[((35,58),(35,88)),((467,271),(467,291))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for xx in (31,273):arrow_at((xx,236),(0,-1))
  for yy in (98,316):arrow_at((95,yy),(-1,0))
  rt=math.sqrt(2);x0=math.sqrt(31**2-12**2);y0=math.sqrt(30.5**2-20.5**2)
  # Analytically determine midpoint of the two addressed root-fillet circular arcs.
  a1=math.atan2(-12,-x0);b1=-math.pi/2;m1=(a1+b1)/2;pt1=(x0+3*math.cos(m1),12+3*math.sin(m1));a2=math.atan2(-y0,20.5);m2=a2/2;pt2=(-20.5+2.5*math.cos(m2),y0+2.5*math.sin(m2))
  leads=[(top((46,-6)),(251,261)),(top((-10-5/rt,43+5/rt)),(66,122)),(top((-28/rt,-28/rt)),(46,318)),(top((46+9/rt,9/rt)),(272,199)),(top((-10+8/rt,43+8/rt)),(148,116)),(top(pt1),(215,185)),(top(pt2),(58,158)),(A((-12,6)),(387,118)),(B((47.5,6)),(555,228)),(B((47.75,11.75)),(538,174)),(C((12.5,11.5)),(430,270)),(C((12,8)),(354,321)),(D((52,10)),(565,272)),(D((49.5,4)),(565,320))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  f,t,a,b=views(s);fs=[f,t,a['full'],b['full'],a['full'],a['full']]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B,C,D])];smooth=[sampled(q['smooth'],fn) for q,fn in zip(fs,[front,top,A,B,C,D])]
  for pts in (allpts,smooth):pts[-2]=[q for q in pts[-2] if math.dist(q,(395,295))<34];pts[-1]=[q for q in pts[-1] if math.dist(q,(515,291))<41.5]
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
  def frac(x,y,dx=3.,dy=3.):return sum(ink((x+i*dx/10,y+j*dy/10),0) for i in range(10) for j in range(10))/100
  for x,y in [(370,90),(380,202),(405,300),(480,300)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(425,90),(425,200),(384,300),(523,305)]:assert frac(x,y)<.055,('void hatched',x,y)
  crosses=[check_cross(p,top((46,0))),check_cross(p,top((-10,43))),check_cross(p,top((0,0)))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(p) for p in allpts],'smooth_HLR_samples':[len(p) for p in smooth],'linear_dims':len(dims),'leader_addresses':len(leads),'centre_crosses':3,'table_cells':12,'section_and_aux_cap_height_mm':scaps,'dim_cap_height_mm':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0111.step';pdf=ROOT/'SPURV-0111.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('disc_radius','thickness','ear1_x','ear1_radius','ear1_root','ear2_x','ear2_y','ear2_radius','ear2_root','center_bore','center_chamfer','ear1_bore','ear1_counterbore','ear1_counterbore_depth','ear2_bore','ear2_chamfer','ear1_bore_shift','ear2_bore_shift'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('false_section','small_section','thickness','swap_holes','disc_radius','ear1_radius','ear2_radius','ear1_root','ear2_root','reverse','center_fit','ear2_dia','ear2_chamfer','detail_scale','center_chamfer','center_ra','ear1_counter','ear1_dia','counter_depth','ear1_address','ear2_address'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(126,369,163,375)),('fake_org',None),('fake_divider',None)]:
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
