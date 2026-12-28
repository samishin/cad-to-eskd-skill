from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,G,A,B,C,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def volume(s):p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);return p.Mass(),er
def aw(w,h,rs):return w*h-(1-math.pi/4)*sum(r*r for r in rs)
def theoretical():
 a1=aw(36,24,[4,6,3,5]);a2=aw(42,30,[7,9,6,8])
 return math.pi*(50*33*12+37*23*8)-a1*20-(a2-a1)*4-math.pi*(3**2*9+5**2*3+2.5**2*8+4.5**2*4+2.5**2*10+4**2*2+2**2*24)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='b4581808787aad028935eaa73fcdd099f0e9dbdfaf7f6fa4fdd9847353aaea7a' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid'
 els=[];epoints=[]
 for e in s.Edges():
  if e.geomType()=='ELLIPSE':
   q=e._geomAdaptor().Ellipse();a,b=q.MajorRadius(),q.MinorRadius();cx,cy,z=q.Location().Coord();xd=q.XAxis().Direction().Coord();nd=q.Axis().Direction().Coord()
   assert abs(abs(xd[0])-1)<1e-8 and abs(xd[1])<1e-8 and abs(abs(nd[2])-1)<1e-8,'actual ellipse axis direction'
   p=[e.positionAt(i/64).toTuple() for i in range(64)]
   assert all(abs(((x-cx)/a)**2+((y-cy)/b)**2-1)<1e-7 and abs(zz-z)<1e-7 for x,y,zz in p),'ellipse points not on analytic equation'
   assert max(x for x,y,z in p)-min(x for x,y,z in p)>1.99*a and max(y for x,y,z in p)-min(y for x,y,z in p)>1.99*b
   els.append((a,b,cx,cy,z));epoints.append(len(p))
 ex=[(50,33,0,0,0),(50,33,0,0,12),(37,23,2,-1,12),(37,23,2,-1,20)]
 assert len(els)==4 and all(any(eq(a,e) for a in els) for e in ex),'true ellipses, semi-axes, centres and z levels'
 cy=[];planes=[];extr=[]
 for f in s.Faces():
  g=f.geomType();b=f.BoundingBox();q=f._geomAdaptor();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();assert abs(a.Direction().Z())>.999999,'cylinder direction'
   cy.append((c.Radius(),a.Location().X(),a.Location().Y(),b.zmin,b.zmax,f.Area()))
  elif g=='PLANE':planes.append((*bb,f.Area()))
  elif g=='EXTRUSION':extr.append(bb)
  else:raise AssertionError(('unexpected surface',g))
 assert len(extr)==2 and all(any(eq(a,e) for a in extr) for e in [(-50,50,-33,33,0,12),(-35,39,-24,22,12,20)]),'true extrusion bounds'
 # Physical quarter cylinders and actual address of every corner/height.
 exp=[]
 for h,z0,z1,rads,centres in [(16,4,20,[4,6,3,5],[(-10,-6),(16,-4),(19,11),(-9,9)]),(4,0,4,[7,9,6,8],[(-10,-6),(16,-4),(19,11),(-9,9)])]:
  for r,(x,y) in zip(rads,centres):exp.append((r,x,y,z0,z1,math.pi/2*r*h))
 for r,x,y,z0,z1 in [(3,-42,0,0,9),(5,-42,0,9,12),(2.5,43,-9,0,8),(4.5,43,-9,8,12),(4,0,28,0,2),(2.5,0,28,2,12),(2,-18,-27,0,12),(2,20,24,0,12)]:exp.append((r,x,y,z0,z1,2*math.pi*r*(z1-z0)))
 assert len(cy)==16 and all(any(eq(a,e) for a in cy) for e in exp),'quarter-circle corner/hole/step addresses'
 walls=[(-10,16,-10,-10,4,20,416),(22,22,-4,11,4,20,240),(-9,19,14,14,4,20,448),(-14,-14,-6,9,4,20,240),
 (-10,16,-13,-13,0,4,104),(25,25,-4,11,0,4,60),(-9,19,17,17,0,4,112),(-17,-17,-6,9,0,4,60),
 (-17,25,-13,17,4,4,aw(42,30,[7,9,6,8])-aw(36,24,[4,6,3,5])),
 (-47,-37,-5,5,9,9,math.pi*(25-9)),(38.5,47.5,-13.5,-4.5,8,8,math.pi*(4.5**2-2.5**2)),(-4,4,24,32,2,2,math.pi*(16-6.25))]
 for e in walls:assert any(eq(a,e) for a in planes),('addressed wall/floor',e)
 # Independent classification along true ellipses, excluding nearby holes.
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for cx,cy0,a,b,z in [(0,0,50,33,6),(2,-1,37,23,16)]:
  for i in range(16):
   t=2*math.pi*(i+.33)/16;x=a*math.cos(t);y=b*math.sin(t)
   assert ins(cx+x*.999,cy0+y*.999,z) and not ins(cx+x*1.001,cy0+y*1.001,z),'analytic ellipse mid-surface probe'
 for x,y in ((-42,0),(43,-9),(0,28),(-18,-27),(20,24)):
  assert all(not ins(x,y,z) for z in (.1,5,11.9)),'through hole blocked'
 for x,y in ((24,0),(-16,0),(0,16),(0,-12)):
  assert not ins(x,y,3.9) and ins(x,y,4.1),'window step floor'
 v,err=volume(s);assert abs(v-theoretical())<1e-4 and abs(s.Volume()-theoretical())<1e-5,('independent volume',v,theoretical())
 f,g,a,b,c=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b,c)];assert loops==[3,3,3] and [len(q['full']['sharp']) for q in (a,b,c)]==[37,38,44]
 return s,{'faces':len(s.Faces()),'analytic_ellipse_edges':els,'ellipse_points_checked':sum(epoints),'extrusion_bounds':extr,'window_corner_and_hole_cylinders':cy,'addressed_wall_and_floor_planes':len(walls),'volume_mm3':v,'formula_mm3':theoretical(),'occt_error':err,'cadquery_default_volume_mm3':s.Volume(),'section_loops':loops,'full_HLR_edges':[37,38,44]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 from pdf_roughness_witness import check_general_finish
 check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
  ms=[('100±0,2',145,18),('66±0,2',27,96),('74±0,2',149,173),('46±0,2',264,98),('О',140,89),('X',162,93),('Y',141,79),('1',50.5,74),('2',241.5,129),('3',166,35),('4',84,145),('5',209.5,37),('Окно 1',166.5,85),('Окно 2',523,109),('Э2',232,58),('Э1',54.5,45),('О',435,89),('X',459,93),('Y',437,113),('12±0,1',31,219),('20±0,1',252,211),('Гл. 4±0,1',162,240),('Гл. 3±0,1',43,187),('Гл. 2±0,1',541,236),('Гл. 4±0,1',269,271),('Ra 3,2',502,241),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.5)
  for t,x,y in [('А',37,105),('А',253,105),('В',37,123),('В',253,123),('Б',157,25),('Б',157,166),('Г',441,15),('Г',299,224),('А-А',145,184),('Б-Б',441,184),('В-В',145,262)]:mark(t,x,y,7)
  tables=[([40,71,101,131,161,191,221,251,282],331,[('Окно','X-','X+','Y-','Y+','R--','R+-','R++','R-+'),('1','-14','22','-10','14','4','6','3','5'),('2','-17','25','-13','17','7','9','6','8')]),
   ([334,365,395,425,455,487.5,525,567],263,[('Отв.','X','Y','d','D','Сторона','Разрез','Допуск d'),('1','-42','0','6','10','верх','А-А','±0,05'),('2','43','-9','5','9','верх','В-В','±0,05'),('3','0','28','5','8','низ','Б-Б','±0,05'),('4','-18','-27','4','-','-','-','±0,05'),('5','20','24','4','-','-','-','±0,05')]),
   ([47,95,145],369,[('Эллипс','Xц','Yц'),('Э1','0','0'),('Э2','2','-1')])]
  for xs,y,rows in tables:
   for j,row in enumerate(rows):
    for i,t in enumerate(row):mark(t,xs[i],y+9*j,3.3)
  for t,y in [('1. Координаты от О. X, Y, R и D: ±0,1 мм.',316),('2. R-- — угол X-, Y-; другие знаки аналогично.',321.5),('3. d и D — диаметры; d — сквозные отверстия.',327),('4. Ra 1,6 — стенки обоих контуров окна.',332.5),('5. Неуказанные ±0,2 мм, углы ±1°.',338),('6. Полуоси эллипсов параллельны X, Y.',343.5),('7. Учебная геометрия. Посадки не подтверждены.',349),('8. Не для производства.',354.5)]:mark(t,415,y,3.1)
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
  for a,b in [((520.25,16),(524,22)),((524,22),(530.75,10.3)),((530.75,10.3),(560,10.3))]:assert exact(a,b,general),'general roughness 1.5x vector sign'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  nums=[(45,245,21),(75,223,176)]
  for a,b,y in nums:assert exact((a,y),(b,y),thin);arrow((a,y),(-1,0));arrow((b,y),(1,0))
  vds=[(30,31,163),(267,53,145),(34,207,231),(255,191,231)]
  for x,a,b in vds:
   assert exact((x,a),(x,b),thin),('dimension',x,a,b);arrow((x,a),(0,-1));arrow((x,b),(0,1))
  for x in (37,253):
   for y in (97,115):arrow((x,y),(0,-1))
  for y in (27,166):arrow((145,y),(-1,0))
  arrow((290,217),(0,-1))
  leads=[(F((-42,0)),(56,76)),(F((43,-9)),(235,132)),(F((0,28)),(158,38)),(F((-18,-27)),(90,147)),(F((20,24)),(203,40)),
   (F((22,3)),(177,88)),(G((25,-3)),(508,112)),(F((2+37/math.sqrt(2),-1+23/math.sqrt(2))),(218,60)),(F((-50/math.sqrt(2),33/math.sqrt(2))),(61,48)),
   (A((23.5,4)),(180,242)),(A((-37,9)),(59,190)),(B((32,2)),(523,238)),(C((38.5,8)),(253,274)),(B((16,4)),(492,245))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for xx,yy in [([24,56,86,116,146,176,206,236,266,298],[325,334,343,352]),([318,350,380,410,440,470,505,545,589],[257,266,275,284,293,302,311]),([24,70,120,170],[363,372,381,390])]:
   for x in xx:assert exact((x,yy[0]),(x,yy[-1]),thin)
   for y in yy:assert exact((xx[0],y),(xx[-1],y),thin)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,g,a,b,c=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(g,G),(a['full'],A),(b['full'],B),(c['full'],C)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B),(c,C)]]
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
  # Independent exact ellipse formula samples on printed outer/inner ellipse: no circular approximation.
  for cx,cy,aa,bb,fn in [(0,0,50,33,F),(0,0,50,33,G),(2,-1,37,23,F)]:
   for i in range(32):
    th=2*math.pi*i/32;q=fn((cx+aa*math.cos(th),cy+bb*math.sin(th)))
    assert any(dist(q,a,b)<.08 for a,b in candidate(q)) and ink(q,2),('ellipse raster/vector anchor',q)
  def frac(x,y):return sum(ink((x+i*.3,y+j*.3),0) for i in range(10) for j in range(10))/100
  for x,y in [(86,215),(202,218),(399,206),(482,214),(91,292),(194,293)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(138,202),(138,226),(434,204),(434,226),(138,284),(138,307),(59,217),(496,220)]:assert frac(x,y)<.065,('void hatched',x,y)
  crosses=[check_cross(p,pt) for pt in [(145,97),(441,96)]+[fn((x,sg*y)) for x,y,*_ in R['nominal']['holes'] for fn,sg in ((F,1),(G,-1))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'linear_dims':len(nums)+len(vds),'leader_addresses':len(leads),'analytic_ellipse_raster_anchors':96,'table_cells':84,'section_cap_mm':7,'dimension_cap_mm':3.5,'centre_crosses':12,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0139.step';pdf=ROOT/'SPURV-0139.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  labels=['outer_a','outer_b','outer_cx','outer_cy','outer_h','outer_rotated','boss_a','boss_b','boss_cx','boss_cy','boss_h']
  labels += [f'win{i}_{j}' for i in (1,2) for j in ('x0','x1','y0','y1','r1','r2','r3','r4','swapR','shift')]+['win2_depth']
  labels += [f'h{i}_{j}' for i in (1,2,3,4,5) for j in ('x','y','r')]+[f'h{i}_{j}' for i in (1,2,3) for j in ('cb','depth','side')]
  for label in labels:
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('outer_a','outer_b','boss_a','boss_b','swap_holes','small_label','base_h','total_h','window_depth','cb1','cb3','cb2','step_ra','win_r_table','hole_address','hole_side','boss_center_table','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  ex=F((50/math.sqrt(2),33/math.sqrt(2)))
  for label,box in [('masked_table',(188,337,194,343)),('fake_org',None),('fake_divider',None),('masked_ellipse',(ex[0]-2,ex[1]-2,ex[0]+2,ex[1]+2))]:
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
