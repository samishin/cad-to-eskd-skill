"""Independent measured toroids, true normal-wall thickness, distinct contour addresses."""
import math,sys,hashlib,json,tempfile
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from geometry import ROOT,views,model,closed_loops,geometry
from drawing import render,A,E,detmap
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='196afae3c9c2cb2b28100b7888da3753ee0d0e52e418cfe3fbc69d5f3e59a9d9'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def expected():
 groups=[]
 for station,h,r,q,t,s in ((18,5.5,4,7,2,1),(47,4,5,8,2.5,-1),(73,1.2,3.5,5,1.5,1)):
  th=math.acos(1-h/(r+q));w=(r+q)*math.sin(th)
  c1=(station-w,30+s*r);c2=(station,30+s*h-s*q);c3=(station+w,30+s*r)
  starts=(-s*math.pi/2,s*(th+math.pi/2),-s*(th+math.pi/2))
  ends=(starts[0]+s*th,starts[1]-2*s*th,starts[2]+s*th)
  def make(radii):return [{'c':c,'r':rr,'a':a,'b':b} for c,rr,a,b in zip((c1,c2,c3),radii,starts,ends)]
  groups.append({'x':station,'h':h,'r':r,'q':q,'t':t,'s':s,'start':station-w,'end':station+w,'outer':make((r,q,r)),'inner':make((r+s*t,q-s*t,r+s*t))})
 return groups
def pos(a,angle):return (a['c'][0]+a['r']*math.cos(angle),a['c'][1]+a['r']*math.sin(angle))
def analytical_volume(groups):
 def line(a,b):return (b[0]-a[0])*(a[1]**2+a[1]*b[1]+b[1]**2)/3
 def arc(a):
  rr=a['r'];cr=a['c'][1]
  def F(x):return rr*cr**2*math.cos(x)-cr*rr**2*(x-math.sin(2*x)/2)+rr**3*(math.cos(x)-math.cos(x)**3/3)
  return F(a['b'])-F(a['a'])
 def profile(inner):
  val=0;q=(0,30-groups[0]['t'] if inner else 30)
  for i,g in enumerate(groups):
   if inner and i>0:
    x1,x2=((30,35),(59,65))[i-1];a=(x1,30-groups[i-1]['t']);b=(x2,30-g['t']);val+=line(q,a)+line(a,b);q=b
   seq=g['inner' if inner else 'outer'];a=pos(seq[0],seq[0]['a']);val+=line(q,a)
   for a in seq:val+=arc(a)
   q=pos(seq[-1],seq[-1]['b'])
  val+=line(q,(90,30-groups[-1]['t'] if inner else 30));return val
 return math.pi*(profile(False)-profile(True))
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid only'
 G=expected();vol=analytical_volume(G);assert near(s.Volume(),vol,.002),('analytic volume',s.Volume(),vol)
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,90,-35.5,35.5,-35.5,35.5))),'bounds'
 actual=[];outer=[];inner=[];cyl=[];cones=[];ends=[]
 for f in s.Faces():
  b=f.BoundingBox()
  if f.geomType()=='TORUS':
   a=f._geomAdaptor().Torus();p=a.Axis().Location();d=a.Axis().Direction();actual.append(((p.X(),a.MajorRadius(),a.MinorRadius(),abs(d.X()),p.Y(),p.Z()),f))
  elif f.geomType()=='CYLINDER':
   a=f._geomAdaptor().Cylinder();p=a.Axis().Location();d=a.Axis().Direction();cyl.append((a.Radius(),b.xmin,b.xmax,abs(d.X()),p.Y(),p.Z()));(outer if near(a.Radius(),30) else inner).append(f)
  elif f.geomType()=='CONE':
   a=f._geomAdaptor().Cone();cones.append((b.xmin,b.xmax,a.SemiAngle()));inner.append(f)
  else:
   assert f.geomType()=='PLANE','unexpected face type';ends.append((b.xmin,b.xmax,f.Area()))
 assert len(actual)==18 and len(cyl)==10 and len(cones)==2 and len(ends)==2
 for g in G:
  for role,dest in (('outer',outer),('inner',inner)):
   for a in g[role]:
    req=(*a['c'],a['r'],1,0,0)
    match=[f for row,f in actual if all(near(x,y) for x,y in zip(req,row))];assert len(match)==1,('true torus',role,req);dest.extend(match)
 # All straight lands and exact two inner tangent-thickness transition station ranges.
 ex=[(30,0,G[0]['start']),(30,G[0]['end'],G[1]['start']),(30,G[1]['end'],G[2]['start']),(30,G[2]['end'],90),
 (28,0,G[0]['start']),(28,G[0]['end'],30),(27.5,35,G[1]['start']),(27.5,G[1]['end'],59),(28.5,65,G[2]['start']),(28.5,G[2]['end'],90)]
 for r,x,y in ex:assert sum(all(near(v,w) for v,w in zip((r,x,y,1,0,0),a)) for a in cyl)==1,('cylinder land',r,x,y)
 for row in ((30,35,math.atan(.5/5)),(59,65,math.atan(1/6))):assert sum(all(near(x,y) for x,y in zip(row,a)) for a in cones)==1,('actual conical ramp',row)
 assert len(outer)==13 and len(inner)==17
 assert sorted(round(a[0],5) for a in ends)==[0,90]
 min_dist=min(a.distance(b) for a in outer for b in inner);assert near(min_dist,1.5,.0001),('actual global wall minimum',min_dist)
 # Actual section circular arcs matched independently by circle center, radius, endpoints.
 sec=views(s)[0];assert len(closed_loops(sec['section']))==2
 arc_witness=0;join_witness=0;stations=0;probes=0
 def inside(p,want):
  nonlocal probes
  assert s.isInside(cq.Vector(*p),1e-6)==want,('normal station',p,want);probes+=1
 for g in G:
  for role in ('outer','inner'):
   for a in g[role]:
    a0,a1=pos(a,a['a']),pos(a,a['b']);hits=[]
    for l in sec['section']:
     if len(l)<3 or min(p[1] for p in l)<0:continue
     if all(abs(math.dist(p,a['c'])-a['r'])<.0005 for p in l) and ((math.dist(l[0],a0)<.0005 and math.dist(l[-1],a1)<.0005) or (math.dist(l[-1],a0)<.0005 and math.dist(l[0],a1)<.0005)):hits.append(l)
    assert len(hits)==1,('actual analytic section arc',role,a);arc_witness+=1
   for a,b in zip(g[role],g[role][1:]):
    p=pos(a,a['b']);q=pos(b,b['a']);assert math.dist(p,q)<1e-8
    u=((p[0]-a['c'][0])/a['r'],(p[1]-a['c'][1])/a['r']);v=((q[0]-b['c'][0])/b['r'],(q[1]-b['c'][1])/b['r'])
    assert abs(abs(u[0]*v[0]+u[1]*v[1])-1)<1e-8;join_witness+=1
  for a,b in zip(g['outer'],g['inner']):
   for k in range(1,8):
    theta=a['a']+(a['b']-a['a'])*k/8
    po,pi=pos(a,theta),pos(b,theta);d=math.dist(po,pi);assert near(d,g['t'],1e-7)
    ux,ur=(pi[0]-po[0])/d,(pi[1]-po[1])/d
    for az in (0,math.pi/2,math.pi,3*math.pi/2):
     for p,dd,want in ((po,-.05,False),(po,.05,True),(pi,-.05,True),(pi,.05,False)):
      x=p[0]+dd*ux;r=p[1]+dd*ur;inside((x,r*math.cos(az),r*math.sin(az)),want)
    stations+=1
 for x,t in ((1,2),(31,2.1),(34,2.4),(36,2.5),(60,2.5-1/6),(63,2.5-4/6),(66,1.5),(85,1.5)):
  for az in (0,math.pi/2,math.pi,3*math.pi/2):
   for r,want in ((30.05,False),(29.95,True),(30-t+.05,True),(30-t-.05,False)):
    inside((x,r*math.cos(az),r*math.sin(az)),want)
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'torus_faces':18,'cylinder_lands':10,'cone_ramps':2,'end_planes':2,'outer_inner_face_counts':[13,17],'actual_min_distance_mm':min_dist,'actual_section_arc_witnesses':arc_witness,'tangent_join_witnesses':join_witness,'normal_wall_stations':stations,'material_void_probes':probes,'section_loops':2}
def check_pdf(path,s,g=None):
 g=views(s) if g is None or isinstance(g,dict) else g
 G=expected()
 with fitz.open(str(path)) as d:
  p,=d
  verify_form1(p,page_format='А1',designation='СПУРВ.0271',name='Кольцо гофрированное',scale='2:1',material='',revision='01')
  traces=p.get_texttrace();tt=lambda t:''.join(chr(c[0]) for c in t['chars'])
  def text(box,value,di=None):
   a,b,c,z=box;r=[t for t in traces if a<(t['bbox'][0]+t['bbox'][2])/2/U<c and b<(t['bbox'][1]+t['bbox'][3])/2/U<z and tt(t).strip()]
   assert len(r)==1 and tt(r[0]).strip()==value and (di is None or r[0]['dir']==di),('text address',value,[tt(x) for x in r]);return r[0]
  dr=p.get_drawings(extended=True);paths=[];arrows=[];hatch=0;curves=[]
  for q in dr:
   if q['type'] in ('s','fs') and q.get('color')==(0.,0.,0.):
    w=q['width']/U;assert w>=.295,('paper width',w)
    if q['level']>0:assert abs(w-.30)<.01;hatch+=1
    if q['items'] and all(i[0]=='c' for i in q['items']):curves.append(q)
    for i in q['items']:
     if i[0]=='l':paths.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),w))
   elif q['type']=='f' and q.get('fill')==(0.,0.,0.) and len(q['items'])==3 and all(i[0]=='l' for i in q['items']):
    arrows.append([tuple(v/U for v in i[1]) for i in q['items']])
  assert hatch==363+3*484,('actual four clipped hatch groups',hatch)
  bins={}
  def key(a):return (math.floor(a[0]*10),math.floor(a[1]*10))
  for l,r,w in paths:
   bins.setdefault(key(l),[]).append((l,r,w));bins.setdefault(key(r),[]).append((r,l,w))
  def has(a,b,w):
   x,y=key(a)
   return any(abs(v-w)<.012 and math.dist(a,l)<.055 and math.dist(b,r)<.055 for i in (-1,0,1) for j in (-1,0,1) for l,r,v in bins.get((x+i,y+j),()))
  def arrow(t,di):
   dx,dy=di;n=math.hypot(dx,dy);dx/=n;dy/=n;ax,ay=t[0]-2.7*dx,t[1]-2.7*dy
   pts=[t,(ax-.55*dy,ay+.55*dx),(ax+.55*dy,ay-.55*dx)]
   assert any(all(any(math.dist(v,q)<.07 for q in a) for v in pts) for a in arrows),('physical arrow',t)
  px=p.get_pixmap(matrix=fitz.Matrix(1.7,1.7),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(px.samples,np.uint8).reshape((px.height,px.width))
  def visible(a):
   x,y=[round(v*U*1.7) for v in a];return im[max(0,y-1):y+2,max(0,x-1):x+2].min()<150
  # Only actual tangent seam projection lines are suppressed. Real ramp edges retained.
  tangent_x=[pos(a,a['a'])[0] for gg in G for a in gg['inner']]+[pos(gg['inner'][-1],gg['inner'][-1]['b'])[0] for gg in G]
  contours=0;omitted=0;visible_count=0;radial_rims=0
  for v,fn,main in ((g[0]['full'],A,True),(g[1],E,False)):
   for l in v['sharp']+v['silhouette']:
    vertical=max(x for x,y in l)-min(x for x,y in l)<1e-5 and max(y for x,y in l)-min(y for x,y in l)>5
    suppress=main and vertical and any(abs(l[0][0]-x)<.0001 for x in tangent_x)
    if main and vertical and any(abs(l[0][0]-x)<.0001 for x in (30,35,59,65)):radial_rims+=1
    for i,(a,b) in enumerate(zip(l,l[1:])):
     a,b=fn(a),fn(b)
     if suppress:
      if i%7==0 and 110<(a[1]+b[1])/2<170:assert not has(a,b,.6),'tangent seam wrongly visible inside bore';omitted+=1
      continue
     assert has(a,b,.6),('missing CAD contour',a,b);contours+=1
     if i%4==0:assert visible(tuple((x+y)/2 for x,y in zip(a,b))),('masked contour',a,b);visible_count+=1
  assert omitted>0 and radial_rims==4
  # Main external dimensions physically contact true axial end faces/outer radius.
  for a,b,q1,q2,box,label in (((188,80),(188,200),(210,80),(210,200),(180,128,189,152),'⌀60±0,2'),((210,235),(390,235),(210,200),(390,200),(283,228,317,236),'90±0,2')):
   assert has(a,b,.3)
   for q,t in ((q1,a),(q2,b)):
    dx,dy=t[0]-q[0],t[1]-q[1];m=math.hypot(dx,dy);assert has(q,(t[0]+2*dx/m,t[1]+2*dy/m),.3)
   arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]));text(box,label)
  for x,y in ((100,62),(100,218)):
   assert has((x,y-3),(x,y+3),.8) and has((x+9,y),(x,y),.3);arrow((x,y),(-1,0));text((x+11,y-7,x+21,y+4),'А')
  text((292,33,309,45),'А–А')
  # Actual enlarged detail reference circles and target leaders.
  for cx,cy,r,bend,end,label in ((246,78,24,(230,37),(214,37),'Б'),(304,84,24,(320,37),(336,37),'В'),(356,77,15,(382,42),(400,42),'Г')):
   assert sum(abs(q['width']/U-.3)<.012 and len(q['items'])==4 and all(abs(v/U-a)<.055 for v,a in zip(q['rect'],(cx-r,cy-r,cx+r,cy+r))) for q in curves)==1,'detail reference circle'
   assert has((cx,cy-r),bend,.3) and has(bend,end,.3)
   text((min(bend[0],end[0])-1,bend[1]-9,max(bend[0],end[0])+1,bend[1]+1),label)
  for tip,bend,end,label in (((275,84.5),(271,116),(279,116),'П1'),((334,84),(330,126),(338,126),'П2')):
   assert has(tip,bend,.3) and has(bend,end,.3);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));text((bend[0]-.2,bend[1]-8,end[0]+.2,bend[1]+1),label)
  # True arc outlines of each enlarged detail from independently reconstructed actual toroidal meridian.
  def raster_ink(x,y,r=.15):
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False)
   return min(q.samples)<150
  details=[];arc_stations=0
  def inkmid(a):
   return raster_ink(*a,.15)
  for idx,(gg,cx) in enumerate(zip(G,(145,390,625))):
   fn=lambda q:(cx+5*(q[0]-gg['x']),370-5*(q[1]-30))
   x0=gg['start']-2;x1=gg['end']+2;t=gg['t'];outer=gg['outer'];inner=gg['inner']
   measured=[]
   for seq in (outer,inner):
    for a in seq:
     a0,a1=fn(pos(a,a['a'])),fn(pos(a,a['b']));hits=[]
     for q in curves:
      if abs(q['width']/U-.6)>.012:continue
      items=q['items'];st=tuple(v/U for v in items[0][1]);en=tuple(v/U for v in items[-1][-1])
      if (math.dist(st,a0)<.065 and math.dist(en,a1)<.065) or (math.dist(st,a1)<.065 and math.dist(en,a0)<.065):hits.append(q)
     assert len(hits)==1,('true detail arc',idx,a)
     for k in range(1,8):
      q=fn(pos(a,a['a']+(a['b']-a['a'])*k/8))
      assert inkmid(q),('arc ink',idx,q);arc_stations+=1
     measured.append({'center_mm':fn(a['c']),'radius_paper_mm':5*a['r']})
    a0=pos(seq[0],seq[0]['a']);a1=pos(seq[-1],seq[-1]['b'])
    assert has(fn((x0,a0[1])),fn(a0),.6) and has(fn(a1),fn((x1,a1[1])),.6)
   # Two numerical radial dimensions, exact real arc center-to-arc direction and arrows.
   for j,label in ((0,'2×R'+str(gg['r']).replace('.',',').removesuffix(',0')+'±0,1'),(1,'R'+str(gg['q']).replace('.',',').removesuffix(',0')+'±0,1')):
    a=outer[j];center=fn(a['c']);tip=fn(pos(a,(a['a']+a['b'])/2));dx,dy=tip[0]-center[0],tip[1]-center[1];m=math.hypot(dx,dy);u=(dx/m,dy/m)
    bend=(center[0]-18*u[0],center[1]-18*u[1]);end=(bend[0]+(-43 if j==0 else 43),bend[1]);assert has(tip,bend,.3) and has(bend,end,.3);arrow(tip,u)
    text((min(bend[0],end[0])+1,bend[1]-8,max(bend[0],end[0])-1,bend[1]+1),label)
   # Actual apex-to-baseline dimension, independently derived from CAD, no redundant arc width.
   apex=fn((gg['x'],30+gg['s']*gg['h']));base=fn((x1,30));dim=[220,465,685][idx]
   y1,y2=sorted((apex[1],base[1]));p1=apex if apex[1]==y1 else base;p2=base if apex[1]==y1 else apex
   assert has(p1,(dim+2,y1),.3) and has(p2,(dim+2,y2),.3)
   val=str(gg['h']).replace('.',',').removesuffix(',0')+'±0,1'
   if y2-y1>=10:
    assert has((dim,y1),(dim,y2),.3);arrow((dim,y1),(0,-1));arrow((dim,y2),(0,1));text((dim-8,y1-1,dim+1,y2+1),val)
   else:
    assert has((dim,y1-14),(dim,y2+5),.3) and has((dim,y1-14),(dim+34,y1-14),.3);arrow((dim,y1),(0,1));arrow((dim,y2),(0,-1));text((dim+1,y1-22,dim+33,y1-13),val)
   # Actual normal t dimension on entry land, and exact textual assignment.
   tx=[65,310,570][idx];a=fn((x0+.8,30));b=fn((x0+.8,30-t))
   assert has(a,(tx-2,a[1]),.3) and has(b,(tx-2,b[1]),.3)
   assert has((tx,a[1]-5),(tx,b[1]+18),.3) and has((tx-35,b[1]+18),(tx,b[1]+18),.3);arrow((tx,a[1]),(0,1));arrow((tx,b[1]),(0,-1))
   text((tx-34,b[1]+10,tx-1,b[1]+19),str(t).replace('.',',').removesuffix(',0')+'±0,1')
   a=outer[-1];tip=fn(pos(a,(a['a']+a['b'])/2));bend=((240,307),(488,410),(698,322))[idx];assert has(tip,bend,.3);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
   text((bend[0]+3,bend[1]-9,bend[0]+25,bend[1]+1),'Ra 1,6' if idx==1 else 'Ra 3,2')
   text((cx-22,276,cx+22,288),['Б (5:1)','В (5:1)','Г (5:1)'][idx])
   details.append({'detail':['Б','В','Г'][idx],'actual_arcs':measured,'amplitude_mm':gg['h'],'normal_thickness_mm':t})
  # Exact table cell addresses.
  cols=(650,686,738,786,833);rows=[('Поз.','X вершины','X нач.','X кон.'),('Б','18±0,1','—','—'),('В','47±0,1','—','—'),('Г','73±0,1','—','—'),('П1','—','30±0,1','35±0,1'),('П2','—','59±0,1','65±0,1')]
  for i,row in enumerate(rows):
   for j,val in enumerate(row):text((cols[j],120+9*i,cols[j+1],129+9*i),val)
  text((760,21,790,29),'Ra 6,3')
  for i,label in enumerate(('1. Гофры симметричны относительно','своих плоскостей вершин.','2. Наружные и внутренние дуги','сопряжены по касательной.','3. Толщина указана по нормали,','постоянна на каждом гофре.','П1, П2 — линейные переходы толщины.','4. Ra 1,6 — наружные дуги гофра В.','Ra 3,2 — наружные дуги Б и Г.','5. Учебный лист. Не для производства.')):
   y=432+9*i;text((651,y-7,834,y+2),label)
  # Form1 physical aux cells, same known designation, blank registration.
  rr=[];f26=[]
  for q in dr:
   for i in q.get('items',[]):
    if i[0]=='re':
     a,b,c,z=[v/U for v in i[1]]
     if abs(a-8)<.06 and abs(c-20)<.06:rr.append((b,z))
     if all(abs(x-y)<.05 for x,y in zip((a,b,c,z),(20,5,90,19))):f26.append((a,b,c,z))
  assert len(rr)==7 and len(f26)==1
  n=0;k=0
  def glyphcheck(run):
   nonlocal n
   for c in run['chars']:
    if chr(c[0]).isspace():continue
    q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked auxiliary glyph';n+=1
  def gridcheck(a,b):
   nonlocal k
   for i in range(1,10):
    x=a[0]+(b[0]-a[0])*i/10;y=a[1]+(b[1]-a[1])*i/10
    assert raster_ink(x,y,.23);k+=1
  for a,b,label in ((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.')):
   assert sum(abs(x-a)<.04 and abs(y-b)<.04 for x,y in rr)==1;assert has((13,a),(13,b),.3)
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (13.5,a+.5,19.5,b-.5)]),colorspace=fitz.csGRAY,alpha=False);assert min(q.samples)>=200
   glyphcheck(text((8,a,13,b),label,(0.,-1.)))
   for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):gridcheck(aa,bb)
  glyphcheck(text((20,5,90,19),'СПУРВ.0271',(-1.,0.)));text((718,534,826,549),'СПУРВ.0271',(1.,0.))
  for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):gridcheck(aa,bb)
  return {'cad_contour_segments':contours,'raster_main_contour_samples':visible_count,'suppressed_tangent_projection_samples':omitted,'genuine_ramp_edges':radial_rims,'hatch_lines':hatch,'actual_detail_arc_count':18,'actual_detail_arc_raster_stations':arc_stations,'details':details,'table_cells':24,'form1_aux_cells':7,'graph26':'same validated designation;180deg','aux_glyph_raster_witnesses':n,'aux_grid_raster_witnesses':k,'release_allowed':False}
def main():
 step,pdf=ROOT/'SPURV-0271.step',ROOT/'SPURV-0271.pdf';s,g=check_model(step);view=views(s);proof=check_pdf(pdf,s,view);neg=[]
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  t=Path(td)
  for mut in ('length','diameter','C1_shift','C1_amp','C1_r','C1_q','C1_thin','C2_shift','C2_amp','C2_r','C2_q','C2_thin','C2_sign','C3_shift','C3_amp','C3_r','C3_q','C3_thin','P1_start','P1_end','P2_start','P2_end'):
   p=t/(mut+'.step');m=model(p,mut)
   try:check_model(p)
   except AssertionError as e:neg.append({'mutation':mut,'kind':'STEP','reason':str(e),'volume_delta_mm3':m.Volume()-s.Volume()})
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ('wrong_length','wrong_A','omit_hatch','show_tangent_seams','wrong_radius','wrong_amplitude','wrong_thickness','wrong_Ra','wrong_station','wrong_scope','missing_ra','wrong_detail_arc'):
   p=t/(mut+'.pdf');render(step,p,mut,body=s,view_data=view)
   try:check_pdf(p,s,view)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'PDF','reason':str(e)})
   else:raise AssertionError(('accepted wrong PDF',mut))
  import drawing
  original=drawing.form1;src=(ROOT/'paper_form1_layout.py').read_text()
  for name,ss in (('aux_old_y',src.replace('((s.h-292,[(60,','((78,[(60,')),('aux_wrong_designation',src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"СПУРВ.9999");s.c.restoreState()')),('aux_empty',src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"");s.c.restoreState()')),('aux_wrong_rotation',src.replace('fx,fy,angle=55,10.0,180','fx,fy,angle=55,10.0,0'))):
   assert ss!=src;env={};exec(compile(ss,'<aux negative>','exec'),env);drawing.form1=env['form1'];p=t/(name+'.pdf');render(step,p,body=s,view_data=view)
   try:check_pdf(p,s,view)
   except (AssertionError,ValueError) as e:neg.append({'mutation':name,'kind':'PDF','reason':str(e)})
   else:raise AssertionError(('accepted wrong auxiliary',name))
  drawing.form1=original;p=t/'mask_graph26.pdf'
  with fitz.open(pdf) as doc:
   page=doc[0];rr=[q for q in page.get_texttrace() if q['dir']==(-1.,0.) and ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0271'];assert len(rr)==1
   page.draw_rect(fitz.Rect(rr[0]['bbox'])+(-1,-1,1,1),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(p)
  try:check_pdf(p,s,view)
  except (AssertionError,ValueError) as e:neg.append({'mutation':'mask_graph26','kind':'PDF','reason':str(e)})
  else:raise AssertionError('accepted masked graph26')
  p=t/'repeat.pdf';render(step,p,body=s,view_data=view);assert sha(p)==sha(pdf)
 r={'cad':g,'pdf':proof,'negatives':neg,'negative_count':len(neg),'repeat_pdf_byte_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),'negatives',r['pdf_sha256'])
if __name__=='__main__':main()
