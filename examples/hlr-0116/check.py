from pathlib import Path
import math,json,hashlib,tempfile,re
import cadquery as cq,fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,front,top,G,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='22d764eef781b507fc208f3cb7466764f2978609aa0b77a65506ffb1b279c9de' and R['manufacturing_release_allowed'] is False,'requirements revision or release flag'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 cyl=[];cones=[];planes=[];slots=[]
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax));slots.append([v.Center().toTuple() for v in f.Vertices()])
  elif g=='CYLINDER':
   c=q.Cylinder();r=c.Radius();v=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'unexpected axis';cyl.append((r,v.X(),v.Y(),b.zmin,b.zmax))
  elif g=='CONE':c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord(),b.zmin,b.zmax))
  else:raise AssertionError('unexpected surface')
 ex=[(32,0,0,0,8),(9,0,0,1,32),(13,0,0,32,47),(1.6,16,5,40,47.6)]
 assert len(cyl)==4 and all(any(eq(a,b) for a in cyl) for b in ex),'cylinder radius, depth or address'
 ce=[(math.degrees(math.atan(.25)),0,0,128,8,48),(45,0,0,10,0,1),(45,0,0,34,47,48),(45,16,5,46,47.6,48)]
 assert len(cones)==4 and all(any(eq(a,b) for a in cones) for b in ce),'outer cone, chamfer size or address'
 pl=[(-13,13,-13,13,32,32),(-20,20,-20,20,48,48),(14.4,17.6,3.4,6.6,40,40),(24,30,-3,3,8,8)]
 assert all(any(eq(a,b) for a in planes) for b in pl),'bore floor or shoulder plane mismatch'
 # Independent radial-slot frame, transformed real plane vertices; exact inner end, side walls and distinct roof heights.
 actual=[]
 for angle,r,w,depth in [(0,24,6,8),(120,26,5,5)]:
  sn,co=math.sin(math.radians(angle)),math.cos(math.radians(angle));local=[]
  for vert in slots:
   q=[(co*x+sn*y,-sn*x+co*y,z) for x,y,z in vert]
   if len(q)<3:continue
   local.append(tuple(v for k in range(3) for v in (min(p[k] for p in q),max(p[k] for p in q))))
  far=math.sqrt(32**2-(w/2)**2);ext=[(r,r,-w/2,w/2,0,depth),(r,far,-w/2,-w/2,0,depth),(r,far,w/2,w/2,0,depth)]
  assert all(any(eq(a,b) for a in local) for b in ext),('radial slot actual end/side addresses',angle,ext)
  roof=[v for v in local if abs(v[4]-depth)<1e-4 and abs(v[5]-depth)<1e-4 and abs(v[0]-r)<1e-4 and abs(v[2]+w/2)<1e-4 and abs(v[3]-w/2)<1e-4]
  assert roof,('radial slot actual roof',angle);actual.append({'angle_deg':angle,'inner_r':r,'width':w,'depth':depth,'planes':ext,'roof':roof})
 F=lambda a:a*math.sqrt(32**2-a*a)+32**2*math.asin(a/32);expected=math.pi*(32**2*8+40*(30**2+30*20+20**2)/3-9**2*32-13**2*16-1.6**2*8)-8*(F(3)-24*6)-5*(F(2.5)-26*5)
 for r0,ch in [(9,1),(13,1),(1.6,.4)]:expected-=math.pi*ch*((r0*r0+r0*(r0+ch)+(r0+ch)**2)/3-r0*r0)
 assert abs(s.Volume()-expected)<1e-4,'volume from independently integrated slot geometry'
 rt=math.sqrt(3)/2;void=[(0,0,6),(11,0,40),(16,5,40.1),(25,0,4),(-13.5,27*rt,4)];mat=[(11,0,20),(16,5,39.9),(13.7,5,47.8),(25,0,8.1),(-13.5,27*rt,5.1),(23,0,3)]
 assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a,b,c=views(s)[3:];assert [len(closed_loops(q['section'])) for q in (a,b,c)]==[2,2,2] and [len(q['full']['sharp']) for q in (a,b,c)]==[29,33,31],'section loops/visible edges'
 return s,{'faces':len(s.Faces()),'bore_cylinders':cyl,'outer_and_chamfer_cones':cones,'radial_slots':actual,'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':[2,2,2],'full_visible_edges':[29,33,31]}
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
  for box,v in [((107,14,123,21),'⌀40±0,1'),((26,73,34,87),'48±0,2'),((188,114,196,126),'8±0,1'),((214,95,230,102),'⌀60±0,1'),((170,179,175,186),'3'),((337,235,341,242),'1'),((218,282,222,289),'2'),((220,144,237,151),'⌀64±0,1'),((293,253,309,260),'120°±1°'),((343,41,351,55),'16±0,1'),((520,93,535,100),'⌀18H7'),((518,41,535,48),'⌀26±0,1'),((335,18,359,25),'2×1±0,1×45°'),((354,136,376,143),'Ra1,6'),((509,114,517,126),'8±0,1'),((551,204,559,216),'5±0,1'),((398,285,406,297),'8±0,1'),((494,295,512,302),'⌀3,2±0,1'),((491,256,515,263),'0,4±0,1×45°'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,65,123,181,306];ys=[306,316,326,336,346,356];rows=[('Паз','r±0,1','b±0,1','Глубина'),('1','24','6','см.А-А'),('2','26','5','см.В-В'),('Отв.','X±0,1','Y±0,1','Размеры'),('3','16','5','см.Д')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,335,588,341.6),'1.Пазыоткрытыкперифериина торцеоснования.'.replace(' ','')),((404,342,588,347.6),'2.Ra3,2—пазыиотверстие3.Заусенцыудалить.'),((404,348,588,353.6),'3.Неуказанные±0,2мм,углы±1°.'),((404,354,588,359.6),'4.Учебнаягеометрия.Недляпроизводства.')]:checktext(box,v)
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='⌀40±0,1');scaps=[v for t,v in texts if t in ('А-А','Б-Б','В-В','А','Б','В','Г','Д') and v>4.5];assert len(scaps)==13 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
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
  dims=[((75,20),(155,20)),((33,32),(33,128)),((195,112),(195,128)),((350,32),(350,64)),((516,112),(516,128)),((405,271),(405,311))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  assert exact((558,216),(558,231),thin);arrow_at((558,221),(0,1));arrow_at((558,226),(0,-1))
  for xx in (42,188):arrow_at((xx,201),(0,-1))
  for xx in (201,349):arrow_at((xx,211),(0,1))
  rt=math.sqrt(3)/2;rad=(-.5,rt)
  for sg in (-1,1):arrow_at((275+sg*74*rad[0],211+sg*74*rad[1]),(-rt,-.5))
  arrow_at((188,134),(0,-1));u=math.sqrt(2);leads=[(front((30,8)),(207,101)),(top((16+2/u,5+2/u)),(162,185)),(G((24,-3)),(329,241)),(G((-13,-26*rt)),(230,288)),(G((-32/u,32/u)),(217,150)),(A((9,18)),(508,99)),(A((13,40)),(507,47)),(A((-13.5,47.5)),(366,24)),(A((-9,15)),(378,143)),(D((17.6,43)),(484,301)),(D((17.8,47.8)),(481,262))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  center=(275,211);a,b=map(math.radians,(0,120));r=44;start=(center[0]+r*math.cos(a),center[1]+r*math.sin(a));end=(center[0]+r*math.cos(b),center[1]+r*math.sin(b));arcp=[]
  for dr in paths:
   if abs((dr.get('width') or 0)/U-.22)>.025:continue
   cs=[it for it in dr['items'] if it[0]=='c']
   if not cs:continue
   q=lambda p:(p.x/U,p.y/U)
   if math.dist(q(cs[0][1]),start)>.07 or math.dist(q(cs[-1][4]),end)>.07:continue
   for it in cs:
    p0,p1,p2,p3=[q(v) for v in it[1:]]
    for i in range(11):
     t=i/10;v=[(1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)];assert abs(math.dist(v,center)-r)<.04,'angular dimension curve radius'
   arcp.append(dr)
  assert len(arcp)==1,'true angular dimension path';arrow_at(start,(math.sin(a),-math.cos(a)));arrow_at(end,(-math.sin(b),math.cos(b)))
  f,t,g,a,b,c=views(s);fs=[f,t,g,a['full'],b['full'],c['full'],b['full']]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,G,A,B,C,D])];smooth=[sampled(q['smooth'],fn) for q,fn in zip(fs,[front,top,G,A,B,C,D])]
  for pts in (allpts,smooth):pts[-1]=[q for q in pts[-1] if math.dist(q,(440,291))<26.5]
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
  for x,y in [(385,90),(380,210),(505,210),(423,290),(451,288)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(425,90),(398,210),(520,210),(435,290),(486,120)]:assert frac(x,y)<.055,('void hatched',x,y)
  crosses=[check_cross(p,top((0,0))),check_cross(p,top((16,5))),check_cross(p,G((0,0)))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(p) for p in allpts],'smooth_HLR_samples':[len(p) for p in smooth],'linear_dims':len(dims)+1,'true_angle_dimensions':1,'leader_addresses':len(leads),'centre_crosses':3,'table_cells':20,'section_and_aux_cap_height_mm':scaps,'dim_cap_height_mm':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0116.step';pdf=ROOT/'SPURV-0116.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('flange_radius','flange_height','cone_bottom','cone_top','height','bore_bottom','bore_top','bore_step','center_chamfer','slot1_angle','slot1_r','slot1_w','slot1_depth','slot2_angle','slot2_r','slot2_w','slot2_depth','hole_x','hole_y','hole_dia','hole_depth','hole_chamfer'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('false_section','small_section','cone_top','height','cone_bottom','hole_id','swap_slots','flange_dia','slot_angle','reverse','bore_step','fit','bore_top','center_chamfer','bore_ra','slot1_depth','slot2_depth','detail_scale','hole_depth','hole_dia','hole_chamfer','slot1_r','slot1_w','slot2_r','slot2_w','hole_x','hole_y'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(126,349,163,355)),('fake_org',None),('fake_divider',None)]:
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
