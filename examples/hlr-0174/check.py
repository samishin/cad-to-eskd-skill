from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,C,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
th=math.pi/9;si,co=math.sin(th),math.cos(th);P=24*math.tan(math.pi/8)
def theoretical():
 octarea=8*24**2*math.tan(math.pi/8)
 return math.pi*((16**2+16*17+17**2)/3+13*17**2+28*22**2+4*19**2+23*15**2+(15**2+15*14+14**2)/3)-math.pi*(36*80+(81-36)*6+2.5**2*8)+10*octarea
def check_model(path):
 assert sha(ROOT/'requirements.json')=='af8965d77e40405c365b71a11ef1608b3cf6974ac045372c66b496686e8d6845' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,80,-24,24,-24,24)),'extents'
 cylinders=[];octplanes=[];otherplanes=[];holes=[];cones=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   if abs(v.X())>.999999:
    assert abs(p.Y())<1e-6 and abs(p.Z())<1e-6,'common shaft axis'
    cylinders.append((r,b.xmin,b.xmax,f.Area()))
   else:
    assert eq((v.X(),v.Y(),v.Z()),(si,-co,0)),'independent oblique hole direction'
    t=(24-p.Y())/v.Y();x=p.X()+t*v.X();z=p.Z()+t*v.Z()
    holes.append((r,x,z,f.Area(),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  elif g=='PLANE':
   v=q.Axis().Direction();p=q.Location()
   if abs(v.X())<1e-6:
    a=math.degrees(math.atan2(-v.Z(),-v.Y()))%360;off=abs(v.Y()*p.Y()+v.Z()*p.Z())
    octplanes.append((a,off,b.xmin,b.xmax,f.Area()))
   else:otherplanes.append((*bounds,v.X(),v.Y(),v.Z(),p.X(),p.Y(),p.Z(),f.Area()))
  elif g=='CONE':
   c=q.Cone();v=c.Axis().Direction();assert abs(v.X())>.999999;cones.append((math.degrees(c.SemiAngle()),c.RefRadius(),b.xmin,b.xmax,b.ymin,b.ymax,f.Area()))
  else:raise AssertionError(('unexpected surface',g))
 expected=[(9,0,6),(17,1,14),(6,6,80),(22,24,38),(22,42,56),(19,38,42),(15,56,79)]
 assert len(cylinders)==7 and all(any(eq(a[:3],e) and abs(a[3]-2*math.pi*e[0]*(e[2]-e[1]))<1e-4 for a in cylinders) for e in expected),'actual axis diameter stations including left counterbore'
 assert len(octplanes)==8
 for ang in range(0,360,45):
  expected_area=2*P*10-(math.pi*2.5**2/co if ang==0 else 0)
  assert any(min(abs(a[0]-ang),abs(a[0]-ang+360),abs(a[0]-ang-360))<1e-5 and eq(a[1:],(24,14,24,expected_area),1e-4) for a in octplanes),('actual octagon face address and phase',ang)
 assert len(holes)==1 and eq(holes[0][:4],(2.5,18,5,2*math.pi*2.5*8),1e-5),'real inclined blind bore entry, diameter, depth'
 end=(18+8*si,24-8*co,5)
 assert any(eq(p[6:12],(si,-co,0,*end)) and abs(p[-1]-math.pi*2.5**2)<1e-5 for p in otherplanes),'true flat bottom on own axis'
 assert len(cones)==2 and all(any(eq(a[:6],e) for a in cones) for e in [(45,16,0,1,-17,17),(45,15,79,80,-15,15)]),'actual end chamfer angles/axial lengths'
 for xx,area in [(0,math.pi*(16**2-9**2)),(6,math.pi*(9**2-6**2)),(14,8*24**2*math.tan(math.pi/8)-math.pi*17**2),(24,8*24**2*math.tan(math.pi/8)-math.pi*22**2),(38,math.pi*(22**2-19**2)),(42,math.pi*(22**2-19**2)),(56,math.pi*(22**2-15**2)),(80,math.pi*(14**2-6**2))]:
  assert any(eq(p[:2],(xx,xx)) and abs(p[-1]-area)<1e-4 for p in otherplanes),('actual shoulder plane and area',xx)
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for x,r in ((3,17),(31,22),(40,19),(49,22),(68,15)):
  assert ins(x,r-.1,0) and not ins(x,r+.1,0) and not ins(x,0,0),'cylindrical outer/axial through'
 for i in range(8):
  a=math.radians(45*i);assert ins(14.5,23.9*math.cos(a),23.9*math.sin(a)) and not ins(14.5,24.1*math.cos(a),24.1*math.sin(a)),'actual octagon eight face stations'
 for d in (1,4,7.9):assert not ins(18+d*si,24-d*co,5) and ins(18+d*si,24-d*co,7.6),'oblique hole own axis'
 assert ins(18+8.1*si,24-8.1*co,5),'blind bottom physical'
 assert ins(12,7,0) and not ins(3,8,0),'left entry only'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.1,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,c=views(s);loops=[len(closed_loops(q0['section'])) for q0 in (a,b,c)];assert loops==[2,2,2]
 polygon=[]
 for loop in closed_loops(b['section']):
  if max(math.hypot(*p) for p in loop)>20:
   polygon=[loop[0]]+[p for p in loop[1:] if math.dist(p,loop[0])>1e-6]
 expected_vertices=[(sy*24,sz*P) for sy in (-1,1) for sz in (-1,1)]+[(sy*P,sz*24) for sy in (-1,1) for sz in (-1,1)]
 assert len(polygon)==8 and all(any(eq(p,e) for p in polygon) for e in expected_vertices),'true removed octagon section vertices'
 return s,{'faces':len(s.Faces()),'coaxial_cylinders':cylinders,'octagon_faces':octplanes,'true_section_vertices':polygon,'oblique_bore':holes,'flat_bottom_center':end,'chamfers':cones,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q0,b,h in traces if q0==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('80±0,2',125,19),('⌀34±0,1',31.5,37),('⌀44±0,1',132,30),('⌀38±0,1',151,148),('⌀30±0,1',208.5,37),('П1',55.5,151),('П2',99.5,157),('П3',103,64),('П4',152.5,67),('П5',191.5,152),('3',112.5,196),('⌀12±0,1',457,105),('⌀18±0,1',322,105),('6±0,1',346,45),('2 фаски 1±0,1×45°',299.5,53),('Ra 1,6',481,45),('Ra 3,2',130,177),('48±0,1',100,303),('20°±0,5°',351,181),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.2 if t.startswith('П') else 3.5)
  a0=C((18,24));b0=C((18+8*si,24-8*co));mid=((a0[0]+b0[0])/2+25.6*co,(a0[1]+b0[1])/2-25.6*si);mark('8±0,1',*mid,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',420,36),('Б-Б',100,296),('В-В',420,174),('А',35,249),('А',218,249),('Б',86,177),('Б',86,290),('В',35,70),('В',218,70)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(v.yMax for v in gs)-min(v.yMin for v in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('Уступ','X±0,1'),('П1','14'),('П2','24'),('П3','38'),('П4','42'),('П5','56')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[196,254][i],326+9*j,3.2)
  rows=[('Отв.','X±0,1','Z±0,1','d±0,1'),('3','18','5','⌀5')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[186,222,257.5,296][i],387+10*j,3.2)
  for y,t in [(313,'1. X от левого торца; Z вверх от общей оси.'),(321,'2. Бурт — правильный восьмигранник; одна грань параллельна XZ.'),(329,'3. Отв. 3 с грани +Y; ось наклонена к нормали в сторону +X.'),(337,'4. Отв. 3 глухое, дно плоское; глубина по собственной оси.'),(345,'5. Ra 1,6 на обеих цилиндрических дорожках; Ra 3,2 на 8 гранях.'),(353,'6. Неуказанные ±0,2 мм, углы ±1°. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];cubics=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q0.x,q0.y)) for o in dr['items'] if o[0]=='l' for q0 in o[1:]])
   for it in dr['items']:
    if it[0]=='c' and .17<=wd<=.32:cubics.append(tuple((v.x/U,v.y/U) for v in it[1:]))
    if it[0]!='l':continue
    z=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(z)
    if .17<=wd<=.32:thin.append(z)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q0,v)<.065 for v in vv) for q0 in exp) for vv in arrows),('arrow',t,d)
  for x in (35,218):arrow((x,235),(0,-1));arrow((x,80),(0,1))
  for y in (177,290):arrow((74,y),(-1,0))
  for x0,x1,y in [(45,205,22),(340,352,48),(52,148,306)]:assert exact((x0,y),(x1,y),thin);arrow((x0,y),(-1,0));arrow((x1,y),(1,0))
  for x,y0,y1 in [(460,93,117),(325,87,123)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  a1=(a0[0]+24*co,a0[1]-24*si);b1=(b0[0]+24*co,b0[1]-24*si);assert exact(a1,b1,thin);arrow(a1,(-si,-co));arrow(b1,(si,co))
  x,y=C((18,24));r=24;p0=(x,y-r);p1=(x-r*si,y-r*co);arrow(p0,(1,0));arrow(p1,(-co,si))
  m=[c for c in cubics if math.dist(c[0],p0)<.06 and math.dist(c[-1],p1)<.06];assert len(m)==1,'true angle arc endpoints'
  c=m[0]
  for i in range(11):
   t=i/10;v=1-t;q0=tuple(v**3*c[0][j]+3*v*v*t*c[1][j]+3*v*t*t*c[2][j]+t**3*c[3][j] for j in (0,1));assert abs(math.dist(q0,(x,y))-r)<.025
  leads=[(F((7,17)),(38,40)),(F((31,22)),(119,33)),(F((40,-19)),(138,151)),(F((65,15)),(195,40)),(F((14,-20.5)),(63,154)),(F((24,-23)),(90,160)),(F((38,20.5)),(112,67)),(F((42,20.5)),(144,70)),(F((56,-18.5)),(183,155)),(T((20.5,24)),(104,199)),(A((.5,16.5)),(319,56)),(A((48,22)),(470,49)),(T((22,24)),(118,181))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for xx,yy in (([169,223,285],[321+9*j for j in range(7)]),([169,203,241,274,318],[382,392,402])):
   for x in xx:assert exact((x,yy[0]),(x,yy[-1]),thin),'table grid'
   for y in yy:assert exact((xx[0],y),(xx[-1],y),thin)
  # Removed section: physical boundary strokes exactly once; a full projection is not a section.
  left=B((-24,-P));right=B((-24,P))
  assert sum(math.dist(left,x)<.06 and math.dist(right,y)<.06 or math.dist(left,y)<.06 and math.dist(right,x)<.06 for x,y in thick)==1,'removed section boundary duplicated or replaced'
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,c=views(s);allpts=[samples(v['sharp']+v['silhouette'],fn) for v,fn in [(f,F),(t,T),(a['full'],A),(c['full'],C)]]+[samples(v['section'],fn) for v,fn in [(a,A),(b,B),(c,C)]]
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
  # Physical octagon vertices and true planar edges; no hidden rear geometry in B.
  vv=[(24,P),(P,24),(-P,24),(-24,P),(-24,-P),(-P,-24),(P,-24),(24,-P)]
  for a,b in zip(vv,vv[1:]+vv[:1]):
   for t0 in (.2,.5,.8):
    q0=B((a[0]+t0*(b[0]-a[0]),a[1]+t0*(b[1]-a[1])));assert any(dist(q0,a,b)<.06 for a,b in candidate(q0)) and ink(q0,2),'real octagon boundary'
  for phi in range(0,360,30):
   q0=B((6*math.cos(math.radians(phi)),6*math.sin(math.radians(phi))));assert any(dist(q0,a,b)<.06 for a,b in candidate(q0)) and ink(q0,2),'true axial bore in removed section'
  def frac(x,y):return sum(ink((x+i*.25,y+j*.25),0) for i in range(10) for j in range(10))/100
  for x,y in [(360,70),(430,78),(480,83),(70,337),(130,381),(390,230),(450,230)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(370,101),(440,108),(103,352),(425,260)]:assert frac(x,y)<.1,('axial bore void hatched',x,y)
  for d in (2,4,6):
   for off in (-1.3,1.3):assert not ink(C((18+d*si+off*co,24-d*co+off*si)),0),'oblique hole void hatched'
  assert check_raster_cross(p,check_cross(p,(100,360))['center_mm'])
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(zz) for zz in allpts],'leader_addresses':len(leads),'hole_angle_arc':20,'table_cells':20,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'octagon_edge_stations':24,'removed_section_only':True,'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0174.step';pdf=ROOT/'SPURV-0174.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  qq=Path(td)
  for label in ('length','left_d','track_d','groove_d','right_d','chamfer','octagon_af','octagon_phase_deg','axial_bore','left_cb_d','left_cb_depth','station1','station2','station3','station4','station5','hole_x','hole_z','hole_diameter','hole_depth','hole_inclination','hole_reverse','hole_other_flat','cb_right'):
   p=qq/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('small_A','wrong_B','length_dim','left_d','track_d','groove_d','right_d','swap_station','reverse_A','wrong_hole','axial','cb','cb_depth','chamfer','track_ra','oct_ra','AF','hole_depth','hole_angle','general_unscaled','bracket_oversized','station4','hole_x','hole_d','omit_B_hatch','omit_C_hatch','B_full_view'):
   p=qq/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(237,350,270,357)),('fake_org',None),('fake_divider',None),('masked_octagon',(49,343,55,367))]:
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
