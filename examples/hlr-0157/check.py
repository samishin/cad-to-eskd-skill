from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,G,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def radial(r,a):a=math.radians(a);return r*math.cos(a),r*math.sin(a)
th=math.pi/9;si,co=math.sin(th),math.cos(th);k=math.tan(th)
def height(x):return 22+k*(x-20)
def proj(x):return co*x+si*height(x)
def theoretical():
 v=0
 for r,a,b in [(55,-math.pi/4,math.pi/12),(65,math.pi/12,7*math.pi/18)]:
  area=(r*r-400)*(b-a)/2;moment=(r**3-8000)*(math.sin(b)-math.sin(a))/3
  v+=(22-20*k)*area+k*moment
 return v-math.pi*16*height(36)/co-math.pi*25*(12+5/math.sqrt(3)/3)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='ee2d2015ed3b90b156bd5194e4341ded70737e2f9dbefec3d5f0e697fff248a0' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid'
 bb=s.BoundingBox();xmax=65*math.cos(math.pi/12)
 assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(20*math.cos(7*math.pi/18),xmax,-55/math.sqrt(2),65*math.sin(7*math.pi/18),0,height(xmax))),'sector extents'
 sectors=[];holes=[];planes=[];cones=[];arcs=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   if abs(v.Z())>.999999:
    assert abs(p.X())<1e-6 and abs(p.Y())<1e-6,'sector center on O'
    ua,ub,va,vb=BRepTools.UVBounds_s(f.wrapped)
    sectors.append((r,math.degrees(ub-ua),b.zmin,b.zmax,f.Area()))
   else:
    assert eq((v.X(),v.Y(),v.Z()),(si,0,-co)),'axis normal to incline'
    t=(height(p.X())-p.Z())/(v.Z()-k*v.X());x=p.X()+t*v.X();y=p.Y()+t*v.Y()
    holes.append((r,x,y,f.Area(),b.zmin,b.zmax))
  elif g=='PLANE':
   v=q.Axis().Direction();p=q.Location();planes.append((v.X(),v.Y(),v.Z(),p.X(),p.Y(),p.Z(),f.Area()))
  elif g=='CONE':
   c=q.Cone();p=c.Apex();v=c.Axis().Direction();cones.append((math.degrees(c.SemiAngle()),c.RefRadius(),p.X(),p.Y(),p.Z(),v.X(),v.Y(),v.Z()))
  else:raise AssertionError(('unexpected surface',g))
 assert len(sectors)==3 and all(any(eq(a[:4],e) for a in sectors) for e in [(20,115,0,22),(55,60,0,height(55)),(65,55,0,height(xmax))]),'true distinct sector spans/radii'
 # actual bottom circular arcs: endpoints and center, not just face UV.
 for e in s.Edges():
  if e.geomType()=='CIRCLE' and abs(e.BoundingBox().zmin)<1e-6 and abs(e.BoundingBox().zmax)<1e-6:
   c=e._geomAdaptor().Circle();p=c.Location()
   assert abs(p.X())<1e-6 and abs(p.Y())<1e-6
   angles=sorted(math.degrees(math.atan2(v.y,v.x)) for v in (e.startPoint(),e.endPoint()))
   arcs.append((c.Radius(),*angles,e.Length()))
 assert len(arcs)==3 and all(any(eq(a[:3],e) for a in arcs) for e in [(20,-45,70),(55,-45,15),(65,15,70)]),'actual bottom arc ends and angular step'
 assert len(holes)==2 and all(any(eq(a[:4],e,3e-4) for a in holes) for e in [(4,36,0,8*math.pi*height(36)/co),(5,45,20,10*math.pi*12)]),'actual through vs blind axes and cylindrical depths'
 tip=5/math.sqrt(3);ap=(45+si*(12+tip),20,height(45)-co*(12+tip))
 assert len(cones)==1 and eq(cones[0],(60,5,*ap,-si,0,co)),'physical blind cone angle/axis/apex'
 assert len(planes)==5
 assert sum(eq(p[:3],(-si,0,co)) and abs(p[5]-height(p[3]))<1e-6 for p in planes)==1,'real inclined top plane'
 assert sum(eq(p[:3],(0,0,1)) and abs(p[5])<1e-6 for p in planes)==1,'bottom plane'
 for ang in (-45,15,70):
  yy,xx=math.sin(math.radians(ang)),math.cos(math.radians(ang))
  assert sum(abs(p[2])<1e-6 and abs(p[0]*xx+p[1]*yy)<1e-6 and abs(p[4]*xx-p[3]*yy)<1e-5 for p in planes)==1,'vertical radial plane through O'
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for phi,rmax in [(-40,55),(-15,55),(10,55),(20,65),(45,65),(65,65)]:
  for r in (21,(20+rmax)/2,rmax-.5):
   x,y=radial(r,phi);assert ins(x,y,.5) and ins(x,y,height(x)-.1) and not ins(x,y,height(x)+.1),'real slope over full sector'
  assert not ins(*radial(rmax+.1,phi),1) and not ins(*radial(19.9,phi),1),'arc bounds'
 for x,y,r,d in ((36,0,4,height(36)/co),(45,20,5,12)):
  for depth in (1,5,d-.1):
   p=(x+si*depth,y,height(x)-co*depth);assert not ins(*p) and ins(p[0],p[1]+r+.1,p[2]),'axial bore witness'
 assert not ins(36+si*(height(36)/co-.01),0,.01*co),'through end at base'
 assert not ins(*((45+si*13,20,height(45)-co*13))) and ins(45+si*(12+tip+.1),20,height(45)-co*(12+tip+.1)),'blind cone terminates'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.2,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b)];assert loops==[2,1],'through split vs blind section'
 return s,{'faces':len(s.Faces()),'sector_cylinders':sectors,'actual_bottom_arcs':arcs,'hole_axes_and_areas':holes,'cone':cones,'planes':planes,'slope_stations':18,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  slope_o=F((65*math.cos(math.pi/12),height(65*math.cos(math.pi/12))))
  ms=[('20°±0,5°',slope_o[0]+24,slope_o[1]-3),('22±0,1',292,78),('R20±0,2',(T(radial(35,-25))[0]+137)/2,T(radial(35,-25))[1]-3),('R55±0,2',(T(radial(72,-25))[0]+211)/2,T(radial(72,-25))[1]-3),('R65±0,2',(T(radial(82,45))[0]+209)/2,T(radial(82,45))[1]-3),('П1',70.5,325.5),('П2',198,194.5),('П3',39.5,158.5),('Конус 120°±1°',475,222.5),('Ra 1,6',463,43),('Ra 6,3',537,17),('О',38,255),('X',59,254)]
  for t,x,y in ms:mark(t,x,y,3.5)
  for x,y,d,l in [(36,0,8,'1'),(45,20,10,'2')]:m=G((proj(x),y));mark(l,m[0]+33,m[1]+10,3.5) if l=='1' else mark(l,m[0]+18,m[1]-11,3.5)
  # Depth rotated 70 degrees along actual hole axis; center of text independently reconstructed.
  pa=B((45,height(45)));pb=B((45+12*si,height(45)-12*co));mid=((pa[0]+pb[0])/2+48.6*co,(pa[1]+pb[1])/2-48.6*si);mark('12±0,1',*mid,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',382,18),('Б-Б',382,146),('А',74,274),('А',185,274),('Б',50,234),('Б',185,234),('Г',161,19),('Г',262,188)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(q.yMax for q in gs)-min(q.yMin for q in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('Отв.','X±0,1','Y±0,1','Диаметр','Глубина','Окончание'),('1','36','0','⌀8±0,1','-','Сквозное'),('2','45','20','⌀10±0,1','По Б-Б','Коническое дно')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[45.5,94,151.5,208,268,345][i],351+9*j,3.3)
  rows=[('Луч','П1','П2','П3'),('Угол','-45°','15°','70°'),('Допуск','±0,5°','±0,5°','±0,5°')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[45.5,94,151.5,208][i],384+9*j,3.3)
  for y,t in [(313,'1. X, Y от О в проекции сверху; Y вверх, X вправо.'),(321,'2. Углы лучей от +X, против часовой стрелки.'),(329,'3. X, Y отверстий — центры входа; оси нормальны к наклону.'),(337,'4. Ra 3,2 — стенки отверстий. Заусенцы удалить.'),(345,'5. Неуказанные ±0,2 мм, углы ±1°.'),(353,'6. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];cubics=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='c' and .17<=wd<=.32:cubics.append(tuple((v.x/U,v.y/U) for v in it[1:]))
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for x,y in [(74,260),(185,260),(50,220),(185,220)]:arrow((x,y),(0,-1))
  arrow(F((54,height(54))),(si,co))
  p0=A((20,22));p1=A((20,0));assert exact((295,p0[1]),(295,p1[1]),thin);arrow((295,p0[1]),(0,-1));arrow((295,p1[1]),(0,1))
  aa=(pa[0]+47*co,pa[1]-47*si);bb=(pb[0]+47*co,pb[1]-47*si);assert exact(aa,bb,thin);arrow(aa,(-si,-co));arrow(bb,(si,co))
  x,y=slope_o;r=36;end=(x+r*co,y-r*si);arrow((x+r,y),(0,1));arrow(end,(-si,-co))
  matching=[c for c in cubics if math.dist(c[0],(x+r,y))<.06 and math.dist(c[-1],end)<.06]
  assert len(matching)==1,'slope arc actual endpoints'
  c=matching[0]
  for i in range(11):
   t=i/10;v=1-t;q=tuple(v**3*c[0][j]+3*v*v*t*c[1][j]+3*v*t*t*c[2][j]+t**3*c[3][j] for j in (0,1));assert abs(math.dist(q,(x,y))-r)<.025
  tip=5/math.sqrt(3);q=(45+12*si,height(45)-12*co);pp=(q[0]+.5*tip*si+2.5*co,q[1]-.5*tip*co+2.5*si)
  leads=[(T(radial(37,-45)),(82,329)),(T(radial(60,15)),(187,198)),(T(radial(36,70)),(50,162)),(T(radial(20,-25)),T(radial(35,-25))),(T(radial(55,-25)),T(radial(72,-25))),(T(radial(65,45)),T(radial(82,45))),(A((49,height(49))),(452,47)),(B(pp),(455,226))]
  for x,y,d in ((36,0,8),(45,20,10)):
   pp=G((proj(x),y));leads.append(((pp[0]+d/2,pp[1]),((pp[0]+28,pp[1]+13) if x==36 else (pp[0]+13,pp[1]-8))))
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for xx,yy in (([26,65,123,180,236,300,390],[346,355,364,373]),([26,65,123,180,236],[379,388,397,406])):
   for x in xx:assert exact((x,yy[0]),(x,yy[-1]),thin),'table grid'
   for y in yy:assert exact((xx[0],y),(xx[-1],y),thin)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,g=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(t,T),(a['full'],A),(b['full'],B),(g,G)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B)]]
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
  # Physical planar radii and circles in the true auxiliary view.
  arc_errors=[]
  for r,angles in [(20,[-40,-10,20,50,65]),(55,[-40,-10,10]),(65,[20,35,55,65])]:
   for a in angles:
    q=T(radial(r,a));err=min(dist(q,x,y) for x,y in candidate(q));arc_errors.append((r,a,err));assert err<.12 and ink(q,2),('sector arc raster witness',r,a,q)
  for x,y,r in ((36,0,4),(45,20,5)):
   for phi in range(0,360,30):
    q=G((proj(x)+r*math.cos(math.radians(phi)),y+r*math.sin(math.radians(phi))));assert any(dist(q,a,b)<.1 for a,b in candidate(q)) and ink(q,2),'true circular normal-view hole'
  def frac(x,y):return sum(ink((x+i*.25,y+j*.25),0) for i in range(10) for j in range(10))/100
  for x,y in [(355,75),(410,75),(343,205),(390,211),(425,215)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  # Sample physical bore void away from axes and cone tip; ensure no hatch.
  for fn,x,depths in ((A,36,[5,10,20]),(B,45,[3,6,9])):
   for d in depths:
    for off in (-1.6,1.6):
     q=fn((x+d*si+off*co,height(x)-d*co+off*si));assert not ink(q,0),'hole void hatched'
  crosses=[check_cross(p,pt) for pt in [T((36,0)),T((45,20)),G((proj(36),0)),G((proj(45),20))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(q) for q in allpts],'leader_addresses':len(leads),'slope_arc':20,'paper_arc_station_deviations_mm':arc_errors,'table_cells':30,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'centre_crosses':4,'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0157.step';pdf=ROOT/'SPURV-0157.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('inner_r','outer_r1','outer_r2','slope_deg','height_at_x20','angle0','angle1','angle2','through_x','through_y','through_diameter','blind_x','blind_y','blind_diameter','blind_depth','blind_cone_included_angle','blind_vertical'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('small_A','wrong_B','slope','swap_rays','ri','r1','r2','reverse_cut','swap_holes','height','ra','depth','cone','general_unscaled','bracket_oversized','d1','d2','x2','angle1','angle2','angle3','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(185,357,232,363)),('fake_org',None),('fake_divider',None),('masked_hole',(270,254,279,266))]:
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
