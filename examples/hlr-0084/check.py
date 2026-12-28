"""Independent feature address, vector and raster verification; deliberate false fixtures."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='85a5a1c2215bccf19679cef2f91eed5e7258d776dd488a9d82aecfc409474320','requirements changed without new audit'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1,'transfer roots'
 s=roots[0];assert s.isValid() and len(s.Solids())==1,'one valid solid';b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,64,0,56)),'bbox'
 cyl=[];cones=[];planes=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox()
  if g=='CYLINDER':
   c=q.Cylinder();d=c.Axis().Direction();lo=c.Axis().Location()
   if abs(d.X())>.999999:cyl.append((0,c.Radius(),lo.Y(),lo.Z(),b.xmin,b.xmax))
   elif abs(d.Z())>.999999:cyl.append((2,c.Radius(),lo.X(),lo.Y(),b.zmin,b.zmax))
   else:raise AssertionError('unexpected cylinder axis')
  elif g=='CONE':
   c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord()))
  elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  else:raise AssertionError('unexpected face type')
 ex=[(0,8,32,40,22.5,41.5),(0,10,32,40,58.5,74),(0,12,32,40,74,77.5)]+[(2,4.5,x,y,0,9.5) for x in (10,90) for y in (12,52)]
 assert len(cyl)==len(ex) and all(eq(a,b) for a,b in zip(sorted(cyl),sorted(ex))),'cylinder fit address, centre or depth'
 ce=[(45,x,32,40) for x in (30.5,33.5,68.5,65.5)]+[(45,x,y,5) for x in (10,90) for y in (12,52)]
 assert len(cones)==len(ce) and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'chamfer/countersink address/angle'
 target=[(x,x,13,51,12,56) for x in (22,42,58,78)]+[(a,b,y,y,12,56) for a,b in ((22,42),(58,78)) for y in (13,51)]+[(a,b,13,51,56,56) for a,b in ((22,42),(58,78))]+[(0,100,0,64,0,0),(0,100,0,64,12,12)]
 for p in target:assert any(eq(q,p) for q in planes),('plane missing',p)
 # Independent union volume and analytic cone frusta, not a second run of generator.
 du=lambda r,R,h:math.pi*h*((r*r+r*R+R*R)/3-r*r)
 vol=100*64*12+2*20*38*44-math.pi*(8**2*20+10**2*20+(12**2-10**2)*4+4*4.5**2*12)
 vol-=2*du(8,8.5,.5)+du(10,10.5,.5)+du(12,12.5,.5)+4*du(4.5,7,2.5)
 assert near(vol,s.Volume(),1e-3),'volume'
 f,t,a,b=views(s);assert len(a['section'])==32 and len(b['section'])==16 and len(a['full']['sharp'])==41 and len(b['full']['sharp'])==22,'section topology'
 return s,{'faces':len(s.Faces()),'cylinders':cyl,'cones':cones,'checked_planes':len(target),'volume_mm3':s.Volume(),'formula_mm3':vol,'section_edges':[32,16],'full_section_edges':[41,22]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
 from pdf_roughness_witness import check_general_finish
 check_general_finish(path)
 with fitz.open(str(path)) as d:
  assert len(d)==1,'one sheet';p=d[0];stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0084',name='Опора вильчатая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  norm=re.sub(r'\s+','',p.get_text());must=['А-А','Б-Б','100±0,2','56±0,2','22±0,1','16±0,1','12±0,1','64±0,2','38±0,1','13±0,1','10±0,1','80±0,1','40±0,1','32±0,1','⌀16H7(+0,018)','⌀20H8(+0,033)','⌀24±0,1','4±0,1','0,5±0,1×45°','4отв.⌀9±0,1','4зенковки⌀14±0,1×90°±1°','Ra1,6','Ra3,2','Ra6,3','⌀0,05В','Соосность⌀24относительнооси⌀20:⌀0,05мм.','Учебноезадание.Недляпроизводства.']
  assert all(q in norm for q in must),[q for q in must if q not in norm];assert norm.count('20±0,1')==2,'ear width count'
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((423,8,448,21))=='А-А' and txt((395,193,421,206))=='Б-Б','cut captions'
  assert txt((540,400,588,414))=='','graph 9 unconfirmed, must remain empty'
  assert txt((475,12,499,22))=='4±0,1','counterbore depth address'
  assert txt((348,63.5,370,72.5))=='Ra1,6','left Ra address'
  assert txt((517,50,544,61))=='Ra1,6','right Ra address'
  assert txt((516,104,545,115))=='Ra3,2','counterbore Ra address'
  a1=check_unilateral(p,'⌀16H7',(431.2,73.845),'(+0,018)',(0,-1),upper=True);a2=check_unilateral(p,'⌀20H8',(555.2,74.309),'(+0,033)',(0,-1),upper=True)
  thick=[];thin=[];arrows=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
   for it in dr['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=w<=.62:thick.append(q)
    if .17<=w<=.32:thin.append(q)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph 9 has internal illegal divider'
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
  for tip,direction in [((50,269),(0,-1)),((260,269),(0,-1)),((73,193),(-1,0)),((73,340),(-1,0)),((557,83),(0,-1))]:arrow_at(tip,direction)
  leads=[(A((22.25,48.25)),(357,31)),(A((34,32)),(373,72.5)),(A((65,50)),(516,61)),(A((75,28)),(515,115)),(B((59,12)),(488,229)),((245,119),(270,78.5))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  # Exact physical local finish symbols, shelves, text, and original cylindrical BRep addresses.
  finish=[('left',1.6,(345,72.5),(373,72.5),(345,72.5),(34,32,32),8,1),
          ('right',1.6,(516,61),(516,61),(543,61),(65,32,50),10,-1),
          ('counterbore',3.2,(515,115),(515,115),(544,115),(75,32,28),12,1)]
  witnesses=[]
  for ident,val,anchor,el,end,point,r,void_sign in finish:
   x,y=anchor
   seg=[((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]
   assert all(exact(a,b,thin) for a,b in seg),'local roughness sign strokes'
   assert exact(el,end,thin),'local roughness horizontal shelf'
   tip=A((point[0],point[2]));arrow_at(tip,(tip[0]-el[0],tip[1]-el[1]))
   faces=[f for f in s.Faces() if f.geomType()=='CYLINDER' and abs(f._geomAdaptor().Cylinder().Radius()-r)<1e-6 and f.distance(cq.Vertex.makeVertex(*point))<1e-6]
   assert len(faces)==1,'physical same cylindrical surface address'
   x0,y0,z0=point;assert s.isInside(cq.Vector(x0,y0,z0-void_sign*.1),1e-6) and not s.isInside(cq.Vector(x0,y0,z0+void_sign*.1),1e-6),'material and void opposite sides of same physical surface'
   # The upward or downward arrow and all V/bar/shelf lines must be actually visible, not just vector operators under a white mask.
   clip=fitz.Rect(*[q*U for q in (min(x-3,el[0],end[0])-.5,y-8.5,max(x+25,el[0],end[0])+.5,y+.7)])
   pix0=p.get_pixmap(dpi=600,clip=clip,colorspace=fitz.csGRAY,alpha=False);buf0=pix0.samples_mv
   def black0(q):
    xx,yy=round(q[0]*600/25.4)-pix0.x,round(q[1]*600/25.4)-pix0.y
    return any(0<=xx+i<pix0.width and 0<=yy+j<pix0.height and buf0[(yy+j)*pix0.stride+xx+i]<145 for i in (-1,0,1) for j in (-1,0,1))
   checks=0
   for a,b in seg+[(el,end)]:
    for k in (.15,.3,.45,.6,.75,.9):
     pp=tuple(a[j]+k*(b[j]-a[j]) for j in range(2));assert black0(pp),('physical roughness leg/bar/shelf ink missing',ident,pp);checks+=1
   assert abs(el[1]-end[1])<1e-7,'horizontal shelf'
   witnesses.append({'surface':ident,'point_xyz_mm':point,'symbol_anchor_mm':anchor,'shelf_mm':[el,end],'arrow_direction':[(tip[0]-el[0])/math.dist(tip,el),(tip[1]-el[1])/math.dist(tip,el)],'physical_sign_ink_witnesses':checks})
  # The changed leader approaches its original lower wall from inside the through-bore, not hatch.
  for k in (.05,.15,.3,.5,.65,.75):
   xx=403+(373-403)*k;yy=79+(72.5-79)*k;world=((xx-335)/2,32,(143-yy)/2)
   assert not s.isInside(cq.Vector(*world),1e-6),'left roughness leader crosses section material'
  dims=[((53,173),(253,173)),((53,26),(97,26)),((97,26),(137,26)),((137,26),(169,26)),((169,26),(209,26)),((33,31),(33,143)),((268,119),(268,143)),((31,205),(31,333)),((44,231),(44,307)),((44,307),(44,333)),((73,347),(233,347)),((274,229),(274,309)),((274,309),(274,333)),((285,269),(285,333)),((319,63),(319,143)),((433,47),(433,79)),((557,43),(557,83)),((578,39),(578,87)),((359,287),(377,287))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for l,r in [((53,347),(73,347)),((483,22),(491,22))]:
   assert exact((l[0]-5,l[1]),(r[0]+5,r[1]),thin),'short dimension';arrow_at(l,(1,0));arrow_at(r,(-1,0))
  assert exact((433,47),(433,42),thin),'datum derived axis link';assert exact((557,151),(557,83),thin),'coaxiality derived axis link'
  assert exact((511,146.1),(511,151),thin),'base datum link'
  f,t,a,b=views(s);fs=[f,t,a['full'],b['full']]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B])];grid={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
  def candidates(q):i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('true projected edge missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  def frac(x,y):return sum(ink((x+i*.4,y+j*.4),0) for i in range(10) for j in range(10))/100
  for x,y in [(385,35),(465,35),(340,125),(350,258),(400,258)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(389,56),(465,56),(438,92),(365,260),(441,260)]:assert frac(x,y)<.04,('void hatched',x,y)
  crosses=[check_cross(p,top((x,y))) for x in (10,90) for y in (12,52)]
  assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'fit_deviations':[a1,a2],'dimension_lines':len(dims)+2,'leader_addresses':len(leads),'centre_crosses':len(crosses),'stamp':stamp,'local_roughness_witnesses':witnesses}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 from datum_planar_witness import check as datum_check
 step=ROOT/'SPURV-0084.step';pdf=ROOT/'SPURV-0084.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[];volumes={}
 from glyph_locality import local_address,verify_visual
 with fitz.open(str(pdf)) as doc:e['local_glyph_addresses']=local_address(doc[0])
 e['physical_glyph_screen']=verify_visual(pdf)
 with fitz.open(str(pdf)) as doc:e['planar_datum_witness']=datum_check(doc[0],'0084')
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('ear_shift','ear_width','axis_shift','left_dia','bore_swap','cb_depth','chamfer','mount_shift','countersink'):
   p=tmp/(label+'.step');m=make_model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
  for label in ('removed_A','removed_B','caption','gap','reverse_A','swap_fit','left_fit','step_depth','chamfer_size','left_ra','wrong_datum','mount_dia','stamp_divider','stamp_org','general_unscaled','bracket_oversized','general_wrong_value','roughness_old_overlap','roughness_wrong_surface','roughness_reverse_arrow'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
  masked=tmp/'masked_hatch.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (383,33,391,43)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(masked))
  neg.append(reject(lambda:check_pdf(masked,s,g),'masked_hatch'))
  masked_sign=tmp/'masked_roughness_sign.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (342,64.2,351,73.2)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(masked_sign))
  neg.append(reject(lambda:check_pdf(masked_sign,s,g),'masked_roughness_sign'))
  for label in ('glyph_old_40','glyph_old_fit','glyph_old_mount','glyph_wrong_mount_address'):
   gp=tmp/(label+'.pdf');render(step,gp,label)
   def bad():
    check_pdf(gp,s,g)
    with fitz.open(str(gp)) as doc:local_address(doc[0])
   neg.append(reject(bad,label))
   if label!='glyph_wrong_mount_address':
    neg.append(reject(lambda:verify_visual(gp),label+'_physical'))
  masked_label=tmp/'masked_dimension_label.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (386,281,405,286)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(masked_label))
  neg.append(reject(lambda:verify_visual(masked_label),'masked_dimension_label'))
  old=tmp/'datum-old.pdf';render(step,old,'datum_old_orientation')
  def bad_datum(q):
      with fitz.open(str(q)) as doc:datum_check(doc[0],'0084')
  neg.append(reject(lambda:bad_datum(old),'datum_old_orientation'))
  mask=tmp/'datum-mask.pdf'
  with fitz.open(str(pdf)) as doc:
      doc[0].draw_rect(fitz.Rect(*[v*U for v in (509,143.3,513,146.4)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(mask))
  neg.append(reject(lambda:bad_datum(mask),'datum_white_mask'))
  regenerated=tmp/'regenerated.step';rep_pdf=tmp/'regenerated.pdf';make_model(regenerated);q,g2=check_model(regenerated);render(regenerated,rep_pdf);e2=check_pdf(rep_pdf,q,g2);assert abs(q.Volume()-s.Volume())<1e-6 and sha(rep_pdf)==sha(pdf),'reproducibility'
  regen={'pdf_byte_identical':True,'step_byte_identical':sha(regenerated)==sha(step),'step_semantically_rechecked':True,'regenerated_step_sha256':sha(regenerated)}
 report={'status':'educational_verified_only','design_release':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'reproducibility':regen,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
