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
def check_model(path):
 assert sha(ROOT/'requirements.json')=='e6cbf0550e95a43c72dafd0b093993afda76014a5461a287a86e5eaed3d18ceb' and R['manufacturing_release_allowed'] is False,'requirements revision or release flag'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 cyl=[];cones=[];planes=[];sn=.5;co=math.sqrt(3)/2
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append(((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),tuple(abs(z) for z in q.Axis().Direction().Coord())))
  elif g=='CYLINDER':
   c=q.Cylinder();r=c.Radius();v=c.Axis().Location();d=c.Axis().Direction()
   if abs(d.Z())>.999999:cyl.append((2,r,v.X(),v.Y(),b.zmin,b.zmax))
   elif abs(d.Y())>.999999:cyl.append((1,r,v.X(),v.Z(),b.ymin,b.ymax))
   else:raise AssertionError('unexpected bore axis')
  elif g=='CONE':c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord(),b.xmin,b.xmax))
  else:raise AssertionError('unexpected surface')
 ex=[(2,4,15,15,22,31.2),(2,5,65,15,0,31.5),(1,3,90,13,.5,18)]
 assert len(cyl)==3 and all(any(eq(a,b) for a in cyl) for b in ex),'bore diameter, depth, axis'
 ce=[(45,15,15,27.2,10.2,19.8),(45,65,15,26.5,59.5,70.5),(45,90,3.5,13,86.5,93.5)]
 assert len(cones)==3 and all(any(eq(a,b) for a in cones) for b in ce),'entry chamfer size, angle or address'
 fc=(45,32-20*co);l=fc[0]-10*co;r=fc[0]+10*co;lo=fc[1]-10*sn;hi=fc[1]+10*sn;mouthL=35-10/co;mouthR=35+10/co
 pl=[((0,80,0,70,32,32),(0,0,1)),((80,110,0,70,26,26),(0,0,1)),((80,80,0,70,26,32),(1,0,0)),((0,110,0,70,0,0),(0,0,1)),((l,r,27,43,lo,hi),(sn,0,co)),((mouthL,l,27,43,lo,32),(co,0,sn)),((mouthR,r,27,43,hi,32),(co,0,sn)),((mouthL,r,27,27,lo,32),(0,1,0)),((mouthL,r,43,43,lo,32),(0,1,0)),((11,19,11,19,22,22),(0,0,1)),((87,93,18,18,10,16),(0,1,0))]
 for ext,n in pl:assert any(eq(ext,g) and eq(n,h) for g,h in planes),('plane, inclined wall or floor mismatch',ext,n)
 expected=110*70*32-30*70*6-16*20*20-math.pi*(4**2*10+5**2*32+3**2*18)
 for r0,c0 in [(4,.8),(5,.5),(3,.5)]:expected-=math.pi*c0*((r0*r0+r0*(r0+c0)+(r0+c0)**2)/3-r0*r0)
 assert abs(s.Volume()-expected)<1e-4,'volume'
 void=[(35+sn*5,35,32-co*5),(35+sn*19.9,35,32-co*19.9),(15,15,22.1),(65,15,.1),(90,17.9,13)];mat=[(35+sn*20.1,35,32-co*20.1),(40,44,24),(15,15,21.9),(90,18.1,13),(65,21,15)]
 assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a,b,c=views(s)[2:];assert [len(closed_loops(q['section'])) for q in (a,b,c)]==[1,3,1] and [len(q['full']['sharp']) for q in (a,b,c)]==[11,24,15],'section loops/visible edges'
 return s,{'faces':len(s.Faces()),'bore_cylinders':cyl,'chamfer_cones':cones,'pocket_plane_normal':[sn,0,co],'pocket_axis_depth_mm':20,'pocket_normal_width_mm':20,'pocket_y_width_mm':16,'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':[1,3,1],'full_visible_edges':[11,24,15]}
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
  for box,v in [((157,31,173,38),'110±0,2'),((128,42,142,49),'80±0,1'),((33,87,41,101),'32±0,2'),((284,93,292,107),'26±0,1'),((262,81,267,88),'3'),((28,249,36,263),'70±0,2'),((111,279,115,286),'1'),((211,275,216,282),'2'),((166,249,174,263),'16±0,1'),((73,214,78,221),'4'),((391,16,405,23),'30°±1°'),((420,50,432,64),'20±0,1'),((413,66,427,77),'20±0,1'),((497,112,519,119),'Ra3,2'),((508,221,524,228),'⌀10±0,1'),((522,137,545,144),'0,5±0,1×45°'),((347,331,360,338),'18±0,1'),((398,253,413,260),'⌀6±0,1'),((300,276,323,283),'0,5±0,1×45°'),((566,302,581,309),'⌀8±0,1'),((563,254,586,261),'0,8±0,1×45°'),((486,288,494,302),'10±0,1'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,65,116,168,306];ys=[346,356,366,376,386,396];rows=[('Отв.','X±0,1','Y/Z±0,1','Размеры'),('1','15','Y=15','см.Г'),('2','65','Y=15','см.Б-Б'),('3','90','Z=13','см.В-В'),('4','35','Y=35','см.А-А')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,338,588,344.6),'1.Глубинакарманавдольосиотплоскостиверха.'),((404,345,588,350.6),'2.Ra3,2—отверстияиповерхностикармана.'),((404,351,588,356.6),'3.Неуказанные±0,2мм,углы±1°.Недляпроизводства.')]:checktext(box,v)
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='110±0,2');scaps=[v for t,v in texts if t in ('А-А','Б-Б','В-В','А','Б','В','Г') and v>4.5];assert len(scaps)==11 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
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
  dims=[((55,37),(275,37)),((55,48),(215,48)),((40,62),(40,126)),((291,74),(291,126)),((35,186),(35,326)),((173,240),(173,272)),((335,337),(371,337)),((493,275),(493,315))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for xx in (45,286):
   for yy in (256,296):arrow_at((xx,yy),(0,-1))
  for yy in (174,338):arrow_at((235,yy),(-1,0))
  rt=math.sqrt(2);sn=.5;co=math.sqrt(3)/2;pc=(45,32-20*co);leads=[(front((90+3.5/rt,13+3.5/rt)),(255,87)),(top((15+4.8/rt,15+4.8/rt)),(105,285)),(top((65+5.5/rt,15+5.5/rt)),(205,281)),(top((35-10/co,43)),(87,220)),(A((pc[0]+3*co,pc[1]+3*sn)),(493,119)),(B((70,18)),(499,227)),(B((70.25,31.75)),(511,143)),(C((10,16)),(387,259)),(C((.25,16.25)),(323,282)),(D((19,27)),(563,308)),(D((19.4,31.6)),(564,260))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  p0,p1=A((35,32)),A(pc);q0=(p0[0]+10*co,p0[1]-10*sn);q1=(p1[0]+10*co,p1[1]-10*sn);assert exact(q0,q1,thin),'true pocket depth';arrow_at(q0,(-sn,-co));arrow_at(q1,(sn,co))
  p0,p1=A((pc[0]-10*co,pc[1]-10*sn)),A((pc[0]+10*co,pc[1]+10*sn));q0=(p0[0]-8*sn,p0[1]-8*co);q1=(p1[0]-8*sn,p1[1]-8*co);assert exact(q0,q1,thin),'true normal width';arrow_at(q0,(-co,sn));arrow_at(q1,(co,-sn))
  center=A((35,32));a,b=map(math.radians,(-90,-120));rad=20;start=(center[0]+rad*math.cos(a),center[1]+rad*math.sin(a));end=(center[0]+rad*math.cos(b),center[1]+rad*math.sin(b));arcp=[]
  for dr in paths:
   if abs((dr.get('width') or 0)/U-.22)>.025:continue
   cs=[it for it in dr['items'] if it[0]=='c']
   if not cs:continue
   q=lambda p:(p.x/U,p.y/U)
   if math.dist(q(cs[0][1]),start)>.07 or math.dist(q(cs[-1][4]),end)>.07:continue
   for it in cs:
    p0,p1,p2,p3=[q(v) for v in it[1:]]
    for i in range(11):
     t=i/10;v=[(1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)];assert abs(math.dist(v,center)-rad)<.04,'angular dimension curve radius'
   arcp.append(dr)
  assert len(arcp)==1,'true angular dimension path';arrow_at(start,(-math.sin(a),math.cos(a)));arrow_at(end,(math.sin(b),-math.cos(b)))
  f,t,a,b,c=views(s);fs=[f,t,a['full'],b['full'],c['full'],b['full']]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B,C,D])];allpts[-1]=[q for q in allpts[-1] if math.dist(q,(535,291))<35]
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
  for x,y in [(350,80),(350,190),(400,306),(508,290)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(400,52),(462,180),(353,297),(528,290)]:assert frac(x,y)<.055,('void hatched',x,y)
  crosses=[check_cross(p,top((15,15))),check_cross(p,top((65,15))),check_cross(p,front((90,13))),check_cross(p,top((35,35)))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(p) for p in allpts],'linear_dims':len(dims)+2,'true_angle_dimensions':1,'leader_addresses':len(leads),'centre_crosses':4,'table_cells':20,'section_and_aux_cap_height_mm':scaps,'dim_cap_height_mm':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0109.step';pdf=ROOT/'SPURV-0109.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('length','width','height','step_x','step_height','pocket_x','pocket_y','pocket_width_y','pocket_width_normal','pocket_angle','pocket_depth','bore1_x','bore1_y','bore1_dia','bore1_depth','bore1_chamfer','bore2_x','bore2_y','bore2_dia','bore2_chamfer','bore3_x','bore3_z','bore3_dia','bore3_depth','bore3_chamfer'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('false_section','small_section','step_x','step_height','swapped','pocket_width_y','reverse','angle','depth','pocket_width_normal','pocket_ra','bore2_dia','bore3_depth','detail_scale','bore1_dia','chamfer','bore1_depth','side_address','pocket_address'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(126,389,163,395)),('fake_org',None),('fake_divider',None)]:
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
