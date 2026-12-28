from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,C,G,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
from local_roughness_shelf import check_local
from center_label_hatch import check_label_hatch
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
HEAD=[(-14,-10),(14,-10),(14,10),(8,16),(-14,16)]
SQ=[(-8,-8),(8,-8),(8,8),(-8,8)]
SEG=81*math.acos(5/9)-5*math.sqrt(56)
def theoretical():
 cross=quad(lambda u:4*math.sqrt(max(0,6.25-u*u))*math.sqrt(81-u*u),-2.5,2.5,epsabs=1e-10)[0]
 return 710*8+256*14+math.pi*(81*47+(81+72+64)/3)-6*SEG-cross
def overlap():
 return quad(lambda y:max(0,min(8,-2+math.sqrt(max(0,81-(y-3)**2)))-max(-8,-2-math.sqrt(max(0,81-(y-3)**2)))),-6,8,points=[3-math.sqrt(45)],epsabs=1e-10)[0]
def check_model(path):
 assert sha(ROOT/'requirements.json')=='4c31dc7e52a1096362a0332832b59cf68d597636254e77ca37baf678e531d124' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,70,-14,14,-11,16)),'eccentric pin extents'
 cylinders=[];planes=[];cones=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   cylinders.append((r,v.X(),v.Y(),v.Z(),p.X(),p.Y(),p.Z(),*bounds,f.Area()))
  elif g=='PLANE':
   v=q.Axis().Direction();p=q.Location();planes.append((*bounds,v.X(),v.Y(),v.Z(),p.X(),p.Y(),p.Z(),f.Area()))
  elif g=='CONE':
   c=q.Cone();v=c.Axis().Direction();p=c.Axis().Location();cones.append((math.degrees(c.SemiAngle()),c.RefRadius(),v.X(),v.Y(),v.Z(),p.Y(),p.Z(),b.xmin,b.xmax,f.Area()))
  else:raise AssertionError(('unexpected face',g))
 assert len(cylinders)==2
 assert any(eq(a[:13],(9,1,0,0,22,3,-2,22,69,-6,12,-11,7)) for a in cylinders),'actual eccentric pin axis and diameter'
 assert any(eq(a[:13],(2.5,0,0,1,58,3,-12,55.5,60.5,.5,5.5,-11,7)) for a in cylinders),'actual cross hole axis/address/through limits'
 assert len(cones)==1 and eq(cones[0],(45,9,-1,0,0,3,-2,69,70,math.pi*(9+8)*math.sqrt(2))),'actual eccentric tip chamfer'
 exp=[(0,8,-14,14,-10,-10,224),(0,8,-14,-14,-10,16,208),(0,8,14,14,-10,10,160),(0,8,-14,8,16,16,176),(0,8,8,14,10,16,6*math.sqrt(2)*8),(0,0,-14,14,-10,16,710),(8,8,-14,14,-10,16,454),(8,22,-8,-8,-8,8,224),(8,22,8,8,-8,8,224),(8,22,-8,8,-8,-8,224),(8,22,-8,8,8,8,224),(38,38,3-math.sqrt(56),3+math.sqrt(56),3,7,SEG),(44,44,3-math.sqrt(56),3+math.sqrt(56),3,7,SEG),(38,44,3-math.sqrt(56),3+math.sqrt(56),3,3,12*math.sqrt(56)),(70,70,-5,11,-10,6,64*math.pi)]
 for e in exp:assert any(eq((*a[:6],a[-1]),e,1e-4) for a in planes),('actual head/square/notch/terminal plane',e)
 assert any(eq(p[:2],(22,22)) and abs(p[-1]-(256-overlap()))<1e-4 for p in planes) and any(eq(p[:2],(22,22)) and abs(p[-1]-(math.pi*81-overlap()))<1e-4 for p in planes),'independently verified eccentric shoulder exposed areas'
 assert any(eq(p[:6],(0,8,8,14,10,16)) and eq(p[6:9],(0,-math.sqrt(.5),-math.sqrt(.5))) for p in planes),'actual 45 degree planar corner clip'
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for xx in (26,34,48,65):
  for a in range(0,360,45):
   y=3+8.9*math.cos(math.radians(a));z=-2+8.9*math.sin(math.radians(a));assert ins(xx,y,z) and not ins(xx,3+9.1*math.cos(math.radians(a)),-2+9.1*math.sin(math.radians(a))),'eccentric outer circle stations'
 for y,z in ((7.9,0),(-7.9,0),(0,7.9),(0,-7.9)):
  assert ins(14,y,z) and not ins(14,y*1.04,z*1.04),'actual square neck'
 assert not ins(40,3,3.1) and ins(40,3,2.9) and ins(37.9,3,6.9) and ins(44.1,3,6.9),'actual local flat notch'
 for z in (-10,-8,-2,3,6):assert not ins(58,3,z) and ins(60.6,3,z),'cross hole through only'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.1,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,c,g=views(s);loops=[len(closed_loops(j['section'])) for j in (a,b,c)];assert loops==[2,1,1]
 for sec,ev in ((b,SQ),(c,HEAD)):
  pp=closed_loops(sec['section'])[0];pp=[pp[0]]+[p for p in pp[1:] if math.dist(p,pp[0])>1e-6]
  assert len(pp)==len(ev) and all(any(eq(a,e) for a in pp) for e in ev),'true removed section polygon'
 return s,{'faces':len(s.Faces()),'cylinders':cylinders,'chamfer':cones,'planes':planes,'head_vertices':HEAD,'square_vertices':SQ,'eccentric_shoulder_overlap_area_mm2':overlap(),'notch_segment_area_mm2':SEG,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path);local_rough=check_local(path,s);center_label=check_label_hatch(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q0,b,h in traces if q0==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('70±0,2',115,25),('8±0,1',53,39),('14±0,1',75,39),('⌀18±0,1',144,59),('Ra 3,2',79,49),('⌀5±0,1',191,175),('1',119,221),('2',156.5,215),('6±0,1',422.5,83),('4±0,1',420,107.5),('1±0,1×45°',532.5,81),('Ra 1,6',398,72),('16±0,1',245,91),('28±0,1',245,199),('26±0,1',289,245.5),('10±0,1',195,265.5),('14±0,1',227.5,287),('Срез 6±0,1×45°',308,197),('О',242,124),('О',241,247),('О',433,253),('О1',460,272),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',419,46),('Б-Б',241,80),('В-В',241,181),('Г',435,185),('А',35,207),('А',192,207),('Б',85,160),('Б',85,240),('В',65,160),('В',65,240),('Г',211,84)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(v.yMax for v in gs)-min(v.yMin for v in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  for x,y in [(433,46),(253,80),(253,181)]:mark('(2,5:1)',x,y,3.5)
  mark('(4:1)',446,185,3.5)
  rows=[('Элемент','X±0,1'),('1 Начало паза','38'),('2 Ось отв.','58')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[69.5,149][i],277+10*j,3.2)
  rows=[('О1 от О','Y±0,1','Z±0,1'),('О1','+3','-2')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[58.5,114.5,161.5][i],325+10*j,3.2)
  for y,t in [(313,'1. X от левого торца; О — центр квадрата, О1 — ось пальца.'),(321,'2. Y вправо, Z вверх на сечениях и виде Г.'),(329,'3. Паз 1 открыт сверху; глубина от наружной образующей пальца.'),(337,'4. Отв. 2 сквозное вдоль Z через ось О1; срез упора плоский.'),(345,'5. Ra 1,6 — цилиндр пальца; Ra 3,2 — четыре грани квадрата.'),(353,'6. Неуказанные ±0,2 мм, углы ±1°. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];axial_top=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q0.x,q0.y)) for o in dr['items'] if o[0]=='l' for q0 in o[1:]])
   for it in dr['items']:
    if it[0]!='l':continue
    z=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(z)
    if .17<=wd<=.32:thin.append(z)
    if .195<=wd<=.205 and all(abs(v[1]-194)<.035 for v in z) and min(v[0] for v in z)>=80.9 and max(v[0] for v in z)<=191.1:axial_top.append(sorted(v[0] for v in z))
  axial_top.sort();assert axial_top and all(b[0]>=a[1]-.035 for a,b in zip(axial_top,axial_top[1:])),'duplicated overlapping top axis'
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q0,v)<.065 for v in vv) for q0 in exp) for vv in arrows),('arrow',t,d)
  for x in (35,192):arrow((x,194),(0,-1))
  for x in (73,53):
   for y in (160,240):arrow((x,y),(-1,0))
  arrow((190,90),(-1,0))
  for x0,x1,y in [(45,185,28),(45,61,42),(61,89,42),(415,430,86),(225,265,94),(210,280,202),(210,245,290)]:assert exact((x0,y),(x1,y),thin);arrow((x0,y),(-1,0));arrow((x1,y),(1,0))
  for x,y0,y1 in [(423,102.5,112.5),(292,213,278),(198,253,278)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  leads=[(F((29,7)),(132,62)),(F((14,8)),(64,55)),(T((60.5,3)),(184,177)),(T((38,8)),(111,224)),(T((58,5.5)),(149,218)),(A((69.5,6.5)),(515,84)),(A((30,7)),(382,78)),(C((11,13)),(291,200))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for xx,yy in (([26,113,185],[272,282,292,302]),([26,91,138,185],[320,330,340])):
   for x in xx:assert exact((x,yy[0]),(x,yy[-1]),thin),'table grid'
   for y in yy:assert exact((xx[0],y),(xx[-1],y),thin)
  # Removed sections exact contours with no hidden/visible rear additions or duplicates.
  for fn,vertices in ((B,SQ),(C,HEAD)):
   for aa,bb in zip(vertices,vertices[1:]+vertices[:1]):
    l,r=fn(aa),fn(bb)
    assert sum(math.dist(l,x)<.06 and math.dist(r,y)<.06 or math.dist(l,y)<.06 and math.dist(r,x)<.06 for x,y in thick)==1,'removed section boundary duplicated/missing'
  # Every thick stroke in the actual removed-section bounding area must lie on its polygon.
  for fn,vertices in ((B,SQ),(C,HEAD)):
   pp=[fn(v) for v in vertices];xmin=min(v[0] for v in pp)-1;xmax=max(v[0] for v in pp)+1;ymin=min(v[1] for v in pp)-1;ymax=max(v[1] for v in pp)+1
   for a,b in thick:
    if all(xmin<=v[0]<=xmax and ymin<=v[1]<=ymax for v in (a,b)):
     assert any(dist(a,x,y)<.06 and dist(b,x,y)<.06 for x,y in zip(pp,pp[1:]+pp[:1])),'rear projected contour in removed section'
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,c,g=views(s);allpts=[samples(v['sharp']+v['silhouette'],fn) for v,fn in [(f,F),(t,T),(a['full'],A),(g,G)]]+[samples(v['section'],fn) for v,fn in [(a,A),(b,B),(c,C)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q0):
   i,j=[math.floor(k/5) for k in q0]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,zz in enumerate(allpts):assert zz and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in zz),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q0,rad=1):
   x,y=[round(v*U*2) for v in q0];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for zz in allpts:assert sum(map(ink,zz))/len(zz)>.97,'raster contour'
  # Separate eccentric visible circles and centers from actual right view.
  errs=[]
  for r in (8,9):
   for phi in range(0,360,15):
    p0=G((3+r*math.cos(math.radians(phi)),-2+r*math.sin(math.radians(phi))));err=min(dist(p0,a,b) for a,b in candidate(p0));errs.append(err);assert err<.1 and ink(p0,2),'actual eccentric circles'
  for phi in range(0,360,30):
   p0=T((58+2.5*math.cos(math.radians(phi)),3+2.5*math.sin(math.radians(phi))));assert any(dist(p0,a,b)<.06 for a,b in candidate(p0)) and ink(p0,2),'actual through hole circle'
  for x,y in [(335,85),(380,125),(455,120),(232,115),(220,220),(262,266)]:
   pts=[(x+i*.25,y+j*.25) for i in range(10) for j in range(10)];assert sum(ink(v,0) for v in pts)/len(pts)>.025,('material hatch missing',x,y)
  for p0 in [A((39,5)),A((43,5)),A((57,0)),A((59,-5))]:assert not any(ink((p0[0]+i*.25,p0[1]+j*.25),0) for i in range(-2,3) for j in range(-2,3)),'notch/hole void hatched'
  crosses=[check_cross(p,pt) for pt in [B((0,0)),C((0,0)),G((0,0)),G((3,-2)),T((58,3)),A((58,-2))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(zz) for zz in allpts],'leader_addresses':len(leads),'table_cells':12,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'eccentric_circle_stations':len(errs),'max_circle_paper_deviation_mm':max(errs),'removed_sections_only':True,'centre_crosses':6,'roughness_witness':rough,'local_roughness_shelf':local_rough,'center_label_hatch':center_label,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0178.step';pdf=ROOT/'SPURV-0178.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  qq=Path(td)
  for label in ('length','head_length','square_length','square_af','pin_diameter','chamfer','ecc_y','ecc_z','ecc_flip','head_width','head_height','head_clip','head_clip_other','notch_x_start','notch_width','notch_depth','hole_x','hole_diameter','hole_y_offset','hole_other_axis'):
   p=qq/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('wrong_B','length_dim','head_length','square_length','pin_d','square_ra','hole_d','reverse_A','notch_width','notch_depth','chamfer','pin_ra','square_af','head_w','head_h','head_offset','head_y','clip','wrong_center','general_unscaled','bracket_oversized','notch_x','ecc_y','ecc_z','omit_A_hatch','omit_B_hatch','B_full_view','C_full_view','duplicate_axis','scale3_A','scale_label','local_old_defect','local_other_surface','local_off_surface','local_float','local_merged','local_missing_shelf','local_dup_shelf','local_missing_arrow','local_wrong_arrow','local_crossing','local_duplicate_leg','local_wrong_method','old_B_hatch','old_C_hatch','old_both_O_hatch'):
   p=qq/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(140,283,161,291)),('fake_org',None),('fake_divider',None),('masked_ecc_circle',(484,263,491,277)),('masked_local_arrow',(71.75,71.8,72.5,72.5)),('masked_local_baseline',(82,54.7,84,55.3)),('masked_local_upper_shelf',(84,45.9,85.5,46.6)),('masked_local_parameter',(75,47,84,51)),('masked_pin_baseline',(403,77.7,405,78.3)),('masked_B_O',(240,122,244,126.5)),('masked_C_O',(239,245,243,249.5))]:
   p=qq/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=qq/'reg.step';pp=qq/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
