from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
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
def radial_cut_volume(r):return quad(lambda u:2*math.sqrt(max(0,r*r-u*u))*(math.sqrt(32**2-u*u)-math.sqrt(30**2-u*u)),-r,r,epsabs=1e-10)[0]
def theoretical():return (math.pi*(32**2-30**2)/2+2*(18+24))*100-radial_cut_volume(3.5)-radial_cut_volume(2.5)-2*(math.pi*2.5**2+11*5+math.pi*2.5**2+8*7)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='8e9a58a9f3d3e976d21b8cc2d8bd7a261b02fea7ac39b3e28ba903f2b4e5e61a' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,-32,32,-24,32)),'extents'
 shells=[];rh=[];flat=[];planes=[];sectors=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   if abs(v.X())>.999999:
    shells.append((r,p.Y(),p.Z(),*bounds,f.Area()))
    ua,ub,va,vb=BRepTools.UVBounds_s(f.wrapped);assert abs(math.degrees(ub-ua)-180)<1e-5 and abs(vb-va-100)<1e-5,"actual trimmed half-cylinder parameters"
    sectors.append((r,ua,ub,va,vb,math.degrees(ub-ua)))
   elif abs(v.Y())>.999999:
    flat.append((r,p.X(),p.Z(),b.ymin,b.ymax,b.xmin,b.xmax,f.Area()))
   else:
    # independent angular address based on cylinder direction + axis distance from shell axis
    assert abs(v.X())<1e-7 and v.Z()>0
    ang=math.degrees(math.atan2(v.Z(),v.Y()));offset=p.Y()*v.Z()-p.Z()*v.Y()
    rh.append((r,p.X(),ang,offset,b.xmin,b.xmax))
  elif g=='PLANE':planes.append((*bounds,f.Area()))
  else:raise AssertionError(('unexpected face',g))
 assert len(shells)==2 and all(any(eq(a[:9],e) for a in shells) for e in [(30,0,0,0,100,-30,30,0,30),(32,0,0,0,100,-32,32,0,32)]),'actual concentric full half cylinder'
 assert len(rh)==2 and all(any(eq(a,e) for a in rh) for e in [(3.5,32,35,0,28.5,35.5),(2.5,72,125,0,69.5,74.5)]),'radial bore diameter, X and angle'
 assert len(flat)==3 and all(any(eq(a,e) for a in flat) for e in [(2.5,20,-13,30,32,17.5,22.5,10*math.pi),(2.5,57.5,-9,-32,-30,55,57.5,5*math.pi),(2.5,68.5,-9,-32,-30,68.5,71,5*math.pi)]),'planar hole and slot ends'
 for e in [(0,100,-32,-30,-18,-18,200),(0,92,30,32,-24,-24,184),(92,100,30,32,-17,-17,16),(92,92,30,32,-24,-17,14),(57.5,68.5,-32,-30,-11.5,-11.5,22),(57.5,68.5,-32,-30,-6.5,-6.5,22)]:
  assert any(eq(a,e) for a in planes),('flat flange/slot/notch actual face',e)
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 # independently sample shell wall 36 addresses including both actual holes
 for x in (10,50,90):
  for ang in range(5,180,15):
   assert ins(x,*radial(31,ang)) and not ins(x,*radial(29.9,ang)) and not ins(x,*radial(32.1,ang)),'wall continuity/thickness'
 for x,phi,r in ((32,35,3.5),(72,125,2.5)):
  for rr in (30.1,31,31.9):
   y,z=radial(rr,phi);assert not ins(x,y,z) and ins(x+r+.1,y,z),'through radial bore'
 assert not ins(20,31,-13) and ins(22.6,31,-13),'flat hole'
 assert not ins(63,-31,-9) and ins(63,-31,-6.4),'left slot'
 assert not ins(96,31,-20) and ins(91.9,31,-20),'edge notch'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.1,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b)];assert loops==[2,2]
 return s,{'faces':len(s.Faces()),'cylinder_shells':shells,'actual_sector_parameters':sectors,'radial_holes':rh,'flat_hole_and_slot_caps':flat,'planar_edges':planes,'wall_stations':36,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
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
  ms=[('100±0,2',145,18),('56*',27,98),('R30±0,2',370,27),('2±0,1',481,25),('18±0,2',347,118),('24±0,2',517,124),('35°±0,5°',457,94),('125°±0,5°',450,223),('180°±1°',409,68),('Ra 3,2',216,135),('Ra 6,3',537,17),('3',208,112),('4',90,375),('5',62,357),('1',140,166.5),('2',220,291.5)]
  for t,x,y in ms:mark(t,x,y,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',435,22),('Б-Б',435,165),('А',121,170),('А',121,310),('Б',201,170),('Б',201,310),('Г',269,166),('Г',84,323)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(q.yMax for q in gs)-min(q.yMin for q in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('Поз.','X±0,1','Размер','Z±0,1','Примечание'),('1','32','⌀7±0,1','-','Радиальное'),('2','72','⌀5±0,1','-','Радиальное'),('3','63','16×5±0,1','-9','Левая полка'),('4','20','⌀5±0,1','-13','Правая полка'),('5','92*','8×7±0,2','-17*','Открытый вырез')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[166.5,201.5,247.5,299.5,362.5][i],336+10*j,3.2)
  for y,t in [(321,'1. X от левого торца главного вида; Z от оси обечайки.'),(329,'2. Углы от правой горизонтальной полуоси на А-А и Б-Б.'),(337,'3. Ra 3,2 на кромках отверстий и вырезов. Заусенцы удалить.'),(345,'4. Неуказанные ±0,2 мм, углы ±1°. * Размер для справок.'),(353,'5. Развёртка не назначена. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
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
  for x in (109,189):
   for y in (170,310):arrow((x,y),(-1,0))
  arrow((260,176),(0,1))
  assert exact((45,21),(245,21),thin);arrow((45,21),(-1,0));arrow((245,21),(1,0))
  for x,y0,y1 in [(30,42,154),(350,100,136),(520,100,148)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  leads=[(F((63,-6.5)),(200,114)),(F((63,-11.5)),(204,139)),(G((-22.5,-13)),(96,377)),(G((-96,-17)),(55,359)),(A(radial(30,105)),(391,29))]
  for x,phi,d,l in [(32,35,7,1),(72,125,5,2)]:
   yy,_=radial(32,phi);p0=T((x,yy));leads.append((T((x+d/2,yy)),(p0[0]+22,p0[1]+(-18 if l==1 else 18))))
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  u,v=radial(1,75);assert exact(A(radial(26,75)),A(radial(37,75)),thin);arrow(A(radial(30,75)),(u,-v));arrow(A(radial(32,75)),(-u,v))
  for fn,phi,r in [(A,35,38),(B,125,38),(A,180,51)]:
   x,y=fn((0,0));ra=math.radians(phi);tip=(x+r*math.cos(ra),y-r*math.sin(ra))
   arrow((x+r,y),(0,1));arrow(tip,(-math.sin(ra),-math.cos(ra)))
   # Independently join actual PDF cubic segments of this circle; evaluate real sweep.
   segments=[c for c in cubics if all(abs(math.dist(c[k],(x,y))-r)<.04 for k in (0,3))]
   assert segments,'angular arc missing'
   cur=(x+r,y);points=[cur]
   for _ in range(len(segments)):
    matches=[(i,c if math.dist(c[0],cur)<.06 else tuple(reversed(c))) for i,c in enumerate(segments) if min(math.dist(c[0],cur),math.dist(c[-1],cur))<.06]
    assert len(matches)==1,'angular arc continuity'
    i,c=matches[0];segments.pop(i)
    for k in range(1,11):
     t=k/10;v=(1-t);pt=tuple(v**3*c[0][j]+3*v*v*t*c[1][j]+3*v*t*t*c[2][j]+t**3*c[3][j] for j in (0,1))
     assert abs(math.dist(pt,(x,y))-r)<.025,'angular arc circularity'
     points.append(pt)
    cur=c[-1]
    if math.dist(cur,tip)<.06:break
   assert not segments and math.dist(cur,tip)<.06,'angular arc end or extra sweep'
   angles=[math.degrees(math.atan2(y-q[1],q[0]-x))%360 for q in points];angles[0]=0
   assert abs(angles[-1]-phi)<.1 and all(b>=a-.1 for a,b in zip(angles,angles[1:])),'actual sweep direction'
  for x in [153,180,223,272,327,398]:assert exact((x,331),(x,391),thin),'table grid'
  for y in range(331,392,10):assert exact((153,y),(398,y),thin)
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
  # Hatching witness on cylindrical wall away from cut hole and drawing overlays.
  for fn in (A,B):
   for side in (-1,1):
    q=[fn((side*31+i*.125,z*.125)) for z in range(-112,-32) for i in range(-4,5)]
    assert sum(ink(v,0) for v in q)/len(q)>.035,'wall hatch absent'
   for phi in (15,60,90,150,165):
    r0=radial(31,phi);q=fn(r0)
    assert any(ink((q[0]+i*.3,q[1]+j*.3),0) for i in range(-3,4) for j in range(-3,4)),'curved shell hatch'
  for fn,phi in ((A,35),(B,125)):
   assert not any(ink(fn(radial(r,phi+off)),0) for r in (30.4,30.6,30.8,31,31.2,31.4,31.6) for off in (-3,-2,-1,1,2,3)),'radial hole hatch'
  crosses=[check_cross(p,pt) for pt in [F((63,-9)),T((32,radial(32,35)[0])),T((72,radial(32,125)[0])),G((-20,-13))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(q) for q in allpts],'leader_addresses':len(leads),'angular_arcs':3,'table_cells':30,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'centre_crosses':4,'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0153.step';pdf=ROOT/'SPURV-0153.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('length','inner_radius','thickness','left_flange','right_flange','radial1_x','radial1_angle','radial1_dia','radial2_x','radial2_angle','radial2_dia','right_hole_x','right_hole_z','right_hole_dia','slot_x','slot_z','slot_length','slot_width','notch_x','notch_z','notch_left'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('small_A','wrong_B','length_dim','reverse_cut','swap_slot','swap_radial','angle1','angle2','radius','thickness','left_len','right_len','sweep','wrong_ra','general_unscaled','bracket_oversized','d1','d2','x4','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(230,342,269,350)),('fake_org',None),('fake_divider',None),('masked_shell',(432,178,438,190))]:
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
