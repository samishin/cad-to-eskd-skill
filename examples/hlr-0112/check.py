"""Independent geometry and PDF audit; educational nominal assembly only."""
import math,re,hashlib,json,tempfile,csv,itertools,io
from fontTools.ttLib import TTFont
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
 assert a.name=='SPURV_0112' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==8 and len(cq.importers.importStep(str(path)).val().Solids())==8,'flat count'
 q=math.pi
 B=[(0,110,-10,10,-10,10),(25,85,-40,40,-40,40),(25,40,-15,15,-15,15),(68,85,-18,18,-18,18),(18,25,-15,15,-15,15),(85,92,-15,15,-15,15),(12,18,-17,17,-17,17),(92,98,-17,17,-17,17)]
 V=[q*100*110,q*(40**2*44+16*(40**2+40*32+32**2)/3-15**2*15-12**2*28-18**2*17),q*(225-100)*15,q*(324-100)*17,q*(225-100)*7,q*(225-100)*7,q*(289-100)*6,q*(289-100)*6]
 def cy(r,a,b):return (r,0,0,a,b,2*q*r*(b-a))
 C=[[cy(10,0,110)],[cy(40,25,47),cy(40,63,85),cy(15,25,40),cy(12,40,68),cy(18,68,85)],[cy(r,25,40) for r in(10,15)],[cy(r,68,85) for r in(10,18)],[cy(r,18,25) for r in(10,15)],[cy(r,85,92) for r in(10,15)],[cy(r,12,18) for r in(10,17)],[cy(r,92,98) for r in(10,17)]]
 records={}
 for i,n in enumerate(NAMES):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid solid'
  assert eq(bounds(sh),B[i]),('bounds',n,bounds(sh),B[i]);assert near(sh.Volume(),V[i],1e-4),('volume',n)
  cy=[];co=[];planes=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox();assert abs(c.Axis().Direction().X())>.999999,'unexpected axis'
    cy.append((c.Radius(),loc.Y(),loc.Z(),bb.xmin,bb.xmax,f.Area()))
   elif f.geomType()=='CONE':
    c=f._geomAdaptor().Cone();loc=c.Axis().Location();bb=f.BoundingBox();assert abs(c.Axis().Direction().X())>.999999 and near(loc.Y(),0) and near(loc.Z(),0),'cone axis'
    co.append((bb.xmin,bb.xmax,abs(c.SemiAngle()),f.Area()))
   else:assert f.geomType()=='PLANE','non planar/cylinder/cone';planes.append(f)
  assert len(cy)==len(C[i]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  oracle=[(47,55,q/4,q*72*math.sqrt(128)),(55,63,q/4,q*72*math.sqrt(128))] if i==1 else []
  assert len(co)==len(oracle) and all(eq(x,y) for x,y in zip(sorted(co),oracle)),('groove cone address/angle',n,co)
  if i==1:assert sh.isInside(cq.Vector(55,31,0),1e-7) and not sh.isInside(cq.Vector(55,33,0),1e-7),'groove bottom'
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'cylinders':cy,'cones':co,'position':(1,2,3,4,5,5,6,6)[i]}
 for i,j,dx in [(4,5,67),(6,7,80)]:
  sh=d[NAMES[i]].translate(cq.Vector(dx,0,0));t=d[NAMES[j]];assert near(sh.cut(t).Volume(),0,1e-5) and near(t.cut(sh).Volume(),0,1e-5),'same repeat shape'
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 clear={'shaft_left_exposed':d[NAMES[6]].BoundingBox().xmin,'shaft_right_exposed':110-d[NAMES[7]].BoundingBox().xmax}
 assert all(near(v,12) for v in clear.values()),'nominal exposed shaft'
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'nominal_exposed_lengths_mm':clear,'repeated_spacers_equal_shape':True,'repeated_outer_rings_equal_shape':True}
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
  for y in (20,28,36,44,52,60,68,76,84,92,100,108,252):assert exact((20,y),(205,y),ls),'spec rows'
  check=verify_form2(p,R['designation'],ROOTNAME)
  assert textclip(p,(40,36,110,44))=='СПУРВ.0112СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Вал'),(68,2,'Шкив'),(76,3,'Втулкалевая'),(84,4,'Втулкаправая'),(92,5,'Кольцораспорное'),(100,6,'Кольцокрайнее')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect]
   return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0112.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(2 if pos in (5,6) else 1),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0112.{pos:03d}',name.replace('Втулка','Втулка ').replace('Кольцо','Кольцо '),str(2 if pos in (5,6) else 1)] for y,pos,name in rows],'CSV'
 return {'separate_A4':True,'six_positions':True,'eight_occurrences':True,'form2':check}
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]]
 assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','Б-Б','110*','60±0,1','⌀80±0,1','25*','⌀20*'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals
  result[text]=vals
 assert set(result)=={'А-А','Б-Б','110*','60±0,1','⌀80±0,1','25*','⌀20*'},('font witnesses',result)
 for t,vals in result.items():
  expected=7 if t in ('А-А','Б-Б') else 3.5
  assert all(abs(q-expected)<.08 for q in vals),('actual glyph cap height',t,vals)
 return {k:[round(v,3) for v in vals] for k,vals in result.items()}
def check_pdf(path,a,g,spec=None,csvpath=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А2',designation=R['drawing_designation'],name=ROOTNAME,scale='2:1',material='',revision='01')
  assert textclip(p,(540,401,588,414))=='' and textclip(p,(555,381,570,394))=='','unconfirmed org or mass'
  assert not exact((559,395),(559,415),lines(p)),'field 9 divided'
  tx=re.sub(r'\s+','',p.get_text())
  for t in ('А-А','Б-Б','110*','60±0,1','⌀80±0,1','25*','⌀20*','(1:1)','Вылетвалазакрайнимикольцамипо12мм.','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  spans=[(v['text'],v['size']) for block in p.get_text('dict')['blocks'] for line in block.get('lines',[]) for v in line['spans']]
  assert abs(next(s for t,s in spans if t=='А-А')/next(s for t,s in spans if t=='110*')-2)<.01,'section label'
  assert abs(next(s for t,s in spans if t=='Б-Б')/next(s for t,s in spans if t=='110*')-2)<.01,'section label B'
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
  for t in [(390,17),(390,199)]:arrow_at(t,(-1,0))
  for t in [(201,17),(201,190)]:arrow_at(t,(1,0))
  anchors=[('P1_SHAFT',(65,305),(47,326),(33,326),1,'A'),('P2_PULLEY',(125,60),(120,16),(106,16),2,'F'),('P3_BUSH_L',(121,277),(97,252),(83,252),3,'A'),('P4_BUSH_R',(205,271),(237,252),(251,252),4,'A'),('P5_SPACER_L',(97,81),(94,60),(80,60),5,'F'),('P5_SPACER_R',(233,81),(240,54),(254,54),5,'F'),('P6_RING_L',(85,75),(70,42),(56,42),6,'F'),('P6_RING_R',(245,75),(270,67),(284,67),6,'F')]
  assert len(dots)==8,'eight occurrence dots'
  for n,t,b,e,k,view in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
   xx,zz=((t[0]-55)/2,(305-t[1])/2) if view=='A' else ((t[0]-55)/2,(105-t[1])/2)
   assert sh.isInside(cq.Vector(xx,0,zz),1e-6),('position anchor not inside occurrence',n)
  dims=[((55,211),(275,211)),((105,202),(225,202)),((290,25),(290,185)),((55,397),(105,397)),((225,397),(275,397)),((302,285),(302,325))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r)
   d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  crosses=[check_cross(p,xy) for xy in [(390,105),(380,283)]]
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
  for x,y in [(130,238),(115,280),(210,274),(373,278),(394,277),(407,282)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(150,300),(130,289)]:assert frac(x,y)<.055,('fastener or void hatched',x,y)
  for n,t,b,e,k,view in anchors:assert ink(t),'masked dot'
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':8,'dimension_lines':len(dims),'center_crosses':2,'section_hatching':True,'embedded_glyph_heights_mm':font_check(p.parent,p)}
 e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0112.step';pdf=ROOT/'SPURV-0112.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('shaft_short','groove_shift','seat_shift','pulley_shift','bush_shift','spacer_missing','spacer_swap','spacer_shift','ring_missing','ring_swap'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('hatched_shaft','missing_bush_hatch','wrong_length','reverse_cut','wrong_position','wrong_note','wrong_section_ref','wrong_section_size'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,93,181,98.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(124,59,126,61),lambda p:check_pdf(p,a,g),'dot masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='a3744dac003a5fb0f31d296c1c96ac718adaeb6bcfa1bef0aaff3ad8034bd707'
if __name__=='__main__':main()
