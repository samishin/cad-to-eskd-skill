from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,G,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def volume(s):p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);return p.Mass(),er
def theoretical():
 return 62*72*26+50*72*35+math.pi*(7.5**2*10+8**2*8-3**2*33-5**2*3-4**2*39-6**2*4)+34*6*9-(42*36*14+30*25*5+36*35*21+20*20*5+14*6*8)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='ee9476ad152dbdfee9f3a01ec4de2d193e372b41add7a26b0402f9564018c8aa' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid'
 cy=[];planes=[];rv=[]
 for f in s.Faces():
  g=f.geomType();b=f.BoundingBox();q=f._geomAdaptor()
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();assert abs(a.Direction().Z())>.999999,'cylinder direction'
   cy.append((c.Radius(),a.Location().X(),a.Location().Y(),b.zmin,b.zmax))
  else:
   assert g=='PLANE',g
   z=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,f.Area());planes.append(z)
   if b.zmin>25.999 and b.zmax<35.001 and b.zmax-b.zmin>8.999 and b.xmin>20 and b.xmax<60:
    rv.append([v.Center().toTuple() for v in f.Vertices()])
 ex=[(7.5,15,8,26,36),(3,15,8,0,33),(5,15,8,33,36),(8,95,64,35,43),(4,95,64,0,39),(6,95,64,39,43)]
 assert len(cy)==len(ex) and all(any(eq(a,e) for a in cy) for e in ex),'boss/hole address, diameter, z range'
 # Each pocket roof and step wall measured independently from actual planes; channel visible boundaries exclude tool overlaps.
 ex_p=[(0,0,0,72,0,26,1872),(112,112,0,72,0,35,2520),(62,62,0,72,26,35,648),(0,112,0,0,0,35,3362),(0,112,72,72,0,35,3362),
 (10,52,18,54,14,14,762),(16,46,23,48,19,19,750),(66,102,20,55,21,21,860),(74,94,26,46,26,26,400),(52,66,33,39,8,8,84),
 (52,52,18,54,0,14,456),(10,10,18,54,0,14,504),(10,52,18,18,0,14,588),(10,52,54,54,0,14,588),
 (66,66,20,55,0,21,687),(102,102,20,55,0,21,735),(66,102,20,20,0,21,756),(66,102,55,55,0,21,756),
 (16,46,23,23,14,19,150),(16,46,48,48,14,19,150),(16,16,23,48,14,19,125),(46,46,23,48,14,19,125),
 (74,94,26,26,21,26,100),(74,94,46,46,21,26,100),(74,74,26,46,21,26,100),(94,94,26,46,21,26,100),
 (52,66,33,33,0,8,112),(52,66,39,39,0,8,112)]
 for e in ex_p:assert any(eq(a,e) for a in planes),('missing physical addressed plane',e)
 th=math.radians(25);co,si=math.cos(th),math.sin(th);local=[]
 for vv in rv:
  q=[((x-39)*co+(y-49)*si,-(x-39)*si+(y-49)*co,z) for x,y,z in vv]
  local.append(tuple(v for k in range(3) for v in (min(p[k] for p in q),max(p[k] for p in q))))
 expected=[(-17,17,-3,-3,26,35),(-17,17,3,3,26,35),(-17,-17,-3,3,26,35),(17,17,-3,3,26,35)]
 assert len(local)==4 and all(any(eq(a,e) for a in local) for e in expected),'rib center/length/width/angle/height'
 # Verify continuous open connection and side material, and separate roof depths.
 def inside(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for x in range(48,71):
  assert not inside(x,36,7.9),('communication is blocked',x)
 for x in (53,59,65):
  assert inside(x,36,8.1) and inside(x,32.9,4) and inside(x,39.1,4),'link walls/roof'
 for x,y,h in [(12,30,14),(30,30,19),(68,36,21),(84,36,26)]:
  assert not inside(x,y,h-.1) and inside(x,y,h+.1),'pocket depth probe'
 for x,y in ((15,8),(95,64)):
  for z in (0.1,13,25,32):assert not inside(x,y,z),'through bore blocked'
 v,err=volume(s);assert abs(v-theoretical())<1e-5,('independent volume',v,theoretical())
 f,g,a,b,c,d=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b,c,d)];assert loops==[1,1,2,2]
 assert [len(q['full']['sharp']) for q in (a,b,c,d)]==[36,22,28,28]
 return s,{'faces':len(s.Faces()),'cylinder_addresses':cy,'pocket_plane_addresses_verified':len(ex_p),'rib_local_side_extents':local,'link_visible_mm':[52,66,33,39,8],'volume_mm3':v,'formula_mm3':theoretical(),'occt_error':err,'section_loops':loops,'full_HLR_edges':[36,22,28,28]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
  ms=[('112±0,2',160,18),('72±0,2',25,108),('О',53,31),('X',66,33),('Y',53,50),('1',82,74),('2',131,65),('3',257,129),('4',222,140),('5',181,86),('⌀15±0,1',336,129),('⌀6±0,05',397,149),('⌀10±0,1',397,134),('⌀16±0,1',553,80),('⌀8±0,05',563,58),('⌀12±0,1',562,70),('6',389,173),('7',546,34),('8',420,89),('34±0,2',403,65),('6±0,1',449,60),('25°±1°',439,94),('62±0,1',393,187),('26±0,1',36,254),('35±0,1',280,245),('14±0,1',71,266),('19±0,1',107,261),('8±0,1',161,272),('21±0,1',189,259),('26±0,1',211,254),('9±0,1',464,219),('Ra 3,2',498,286),('10±0,1',32,379),('Гл. 3±0,1',101,365),('8±0,1',182,371),('Гл. 4±0,1',246,363),('Ra 6,3',537,16)]
  for t,x,y in ms:mark(t,x,y,3.5)
  for t,x,y in [('А',40,96),('А',280,96),('В',40,39),('В',280,39),('Г',40,173),('Г',280,173),('Б',138,28),('Б',138,187),('Д',443,22),('Д',313,194),('А-А',160,197),('Б-Б',403,197),('В-В (1:1)',103,356),('Г-Г (1:1)',238,356)]:mark(t,x,y,7)
  rows=[('Эл.','X1','X2','Y1','Y2','Тип','Размеры'),('1','10','52','18','54','Карман','см. А-А'),('2','16','46','23','48','Уступ','см. А-А'),('3','66','102','20','55','Карман','см. А-А'),('4','74','94','26','46','Уступ','см. А-А'),('5','52','66','33','39','Канал','см. А-А'),('6','15','-','8','-','Бобышка','см. В-В'),('7','95','-','64','-','Бобышка','см. Г-Г'),('8','39','-','49','-','Ребро','см. Б-Б')]
  xs=[36,68,108,148,188,228,275.5]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,xs[i],297.5+6*j,3.3)
  for t,y in [('1. Координаты от О; глубины от нижней плоскости.',321),('2. Пред. откл. координат ±0,1 мм.',328),('3. Ra 1,6 — стенки сквозных отверстий.',335),('4. Ra 3,2 — донья карманов, уступов и канала.',342),('5. Неуказанные ±0,2 мм, углы ±1°.',349),('6. Учебная геометрия. Не для производства.',356)]:mark(t,435,y,3.1)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  thick=[];thin=[];general=[];arrows=[];paths=p.get_drawings()
  for z in paths:
   wd=(z.get('width') or 0)/U
   if z['type']=='f' and z.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in z['items'] if o[0]=='l' for q in o[1:]])
   for it in z['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
    if .325<=wd<=.34:general.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  # Old assertion asked both signs to be 1.5x; §2.7 requires bracket local-scale.
  from pdf_roughness_witness import check_general_finish
  check_general_finish(path)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  nums=[(48,272,21),(331,455,190)]
  for a,b,y in nums:assert exact((a,y),(b,y),thin);arrow((a,y),(-1,0));arrow((b,y),(1,0))
  vds=[(28,36,180),(39,228,280),(283,210,280),(74,252,280),(110,242,280),(164,264,280),(192,238,280),(214,228,280),(467,210,228),(35,374,384),(185,367,375)]
  for x,a,b in vds:
   assert exact((x,a),(x,b),thin),('dimension',x,a,b);arrow((x,a),(0,-1));arrow((x,b),(0,1))
  for x in (40,280):
   for y,dy in ((108,1),(52,1),(164,-1)):arrow((x,y),(0,dy))
  for y in (28,187):arrow((126,y),(-1,0))
  arrow((307,205),(0,1))
  leads=[(F((10,-30)),(77,77)),(F((32,-23)),(125,68)),(F((102,-42)),(251,132)),(F((84,-46)),(216,143)),(F((59,-33)),(175,89)),
   (G((15,15.5)),(350,131)),(G((15,11)),(380,151)),(G((15,13)),(378,137)),(G((95,56)),(537,83)),(G((95,60)),(547,60)),(G((95,58)),(545,72)),
   (G((15,8)),(380,175)),(G((95,64)),(540,36)),(G((39,49)),(412,92)),(C((20,33)),(82,367)),(D((-89,39)),(225,365))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  # True rib length/width annotation vectors and angle arc.
  aa=math.radians(25);u=(math.cos(aa),-math.sin(aa));n=(-u[1],u[0]);o=(409,82)
  Q=lambda a,b:(o[0]+u[0]*a+n[0]*b,o[1]+u[1]*a+n[1]*b)
  for a,b,dr in [(Q(-34,-15),Q(34,-15),u),(Q(44,-6),Q(44,6),n)]:
   assert exact(a,b,thin),'rotated true dimension line';arrow(a,(-dr[0],-dr[1]));arrow(b,dr)
  st=(433,82);en=(409+24*math.cos(aa),82-24*math.sin(aa));assert any(abs((r.get('width') or 0)/U-.22)<.025 and any(i[0]=='c' and math.dist((i[1].x/U,i[1].y/U),st)<.08 and math.dist((i[4].x/U,i[4].y/U),en)<.08 for i in r['items']) for r in paths),'rib angle arc'
  arrow(st,(0,1));arrow(en,(-math.sin(aa),-math.cos(aa)))
  # Grid and actual STEP projection sample checks.
  for x in (24,48,88,128,168,208,248,303):assert exact((x,294),(x,348),thin)
  for y in range(294,349,6):assert exact((24,y),(303,y),thin)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,g,a,b,c,d=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(g,G),(a['full'],A),(b['full'],B)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B),(c,C),(d,D)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q):
   i,j=[math.floor(k/5) for k in q]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,q in enumerate(allpts):assert q and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in q),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for q in allpts:assert sum(map(ink,q))/len(q)>.97,'raster contour'
  def frac(x,y):return sum(ink((x+i*.3,y+j*.3),0) for i in range(10) for j in range(10))/100
  for x,y in [(56,240),(175,245),(340,238),(404,238),(54,395),(225,390)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(88,269),(145,270),(198,265),(385,265),(61,396),(199,393)]:assert frac(x,y)<.065,('void hatched',x,y)
  crosses=[check_cross(p,pt) for pt in ((78,52),(238,164),(361,164),(521,52))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'linear_dims':len(nums)+len(vds)+2,'leader_addresses':len(leads),'true_rib_angle':25,'table_cells':63,'section_cap_mm':7,'dimension_cap_mm':3.5,'centre_crosses':4,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0136.step';pdf=ROOT/'SPURV-0136.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('length','width','step_x','left_height','right_height','pocket1_x','pocket1_y','pocket1_depth','inner1_x','inner1_y','inner1_depth','pocket2_x','pocket2_y','pocket2_depth','inner2_x','inner2_y','inner2_depth','link_y','link_width','link_depth','missing_link','rib_angle','rib_width','rib_length','rib_center','boss1_x','boss1_y','boss1_r','boss1_h','boss1_hole','boss1_cb','boss1_cb_depth','boss2_x','boss2_y','boss2_r','boss2_h','boss2_hole','boss2_cb','boss2_cb_depth'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('length','width','swap_labels','boss1','hole1','cb1','boss2','hole2','cb2','rib_length','rib_width','rib_angle','small_label','step','left_h','right_h','depth1','inner1','link_depth','depth2','inner2','rib_h','base_ra','rough_scale','table_address','boss1_h','cb1_depth','boss2_h','cb2_depth','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(65,307,72,312)),('fake_org',None),('fake_divider',None),('masked_link',(151,262,181,279))]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
