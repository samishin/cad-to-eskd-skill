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
 assert a.name=='SPURV_0125' and set(d)==set(NAMES),'XCAF occurrence names/count'
 assert len(a.toCompound().Solids())==3 and len(cq.importers.importStep(str(path)).val().Solids())==3,'flat count'
 q=math.pi;B=[(0,90,0,64,0,6),(15,75,20,26,6,50),(44,50,26,52,6,36)]
 V=[(90*64-4*q*4**2)*6,(60*44-2*q*5**2)*6,26*30*6/2]
 C=[[(4,x,y,0,6) for x,y in [(10,10),(80,10),(10,54),(80,54)]],[(5,x,z,20,26) for x,z in [(27,32),(63,32)]],[]]
 records={}
 for i,n in enumerate(NAMES):
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1,'one valid solid'
  assert eq(bounds(sh),B[i]),('bounds',n,bounds(sh),B[i]);assert near(sh.Volume(),V[i],1e-4),('volume',n)
  cy=[];planes=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();bb=f.BoundingBox()
    if i==0:assert abs(c.Axis().Direction().Z())>.999999,'base axis';cy.append((c.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
    elif i==1:assert abs(c.Axis().Direction().Y())>.999999,'upright axis';cy.append((c.Radius(),loc.X(),loc.Z(),bb.ymin,bb.ymax))
    else:raise AssertionError('rib cylinder')
   else:assert f.geomType()=='PLANE','non planar/cylinder';planes.append(f)
  assert len(cy)==len(C[i]) and all(eq(x,y) for x,y in zip(sorted(cy),sorted(C[i]))),('cylinder address',n,cy)
  assert len(planes)==(5 if i==2 else 6),'planar surfaces'
  if i==2:
   expect=[(6*26,0,0,-1),(6*30,0,-1,0),(390,-1,0,0),(390,1,0,0),(6*math.hypot(26,30),0,30/math.hypot(26,30),26/math.hypot(26,30))]
   act=[(f.Area(),*f.normalAt().toTuple()) for f in planes]
   assert all(sum(eq(v,w) for v in act)==1 for w in expect),'true rib planes'
  records[n]={'bbox_mm':bounds(sh),'volume_mm3':sh.Volume(),'cylinders':cy,'position':i+1}
 inter={}
 for n,m in itertools.combinations(d,2):
  v=d[n].intersect(d[m]).Volume();assert v<1e-5,('overlap',n,m);inter[n+' '+m]=v
 contacts={}
 for n,m,k,c,area in [(NAMES[0],NAMES[1],2,6,360),(NAMES[0],NAMES[2],2,6,156),(NAMES[1],NAMES[2],1,26,180)]:
  def get(n):
   z=[f for f in d[n].Faces() if f.geomType()=='PLANE' and near(bounds(f)[2*k],c) and near(bounds(f)[2*k+1],c)]
   assert len(z)==1,'face contact address';return z[0]
  ar=get(n).intersect(get(m)).Area();assert near(ar,area),'actual contact face area';contacts[n+' '+m]=ar
 for x in range(16,75):
  p=cq.Vector(x,20,6);assert all(d[n].Solids()[0].isInside(p,1e-6) for n in NAMES[:2]),'weld contact 3D'
 return a,{'occurrences':records,'quantities':dict(Counter(x['position'] for x in records.values())),'pairwise_overlap_mm3':inter,'actual_contact_area_mm2':contacts,'weld_front_contact_mm':{'x':[15,75],'y':20,'z':6,'length':60},'weld_bead_modeled':False}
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
  assert textclip(p,(40,36,110,44))=='СПУРВ.0125СБ' and textclip(p,(21,36,25,44))=='А2','documentation designation or format'
  assert textclip(p,(110,36,173,44))=='Сборочныйчертёж','documentation name'
  assert textclip(p,(110,28,173,36))=='Документация' and textclip(p,(110,52,173,60))=='Детали','sections'
  rows=[(60,1,'Основание'),(68,2,'Стойка'),(76,3,'Ребро')]
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def inkfrac(rect):
   x0,y0,x1,y1=[round(q*U*2) for q in rect]
   return sum(buf[y*pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))/((x1-x0)*(y1-y0))
  for y,pos,name in rows:
   assert textclip(p,(33,y,39,y+8))==str(pos),'spec position'
   assert textclip(p,(41,y,109,y+8))==f'СПУРВ.0125.{pos:03d}' and textclip(p,(111,y,172,y+8))==name,'spec designation/name'
   assert textclip(p,(174,y,182,y+8))==str(g['quantities'][pos])==str(1),'spec count'
   assert inkfrac((35,y+2,38,y+6.6))>.006 and inkfrac((176,y+2,180,y+6.6))>.006,'spec position or quantity masked'
 with open(csvpath,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 assert r==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(pos),'Детали',f'СПУРВ.0125.{pos:03d}',name,'1'] for y,pos,name in rows],'CSV'
 return {'separate_A4':True,'three_positions':True,'three_occurrences':True,'form2':check}
def font_check(doc,p):
 fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]]
 assert len(m)==1,'embedded osifont-italic'
 tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder()
 result={}
 for tr in p.get_texttrace():
  text=''.join(chr(c[0]) for c in tr['chars'])
  if text not in ('А-А','Б-Б','90*','50*','64*','70±0,1','36±0,1'):continue
  vals=[]
  for c in tr['chars']:
   if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
    g=tt['glyf'][order[c[1]]];vals.append((g.yMax-g.yMin)/upm*tr['size']/U)
  assert vals
  result[text]=vals
 assert set(result)=={'А-А','Б-Б','90*','50*','64*','70±0,1','36±0,1'},('font witnesses',result)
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
  for t in ('А-А','Б-Б','90*','50*','64*','70±0,1','44±0,1','36±0,1','27±0,1','32±0,1','4отв.⌀8±0,1','2отв.⌀10±0,1','Условныйшовмеждупоз.1и2толькоспереднейстороны.','Шовнавсейпрямойлинии контакта.'.replace(' ',''),'Соединенияребрасоснованиемистойкойнеопределены.','Учебноезадание.Недляпроизводства.'):assert t in tx,('text',t)
  assert 'Техническиетребования' not in tx
  thick=lines(p,.49,.68);thin=lines(p,.18,.3);arrows=[];dots=[]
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
  for t in [(159,183),(159,350)]:arrow_at(t,(-1,0))
  for t in [(57,237),(267,237)]:arrow_at(t,(0,-1))
  anchors=[('P1_BASE',(77,144),(50,164),(32,164),1,(6,0,3)),('P2_UPRIGHT',(207,104),(240,72),(258,72),2,(71,20,23)),('P3_RIB',(438,117),(512,101),(536,101),3,(47,34,16.5))]
  assert len(dots)==3,'three occurrence dots'
  for n,t,b,e,k,xyz in anchors:
   assert any(math.dist(q[:2],t)<.06 and near(q[2],1.2,.06) for q in dots),'dot'
   assert exact(t,b,thin) and exact(b,e,thin),'position leader'
   x0,x1=sorted((b[0],e[0]));assert textclip(p,(x0-.2,b[1]-7,x1+.2,b[1]-.5))==str(k),('position',n)
   sh=next(ch for ch in a.children if ch.name==n).toCompound().Solids()[0]
   assert sh.isInside(cq.Vector(*xyz),1e-6),('position anchor not inside occurrence',n)
  dims=[((65,170),(245,170)),((50,50),(50,150)),((48,187),(48,315)),((85,330),(225,330)),((65,341),(85,341)),((260,207),(260,295)),((275,295),(275,315)),((119,40),(191,40)),((65,30),(119,30)),((260,86),(260,150))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r)
   d=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-d[0],-d[1]));arrow_at(r,d)
  for tip,bend,end in [((85+8/math.sqrt(2),207-8/math.sqrt(2)),(105,181),(144,181)),((191+10/math.sqrt(2),86-10/math.sqrt(2)),(211,64),(249,64))]:
   assert exact(tip,bend,thin) and exact(bend,end,thin),'hole leader';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  # Weld leader on the one physically confirmed boundary, one-sided arrow,
  # actual vector triangle equal to text cap height (3.5 mm), sign above shelf.
  tip=(155,138);bend=(270,160);end=(353,160)
  assert exact(tip,bend,thin) and exact(bend,end,thin),'weld contact leader'
  assert textclip(p,(272,154,307,161))=='ГОСТ5264-80-Т1-' and textclip(p,(311,154,315,161))=='4','weld type/leg/face side'
  x=307.51;y=158.5
  for l,r in [((x,y),(x,y-3.5)),((x,y-3.5),(x+3.5,y)),((x+3.5,y),(x,y))]:assert exact(l,r,thin),'right-angle weld leg symbol'
  dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);dx/=m;dy/=m;base=(tip[0]-2.9*dx,tip[1]-2.9*dy)
  exp=[tip,base,(base[0]-.85*dy,base[1]+.85*dx)];other=(base[0]+.85*dy,base[1]-.85*dx)
  assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),'single-sided arrow'
  assert not any(any(math.dist(tip,v)<.065 for v in vv) and any(math.dist(other,v)<.065 for v in vv) for vv in arrows),'bilateral weld arrow'
  crosses=[check_cross(p,xy) for xy in [(119,86),(191,86),(85,207),(225,207),(85,295),(225,295)]]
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
  for x,y in [(376,141),(414,70),(376,261),(461,236)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(431,116),(445,129)]:assert frac(x,y)<.055,('longitudinal rib should not hatch',x,y)
  for n,t,b,e,k,xyz in anchors:assert ink(t),'masked dot'
  pp=[(95+120*k/100,138) for k in range(1,100)]
  assert all(any(dist(q,l,r)<.06 for l,r in candidates(q)) for q in pp),'actual front contact thick line'
  assert sum(map(ink,pp))/len(pp)>.97,'masked welded contact'
  for a0,b0 in [(tip,bend),(bend,end),((307.51,155),(311.01,158.5))]:
   pp=[(a0[0]+(b0[0]-a0[0])*k/20,a0[1]+(b0[1]-a0[1])*k/20) for k in range(1,20)]
   assert sum(map(ink,pp))/len(pp)>.85,'masked weld leader or triangle'
  e={'HLR_samples':[len(q) for q in allpts],'position_dots':3,'dimension_lines':len(dims),'center_crosses':6,'longitudinal_rib_unhatched':True,'transverse_rib_hatched':True,'weld_single_sided_arrow':True,'weld_address_and_triangle_checked':True,'embedded_glyph_heights_mm':font_check(p.parent,p)}
 e.update(check_spec(spec or ROOT/'specification.pdf',csvpath or ROOT/'specification.csv',g));return e
def reject(f,label):
 try:f()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0125.step';pdf=ROOT/'SPURV-0125.pdf';spec=ROOT/'specification.pdf';csvpath=ROOT/'specification.csv'
 a,g=check_model(step);e=check_pdf(pdf,a,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for label in ('base_length','base_thickness','base_hole_missing','base_hole_shift','base_hole_dia','upright_width','upright_thickness','upright_height','upright_y','upright_gap','upright_hole_shift','upright_hole_missing','upright_hole_dia','rib_offset','rib_foot','rib_height','rib_thickness','rib_missing','names_swap'):
   p=t/(label+'.step');make_model(p,label);neg.append(reject(lambda:check_model(p),label))
  for label in ('wrong_longitudinal_rib_hatch','missing_rib_hatch','wrong_length','bad_section_direction','wrong_position','wrong_note','small_label','missing_weld','weld_wrong_address','weld_wrong_type','weld_wrong_leg','weld_wrong_side','weld_double_arrow','weld_bad_symbol'):
   p=t/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,a,g),label))
  for label in ('wrong_name','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_wrong_designation','form2_missing_count','form2_wrong_count','form2_org_placeholder','form2_fake_version'):
   p=t/(label+'.pdf');specification(p,label);neg.append(reject(lambda:check_spec(p,csvpath,g),label))
  for src,rect,check,label in [(spec,(175,69,181,74.5),lambda p:check_spec(p,csvpath,g),'quantity masked'),(pdf,(206,103,208,105),lambda p:check_pdf(p,a,g),'dot masked'),(pdf,(307,154,311.5,159),lambda p:check_pdf(p,a,g),'weld symbol masked')]:
   p=t/(label+'.pdf')
   with fitz.open(str(src)) as ds:
    ds[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);ds.save(str(p))
   neg.append(reject(lambda:check(p),label))
  for n,fun,source in [('assembly',lambda p:render(step,p),pdf),('specification',specification,spec),('csv',spec_csv,csvpath)]:
   p=t/(n+'.tmp');fun(p);assert sha(p)==sha(source),('rerender',n)
 result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'sha256':{p.name:sha(p) for p in (step,pdf,spec,csvpath,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
REQHASH='76bbd49ae12c84d0c7370566fd2855d242e05271423ef54c116d6946c360d3b3'
if __name__=='__main__':main()
