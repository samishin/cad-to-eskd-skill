"""Independent geometry and PDF audit; educational nominal assembly only."""
import math,re,hashlib,json,tempfile,csv,itertools
from pathlib import Path
from collections import Counter
import cadquery as cq,fitz
from geometry import ROOT,R,views,read_occurrences,make_model,NAMES
from form2_layout import verify_form2
from drawing import render,specification,spec_csv,front,top,A,B,U,ROOTNAME
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def bounds(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 a,d=read_occurrences(path)
 assert a.name=='SPURV_0089' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==5 and len(cq.importers.importStep(str(path)).val().Solids())==5,'flat count'
 r=10/math.sqrt(3);q=math.pi
 B=[(0,100,0,60,0,22),(28,72,11,49,8.5,32),(15,25,0,60,22,28),(15,25,5-r,5+r,14,32),(15,25,55-r,55+r,14,32)]
 V=[100*60*8+2*100*10*14-q*(2*3.25**2*8+2*3**2*10),44*38*10+20*20*13.5,10*60*6-2*q*3.3**2*6]+[q*3**2*14+math.sqrt(3)/2*10**2*4]*2
 C=[[(3.25,10,30,0,8),(3.25,90,30,0,8),(3,20,5,12,22),(3,20,55,12,22)],[],[(3.3,20,5,22,28),(3.3,20,55,22,28)],[(3,20,5,14,28)],[(3,20,55,14,28)]]
 records={}
 for i,n in enumerate(NAMES):
  s=d[n];assert s.isValid() and len(s.Solids())==1,'one valid solid'
  assert eq(bounds(s),B[i]),('bounds',n)
  assert near(s.Volume(),V[i],1e-4),('volume',n)
  cy=[];planes=[]
  for f in s.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox()
    assert abs(c.Axis().Direction().Z())>.999999,'axis'
    cy.append((c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
   else:
    assert f.geomType()=='PLANE','non planar or cylindrical face'
    planes.append(f)
  assert len(cy)==len(C[i]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinders',n)
  if i>=3:
   flats=[]
   for f in planes:
    no=f.normalAt()
    if abs(no.z)<1e-6:
     p=f.Center();flats.append(abs(no.x*(p.x-20)+no.y*(p.y-(5 if i==3 else 55))))
   assert len(flats)==6 and all(near(v,5) for v in flats),'hex planes'
  records[n]={'bbox_mm':bounds(s),'volume_mm3':s.Volume(),'cylinders':cy,'position':min(i+1,4)}
 # Verify equal local shape independent of instance address.
 s=d[NAMES[3]].translate(cq.Vector(0,50,0));t=d[NAMES[4]]
 assert near(s.cut(t).Volume(),0,1e-5) and near(t.cut(s).Volume(),0,1e-5),'same bolt shape'
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m)
  inter[n+' '+m]=v
 s=d[NAMES[1]].BoundingBox();q=d[NAMES[2]].BoundingBox()
 clear={'left_side':s.ymin-10,'right_side':50-s.ymax,'bottom':s.zmin-8,'stop':s.xmin-q.xmax,'blind_bottom':d[NAMES[3]].BoundingBox().zmin-12}
 assert all(near(clear[k],v) for k,v in zip(clear,(1,1,.5,3,2))),'nominal clearances'
 assert near(d[NAMES[4]].BoundingBox().ymax-d[NAMES[3]].BoundingBox().ymin,60+2*(r-5)),'overall width'
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'nominal_clearances_mm':clear,'repeated_bolts_equal_shape':True}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
 t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def textclip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def lines(p,lo=0,hi=100):
 return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi for it in dr['items'] if it[0]=='l']
def check_spec(path,csvpath,g):
 from form2_layout import verify_form2
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  assert not p.rotation and near(p.rect.width/U,210,.05) and near(p.rect.height/U,297,.05),'A4'
  ls=lines(p)
  for x in (26,32,40,110,173,183):assert exact((x,5),(x,252),ls),'spec columns'
  for y in (20,28,36,44,52,60,68,76,84,92,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0089СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Направляющая'),(68,2,'Ползунок'),(76,3,'Ограничитель'),(84,4,'Болт')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect]
   return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0089.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(2 if pos==4 else 1),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0089.{pos:03d}',name,str(2 if pos==4 else 1)] for y,pos,name in rows],'CSV'
 return {'separate_A4':True,'four_positions':True,'five_occurrences':True,'form2':check}
def check_pdf(path,a,g,spec=None,csvpath=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
  assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
  assert not exact((559,395),(559,415),lines(p)),'field 9 divided'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А-А','Б-Б','100*','32*','60*','80±0,2','10±0,1','2отв.⌀6,5±0,1','30±0,1ммотбоковойгранинаправляющей.','подползунком0,5мм,доупора3мм.','Габаритпоголовкамболтов61,55мм*.','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  spans=[(v['text'],v['size']) for block in p.get_text('dict')['blocks'] for line in block.get('lines',[]) for v in line['spans']]
  assert abs(next(s for t,s in spans if t=='А-А')/next(s for t,s in spans if t=='100*')-2)<.01,'section label'
  assert abs(next(s for t,s in spans if t=='Б-Б')/next(s for t,s in spans if t=='100*')-2)<.01,'section label B'
  thick=lines(p,.49,.62);thin=lines(p,.18,.3);arrows=[];dots=[]
  for dr in p.get_drawings():
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]]
    if pts:arrows.append(pts)
    if len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']):
     b=dr['rect'];dots.append(((b.x0+b.x1)/2/U,(b.y0+b.y1)/2/U,b.width/U))
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
   a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for t in [(85,179),(85,319)]:arrow_at(t,(1,0))
  for t in [(37,245),(253,245)]:arrow_at(t,(0,-1))
  anchors=[('P1_GUIDE',(350,142),(313,154),(299,154),1,'A'),('P3_STOP',(390,100),(401,49),(415,49),3,'A'),('P4_BOLT_R',(340,89),(319,70),(305,70),4,'A'),('P4_BOLT_L',(440,89),(470,65),(484,65),4,'A'),('P2_SLIDER',(425,246),(456,220),(470,220),2,'B')]
  assert len(dots)==5,'five occurrence dots'
  for n,t,b,e,k,view in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
   pt=cq.Vector(20,(450-t[0])/2,(150-t[1])/2) if view=='A' else cq.Vector((t[0]-325)/2,30,(295-t[1])/2)
   assert sh.isInside(pt,1e-6),'position anchor not inside occurrence'
  dims=[((45,165),(245,165)),((261,86),(261,150)),((330,165),(450,165)),((65,330),(225,330)),((45,344),(65,344))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r)
   d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  tip=(225+6.5/math.sqrt(2),245-6.5/math.sqrt(2))
  assert exact(tip,(268,208),thin),'mount diameter target';arrow_at(tip,(tip[0]-268,tip[1]-208))
  crosses=[check_cross(p,xy) for xy in [(65,245),(225,245),(85,295),(85,195)]]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  occ={ch.name:ch.toCompound() for ch in a.children};ff,tt,aa,bb,sa,sb=views(a,occ)
  def sampled(ll,fn):
   out=[]
   for row in ll:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip((ff,tt,aa,bb),[front,top,A,B])]
  grid={}
  for l,r in thick:
   for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
    for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in points),('HLR',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  def frac(x,y):
   coords=[(x+i*.4,y+j*.4) for i in range(10) for j in range(10)]
   return sum(ink(q,0) for q in coords)/len(coords)
  for x,y in [(375,135),(370,98),(417,250),(390,286)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(435,100),(335,100),(373,126)]:assert frac(x,y)<.055,('fastener or void hatched',x,y)
  for n,t,b,e,k,view in anchors:assert ink(t),'masked dot'
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':5,'dimension_lines':len(dims),'center_crosses':4,'section_hatching':True}
 e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0089.step';pdf=ROOT/'SPURV-0089.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('mount_shift','hole_depth','missing','swap','slider_shift','bolt_lift'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_bolt','missing_slider_hatch','wrong_length','reverse_cut','wrong_position','wrong_note'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,69,181,74.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(424,245,426,247),lambda p:check_pdf(p,a,g),'dot masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='564c591ba1e4318df644e7d73cfb281fc3a6ed4d9191f6a61fdbb2a0d1999d0c'
if __name__=='__main__':main()
