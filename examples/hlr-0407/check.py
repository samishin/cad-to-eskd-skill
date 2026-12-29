import math,json,hashlib,sys,tempfile
from pathlib import Path
from collections import Counter
import cadquery as cq,numpy as np,fitz
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import ROOT,validate_authority,views,make_model
from drawing import render,FNS
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
from cut_arrow_gate import inspect
U=72/25.4;V=cq.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
P=json.loads((ROOT/'analytic-source-proof.json').read_bytes())
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
def independent_env():
 return cq.Workplane('XZ').moveTo(0,0).lineTo(14,0).lineTo(14,10).lineTo(20,10).lineTo(20,50).lineTo(14,50).lineTo(14,60).lineTo(0,60).close().revolve(360,(0,0),(0,1)).val()
def check_model(path):
 validate_authority();sh=cq.importers.importStep(str(path)).vals();need(len(sh)==1,'one imported STEP root');s=sh[0];need(s.isValid()and len(s.Solids())==1,'one valid integral solid')
 need(abs(s.Volume()-P['analytic_nominal_volume_mm3'])<1e-5,'independent analytical volume')
 for q in P['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q))
 bb=s.BoundingBox();need(eq([bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax],[-20,20,-20,20,0,60]),'independent envelope')
 need(Counter(f.geomType()for f in s.Faces())=={'PLANE':9,'CYLINDER':8},'exact analytical surface count')
 cy={};pl={}
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();r=round(c.Radius(),6);need(abs(abs(c.Axis().Direction().Z())-1)<1e-8,'cylinder axes Z')
   need(eq(c.Location().Coord()[:2],(8,0)if r==2.5 else(0,0)),'cylinder axis address');cy.setdefault(r,[]).append(f)
  else:
   n=f.normalAt();p=f.Center()
   if abs(n.x)>.05 or abs(n.y)>.05:
    sx=-n.x/n.z;sy=-n.y/n.z;inter=p.z-sx*p.x-sy*p.y
    key=round(inter);need(key in (23,26,36,39) and key not in pl,'oblique plane intercept identity')
    need(eq((sx,sy),(.15,0)if key in(23,26)else(0,-.12),1e-8),'independent oblique plane slopes');pl[key]=f
 need(set(pl)=={23,26,36,39} and {k:len(v)for k,v in cy.items()}=={20:3,16:1,17:1,14:2,2.5:1},'exact groove floor/cylinder topology')
 for k,f in pl.items():
  rr,sl=(16,.15)if k in(23,26)else(17,.12);area=math.pi*(20**2-rr**2)*math.sqrt(1+sl**2)
  need(abs(f.Area()-area)<1e-5,'actual oblique annulus planar area')
 for r in(16,17):
  need(abs(cy[r][0].Area()-2*math.pi*r*3)<1e-5,'actual groove cylindrical floor area')
 ell=[]
 for e in s.Edges():
  if e.geomType()!='ELLIPSE':continue
  a=BRepAdaptor_Curve(e.wrapped);c=a.Ellipse();z=int(round(c.Location().Z()));rr=round(c.MinorRadius(),6);sl=.15 if z in(23,26)else .12
  need(z in(23,26,36,39)and rr in((16,20)if z in(23,26)else(17,20))and eq(c.Location().Coord(),(0,0,z)),'actual ellipse center and minor radius')
  need(abs(c.MajorRadius()-rr*math.sqrt(1+sl**2))<1e-8,'true ellipse major radius')
  for j in range(32):
   p=e.positionAt(j/32);need(abs(math.hypot(p.x,p.y)-rr)<1e-7 and abs(p.z-(z+.15*p.x if z in(23,26)else z-.12*p.y))<1e-7,'actual spatial ellipse source equation')
  ell.append([z,rr,c.MajorRadius()])
 need(len(ell)==8 and len({(z,r)for z,r,_ in ell})==8,'all eight distinct analytic ellipse edges')
 stations=[]
 for rr,z,k in ((16,23,.15),(17,36,-.12)):
  f=cy[rr][0]
  for a in range(10,360,20):
   t=math.radians(a);x=rr*math.cos(t);y=rr*math.sin(t);v=z+k*(x if rr==16 else y)
   p=V(x,y,v+1.5);need(f.distance(cq.Vertex.makeVertex(*p.toTuple()))<1e-6,'actual groove floor station')
   need(abs(abs(f.normalAt(p).dot(V(math.cos(t),math.sin(t),0)))-1)<1e-7,'actual radial cylinder normal')
   for rr0,want in ((rr-.1,True),(rr+.1,False)):
    q=V(rr0*math.cos(t),rr0*math.sin(t),v+1.5);need(s.isInside(q,1e-8)==want,'actual material/void groove floor')
   stations.append([rr,a,v,v+3])
 env=independent_env();need(env.isValid()and abs(env.Volume()-P['component_volumes_mm3']['outer_before_cuts'])<1e-5,'independent gross cylinder')
 void=env.cut(s).clean();sol=void.Solids();need(void.isValid()and len(sol)==3,'three independent actual cut components')
 actualvoid=[]
 for point,vm,bounds in [((18,0,23+.15*18+1.5),P['component_volumes_mm3']['remove_A'],(20,29)),((0,18,36-.12*18+1.5),P['component_volumes_mm3']['remove_B'],(33.6,41.4)),((8,0,2.5),P['component_volumes_mm3']['remove_H'],(0,5))]:
  h=[q for q in sol if q.isInside(V(*point),1e-8)];need(len(h)==1 and abs(h[0].Volume()-vm)<1e-5,'actual independent component volume')
  bb0=h[0].BoundingBox();need(eq([bb0.zmin,bb0.zmax],bounds,.0002),'independent component axial extent')
  actualvoid.append({'volume_mm3':h[0].Volume(),'z_min_max':[bb0.zmin,bb0.zmax]})
 hf=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Center().z-5)<1e-6 and abs(f.Center().x-8)<1e-6];need(len(hf)==1 and abs(hf[0].Area()-math.pi*2.5**2)<1e-6,'actual independent flat blind bottom')
 def strip(r,a):return 2*(a*math.sqrt(r*r-a*a)+r*r*math.asin(a/r))
 nominal=[2160-24-18-25,2160-24-18,math.pi*20**2-(strip(20,10)-strip(16,10))]
 actual=[]
 for point,n in ((V(0,0,0),V(0,1,0)),(V(0,0,0),V(1,0,0)),(V(0,0,24.5),V(0,0,1))):
  actual.append(sum(f.Area()for f in s.intersect(cq.Face.makePlane(300,300,point,n)).Faces()))
 need(eq(actual,nominal,.001),'actual three independent section areas')
 return s,views(s),{'nominal_volume_mm3':P['analytic_nominal_volume_mm3'],'actual_volume_mm3':s.Volume(),'actual_faces':17,'source_probes':len(P['probes']),'actual_cylinders':{str(k):len(v)for k,v in sorted(cy.items())},'actual_ellipse_edges':sorted(ell),'actual_independent_plane_offsets':[23,26,36,39],'actual_plane_slopes':[[.15,0],[0,-.12]],'actual_floor_stations':stations,'normal_width_reference':P['normal_width_reference'],'actual_void_components':actualvoid,'actual_separate_blind_flat_bottom':True,'actual_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0407',name='Ролик учебный с двумя разнонаклонными кольцевыми канавками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0407')
  ds=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in ds),'unsupported overpaint / masked physical ink')
  bins={};heads=[];curves=[]
  for dr in ds:
   w=(dr.get('width')or 0)/U;pp=[]
   if dr['type']=='s'and all(it[0]=='c'for it in dr['items'])and dr['items']:curves.append((dr,w))
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pp.extend((a,b))
   if dr['type']=='f'and pp:heads.append(pp)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10)
   return any(abs(v-w)<.004 and eq(q,a,.025)and eq(r,b,.025)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=0):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return(q[0]+d[0]*t,q[1]+d[1]*t)
  def arr(q,d):
   n=(-d[1],d[0]);b=plus(q,d,-2.7);need(any(all(any(eq(a,v,.045)for v in row)for a in(q,plus(b,n,.55),plus(b,n,-.55)))for row in heads),'actual directed dimension arrow');need(black(plus(q,d,-.7),1),'actual arrow ink')
  # Independent three-point circle fit (not renderer least squares); only admit
  # actual circular HLR samples with independent residual and actual PDF cubic.
  def ci(row):
   if len(row)<12:return None
   p0,p1,p2=np.array(row[0]),np.array(row[len(row)//3]),np.array(row[2*len(row)//3])
   a=np.array([2*(p1-p0),2*(p2-p0)]);b=np.array([p1@p1-p0@p0,p2@p2-p0@p0])
   if abs(np.linalg.det(a))<1e-8:return None
   c=np.linalg.solve(a,b);r=np.linalg.norm(p0-c)
   if not .1<r<100 or max(abs(np.linalg.norm(np.array(q)-c)-r)for q in row)>1e-6:return None
   return c,r
  counts=[];dense=0;native=0;native_ell=0;ellipse_approximation=[]
  for i,(fn,g)in enumerate(zip(FNS,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
    if len(row)>2 and l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2)and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):row=[a,b]
    cir=ci(row)
    if cir:
     c,r=cir;C=fn(c);r=2*r;P0=fn(row[0]);P1=fn(row[-1]);hits=[]
     for d,w in curves:
      if abs(w-.60)>.004:continue
      a=tuple(v/U for v in d['items'][0][1]);b=tuple(v/U for v in d['items'][-1][-1])
      if not ((eq(a,P0,.035)and eq(b,P1,.035))or(eq(a,P1,.035)and eq(b,P0,.035))):continue
      if all(abs(math.dist(tuple(v/U for v in q),C)-r)<.04 for q in (d['items'][0][1],d['items'][-1][-1])):
       err=0
       for it in d['items']:
        a0=np.array([tuple(v/U for v in r0)for r0 in it[1:]])
        for t in np.linspace(0,1,13):
         v=(1-t)**3*a0[0]+3*(1-t)**2*t*a0[1]+3*(1-t)*t*t*a0[2]+t**3*a0[3];err=max(err,abs(math.dist(v,C)-r))
       if err<max(.005,.00035*r):hits.append(d)
     need(hits,('actual bounded native circular cubic',i,P0,P1,r))
     for q in row:need(black(fn(q),1),'actual circular projection raster')
     native+=1;continue
    ellipse=None
    if i<2 and len(row)>12:
     for h,sl,r0 in ((23,.15,16),(23,.15,20),(26,.15,16),(26,.15,20),(36,.12,17),(36,.12,20),(39,.12,17),(39,.12,20)):
      rz=r0*sl
      vals=[abs((a/r0)**2+((b-h)/rz)**2-1)for a,b in row]
      if max(vals)<.02 and max(vals[0],vals[-1])<1e-6:
       ph=np.unwrap([math.atan2((b-h)/rz,a/r0)for a,b in row]);dv=np.diff(ph)
       if abs(ph[-1]-ph[0])<math.radians(.4) or (np.min(dv)<-1e-6 and np.max(dv)>1e-6):continue
       error=max(math.dist((a,b),(r0*math.cos(th),h+rz*math.sin(th)))for (a,b),th in zip(row,ph))
       need(error<.13,'HLR projection approximation outside selected analytic interval bound')
       ellipse=(h,r0,rz,float(ph[0]),float(ph[-1]),error,float(max(vals)));break
    if ellipse:
     h,rx,rz,theta0,theta1,errHLR,resHLR=ellipse;C=fn((0,h));rx*=2;rz*=2;P0=fn(row[0]);P1=fn(row[-1]);hits=[]
     for d,w in curves:
      if abs(w-.60)>.004:continue
      a=tuple(v/U for v in d['items'][0][1]);b=tuple(v/U for v in d['items'][-1][-1])
      if not ((eq(a,P0,.035)and eq(b,P1,.035))or(eq(a,P1,.035)and eq(b,P0,.035))):continue
      err=0
      for it in d['items']:
       a0=np.array([tuple(v/U for v in r0)for r0 in it[1:]])
       for t in np.linspace(0,1,21):
        v=(1-t)**3*a0[0]+3*(1-t)**2*t*a0[1]+3*(1-t)*t*t*a0[2]+t**3*a0[3]
        err=max(err,abs(((v[0]-C[0])/rx)**2+((v[1]-C[1])/rz)**2-1))
      if err<.0012:hits.append(d)
     need(hits,('actual bounded native ellipse cubic',i,P0,P1,rx,rz))
     # Exact analytic projection of independently verified spatial ellipse. HLR
     # is used for addressed visibility endpoints, not its approximated interior.
     for th in np.linspace(theta0,theta1,len(row)):
      q=(C[0]+rx*math.cos(th),C[1]-rz*math.sin(th));need(black(q,1),'actual corrected analytic ellipse raster')
     ellipse_approximation.append({'view':i,'center_z':h,'semiaxes_model_mm':[rx/2,rz/2],'angle_interval_deg':[math.degrees(theta0),math.degrees(theta1)],'HLR_parametric_distance_upper_model_mm':errHLR,'HLR_max_normalized_residual':resHLR})
     native_ell+=1;continue
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact actual physical 2:1',i,q,r));n=max(1,math.ceil(math.dist(q,r)));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual contour raster',i,q,r));dense+=1
   counts.append(n0)
  need(Counter(q['view']for q in ellipse_approximation)=={0:5,1:8},'exact selected ellipse visibility interval count')
  traces=p.get_texttrace()
  def text(t,x,y,tol=1.2):
   hits=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs(r['chars'][0][2][1]/U-y)<.15];need(len(hits)==1,('actual addressed text',t,x,y));return hits[0]
  def starttext(t,x,y):
   h=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs(r['chars'][0][2][0]/U-x)<.15 and abs(r['chars'][0][2][1]/U-y)<.15];need(len(h)==1,('actual addressed textual requirement',t));return h[0]
  cr=[]
  for q,o,d,lab,anchor in [((48,365),(-1,0),(0,-1),'А',(43,385)),((152,365),(1,0),(0,-1),'А',(157,385)),((100,313),(0,-1),(-1,0),'Б',(120,310)),((100,417),(0,1),(-1,0),'Б',(120,425)),((48,196),(-1,0),(0,1),'В',(43,178)),((152,196),(1,0),(0,1),'В',(157,178))]:
   sign=1 if o[0]*(-d[1])+o[1]*d[0]>0 else -1
   ev,keys=inspect(p,{'id':f'{lab}:{sign}','role':'cut','tip_mm':q,'direction':d,'shaft_width_mm':.30,'tick_width_mm':.8,'near_tick_end_sign':sign})
   need(not ev['issues']and len(keys)==3 and abs(ev['tick_length_mm']-8.2)<.003 and abs(ev['tick_actual_shaft_offset_mm']-2.5)<.003,'actual addressed full cut arrow '+str(ev['issues']));text(lab,*anchor);cr.append(ev)
  sight,sk=inspect(p,{'id':'Г','role':'sight','tip_mm':(151,158),'direction':(-1,0),'shaft_width_mm':.30})
  need(not sight['issues']and len(sk)==2,'actual displaced sight role '+str(sight['issues']));text('Г',164,170);text('Г',230,105)
  for t,x,y in [('А-А',380,105),('Б-Б',535,105),('В-В',700,105)]:text(t,x,y)
  def ht(a,b,y,ya,yb,lab,short=False):
   start,end=(a-5,b+5)if short else(a,b)
   need(exact((start,y),(end,y),.30)and exact((a,ya),(a,y+(-2 if y<ya else 2)),.30)and exact((b,yb),(b,y+(-2 if y<yb else 2)),.30),'actual horizontal size and extensions '+lab)
   arr((a,y),(1 if short else -1,0));arr((b,y),(-1 if short else 1,0));text(lab,(a+b)/2,y-(2 if short else 1.6))
  def vt(x,a,b,xa,xb,lab):
   need(exact((x,a),(x,b),.30)and exact((xa,a),(x+(-2 if x<xa else 2),a),.30)and exact((xb,b),(x+(-2 if x<xb else 2),b),.30),'actual vertical size and extensions '+lab)
   arr((x,a),(0,-1));arr((x,b),(0,1))
   need(any(''.join(chr(c[0])for c in t['chars'])==lab and abs((t['bbox'][0]+t['bbox'][2])/2/U-x)<5 and abs((t['bbox'][1]+t['bbox'][3])/2/U-(a+b)/2)<4 for t in traces),'actual vertical glyph '+lab)
  ht(72,128,118,125,125,'Ø28');ht(60,140,267,225,225,'Ø40');ht(100,116,17,65,65,'8',True)
  vt(33,125,245,72,72,'60');vt(171,225,245,140,128,'10');vt(171,125,145,128,140,'10')
  vt(438,188.2,194.2,412,412,'3');vt(592,171.08,177.08,569,569,'3');vt(438,235,245,401,401,'5')
  cols=(300,370,430,515,630);y=309;rows=[('Канавка','Ø дна*','Z на оси','Направление уклона'),('К1','32','23; 26','+X: 0,15'),('К2','34','36; 39','-Y: 0,12')]
  for j in range(len(rows)+1):need(exact((cols[0],y+11*j),(cols[-1],y+11*j),.30),'actual table row rule')
  for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column rule')
  for j,row in enumerate(rows):
   for a,b,tx in zip(cols,cols[1:],row):text(tx,(a+b)/2,y+8+11*j)
  for y,t in [(353,'К1: z=23+0,15x и z=26+0,15x.'),(362,'К2: z=36-0,12y и z=39-0,12y.'),(371,'Осевая ширина каждой канавки 3.'),(380,'Уклоны к XY: К1 8,53°; К2 6,84° (справ.).'),(389,'Отсчёт Z от нижнего торца; X, Y от оси.'),(398,'+X вправо на А-А; +Y вправо на Б-Б.'),(407,'Отверстие Ø5: центр X8; Y0; плоское дно.'),(416,'* Размер для справок.'),(425,'Обе крайние шейки Ø28.'),(434,'Ширина по нормали: К1 2,9668; К2 2,9786 (справ.).')]:starttext(t,300,y)
  for i,t in enumerate(('1. Материал, допуски и шероховатость не заданы.','2. Рабочие свойства, технология и контроль не заданы.','3. Учебный лист. Не для производства.')):starttext(t,652,504+9*i)
  FA,FB=FNS[4:6];FD=FNS[3]
  leads=[(FA((-16,22.1)),(330,186),(310,186),'Ø32'),(FB((-17,39.54)),(480,153),(461,153),'Ø34'),(FD((10.5,0)),(135,43),(155,43),'Ø5')]
  for q,b,e,lab in leads:
   need(exact(q,b,.30)and exact(b,e,.30),'independent actual radius/feature leader '+lab);d=tuple((a-b0)/math.dist(q,b)for a,b0 in zip(q,b));arr(q,d);text(lab,(b[0]+e[0])/2,b[1]-1.5)
  from centerlines import center_segments
  axis_segments=0
  for c in ((100,365),(100,65)):
   x,y=c
   for a,b in (((x-45,y),(x+45,y)),((x,y-45),(x,y+45))):
    for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual source centerline stroke');axis_segments+=1
  for a,b,c in [((116,57),(116,73),(116,65)),*[( (x,120),(x,250),(x,185))for x in(100,230,380,535)]]:
   for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual source centerline stroke');axis_segments+=1
  def ratio(fn,pts):
   total=dark=0
   for p0 in pts:
    x,y=fn(p0);v=im[round((y-.4)*U*4):round((y+.4)*U*4),round((x-.4)*U*4):round((x+.4)*U*4)];total+=v.size;dark+=int((v<140).sum())
   return dark/total
  hatch=[]
  for i,fn in enumerate(FNS[4:6]):
   for n,pts,mat in [('wall',[(x,30.5)for x in np.linspace(3,12,31)],True),('A_cut',[(r,24.5+.15*r if i==0 else 25.6)for r in np.linspace(17,19,17)],False),('B_cut',[(r,37.5 if i==0 else 37.5-.12*r)for r in np.linspace(17.6,19.5,17)],False)]:
    v=ratio(fn,pts);need(v>.014 if mat else v<.02,('actual section hatch/void',i,n,v));hatch.append((i,n,v))
  for n,pts,mat in [('material',[(r,0)for r in np.linspace(2,12,31)],True),('A_missing_ring',[(0,r)for r in np.linspace(17,19,17)],False)]:
   v=ratio(FNS[6],pts);need(v>.014 if mat else v<.02,('actual transverse section hatch/void',n,v));hatch.append((2,n,v))
  return {'actual_HLR_segments':counts,'actual_contour_raster_samples':dense,'actual_native_circle_arcs':native,'actual_native_ellipse_arcs':native_ell,'HLR_ellipse_approximation_receipts':ellipse_approximation,'actual_cut_roles':cr,'actual_sight_role':sight,'actual_dimension_spans':9,'actual_feature_leaders':3,'actual_axis_segments':axis_segments,'actual_independent_table_cells':12,'actual_hatch_regions':hatch,'aux':aux}
def main(light=False):
 step=ROOT/'SPURV-0407.step';pdf=ROOT/'SPURV-0407.pdf';s,gs,cad=check_model(step);ev=check_pdf(pdf,s,gs);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap')
 if light:print('LIGHT PASS',cad['actual_volume_mm3'],ev['actual_contour_raster_samples'],ev['actual_native_circle_arcs'],ev['actual_native_ellipse_arcs'],flush=True);return
 bad=[];equal={}
 with tempfile.TemporaryDirectory()as td:
  x=Path(td)
  for m in ['A_mirror_same_volume','B_mirror_same_volume','A_shift_same_volume','B_rotate_same_volume','H_mirror_same_volume','depth_swap_same_volume','A_flat_same_volume','B_flat_same_volume','wrong_A_width','wrong_B_width','wrong_A_radius','wrong_H_depth','H_through','B_near_shoulder','missing_A','missing_B','missing_H']:
   q=x/(m+'.step');make_model(q,m)
   if 'same_volume' in m:
    shape=cq.importers.importStep(str(q)).val();equal[m]=shape.Volume()-s.Volume();need(abs(equal[m])<1e-5,'same-volume trap')
   try:check_model(q)
   except AssertionError as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for m in ['faceted_arcs','wrong_scale_B','missing_rear_B','missing_hatch_A','wrong_caption','reverse_А','reverse_sight','wrong_offset','short_stroke','wrong_height_label','wrong_width_A','wrong_width_B','wrong_H_depth_label','wrong_H_offset_label','wrong_slope','wrong_A_address','wrong_B_address','wrong_H_address','missing_axis','invent_Ra']:
   q=x/(m+'.pdf');render(step,q,m)
   try:check_pdf(q,s,gs)
   except (AssertionError,ValueError)as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for name,box in [('mask_contour',(59,143,62,149)),('mask_cut',(43,362,49,369)),('mask_table',(320,323,350,330))]:
   q=x/(name+'.pdf')
   with fitz.open(pdf)as d:d[0].draw_rect(fitz.Rect(*(v*U for v in box)),fill=(1,1,1),color=None,overlay=True);d.save(q)
   try:check_pdf(q,s,gs)
   except AssertionError as e:bad.append({'mutation':name,'reason':str(e)});print('REJECT',name,e,flush=True)
   else:raise AssertionError('FALSE PASS '+name)
  again=x/'repeat.pdf';render(step,again);need(sha(again)==sha(pdf),'exact actual PDF replay')
 report={'status':'educational_verified_only','designation':'СПУРВ.0407','cad':cad,'pdf':ev,'glyph':glyph,'negative_count':len(bad),'rejected_negatives':bad,'actual_same_volume_negative_deltas_mm3':equal,'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'counts_toward_target':False,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(bad),flush=True)
if __name__=='__main__':main('--light'in sys.argv)
