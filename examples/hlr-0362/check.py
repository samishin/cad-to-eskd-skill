import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import views,make_model,validate_authority

from section_geometry import closed_loops
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t
def area(lp):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(lp,lp[1:]+lp[:1])))/2
def pt(r,t):a=math.radians(t);return (r*math.cos(a),r*math.sin(a))
def expected_material(x,y,z):
 r=math.hypot(x,y);t=math.degrees(math.atan2(y,x))%360
 return 0<z<24 and (r<42 or any(math.dist((x,y),pt(42,k*36))<8 for k in range(10)))and r>8 and not (z>19 and math.dist((x,y),(15,9))<8)and not(z<7 and 24<r<32 and 150<t<205)
def lens(r,s,d):return r*r*math.acos((d*d+r*r-s*s)/(2*d*r))+s*s*math.acos((d*d+s*s-r*r)/(2*d*s))-.5*math.sqrt((-d+r+s)*(d+r-s)*(d-r+s)*(d+r+s))
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':6,'CYLINDER':24},'actual cylinders/planes')
 vol=24*(math.pi*42**2+10*(math.pi*8**2-lens(42,8,42))-math.pi*8**2)-5*math.pi*8**2-7*math.radians(55)/2*(32**2-24**2)
 need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.zmin,bb.zmax),(-50,50,0,24)),'actual bbox')
 cy=[];planes=[];root=[];lobes=[]
 for f in s.Faces():
  b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   c=q.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
   if abs(c.Radius()-42)<1e-8:root.append(f)
   if abs(c.Radius()-8)<1e-8 and math.hypot(*c.Location().Coord()[:2])>40:lobes.append((f,c.Location().Coord()[:2]))
  else:planes.append((f.Center().toTuple(),f.Area(),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
 alpha=math.acos(1-8**2/(2*42**2));beta=math.acos(-8/(2*42));need(len(root)==10 and len(lobes)==10,'ten actual root and ten lobe arc surfaces')
 need(all(abs(f.Area()-42*(math.radians(36)-2*alpha)*24)<1e-5 for f in root),'actual root arc sweep')
 for k in range(10):
  xy=pt(42,k*36);need(sum(eq(q[1][:2],xy)and abs(q[0]-8)<1e-8 and abs(q[3]-8*2*beta*24)<1e-5 and eq(q[4],(0,24))for q in cy)==1,'actual distinct lobe center/radius/sweep')
 for r,xy,z0,z1,a0 in[(8,(0,0),0,24,2*math.pi*8*24),(8,(15,9),19,24,2*math.pi*8*5),(24,(0,0),0,7,24*math.radians(55)*7),(32,(0,0),0,7,32*math.radians(55)*7)]:need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],xy)and abs(q[3]-a0)<1e-5 and eq(q[4],(z0,z1))for q in cy)==1,'actual independent bore/P/Q address')
 shared=[]
 for f,xy in lobes:
  theta=math.atan2(xy[1],xy[0]);join=[]
  for g in root:
   for e in f.Edges():
    if any(e.isSame(h)for h in g.Edges()):
     v=e.positionAt(.5);p=v.toTuple();expect=[(42*math.cos(theta+t),42*math.sin(theta+t),12)for t in(-alpha,alpha)];need(any(eq(p,q)for q in expect),'actual lobe root seam position');dot=f.normalAt(v).dot(g.normalAt(v));need(abs(dot-8/(2*42))<1e-7 and abs(dot)<.99,'actual NONtangent root/lobe join');join.append((p,dot))
  need(len(join)==2,'two actual non-tangent root joins per lobe');shared.extend(join)
 for deg in(150,205):
  p=(*pt(28,deg),3.5);need(sum(eq(q[0],p)and abs(q[1]-56)<1e-5 for q in planes)==1,'actual independent Q azimuth plane')
 need(sum(eq(q[0],(15,9,19))and abs(q[1]-64*math.pi)<1e-5 for q in planes)==1,'actual P floor')
 cnt=Counter();probes=0
 for x in np.arange(-50.37,50,3.8):
  for y in np.arange(-48.23,48,3.9):
   for z in(.3,6.7,7.3,12,18.7,19.3,23.7):
    p=(x,y,z);need(s.isInside(V(*p),1e-8)==expected_material(*p),('actual material/void witness',p));cnt['material'if expected_material(*p)else'void']+=1
 for k in range(10):
  for r,dt in[(47,0),(49.9,0),(50.1,0),(42.1,18),(41.9,18),(7.9,0),(8.1,0)]:
   for z in(1,12,23):
    p=(*pt(r,k*36+dt),z);need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual lobe/root or bore address');probes+=1
 for deg in(0,45,90,135,180,225,270,315):
  for rr in(7.9,8.1):
   for z in(18.9,19.1,23.9):
    p=(15+rr*math.cos(math.radians(deg)),9+rr*math.sin(math.radians(deg)),z);need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual P independent normal');probes+=1
 for deg in(149.9,150.1,177.5,204.9,205.1):
  for rr in(23.9,24.1,28,31.9,32.1):
   for z in(.1,6.9,7.1):
    p=(*pt(rr,deg),z);need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual Q rear normal and edge');probes+=1
 gs=views(s);areas=[sorted(area(lp)for lp in closed_loops(g['section']))for g in gs[3:]]
 rootx=math.sqrt(42**2-9**2);dr=math.radians(2.5);reach=42*math.cos(dr)+math.sqrt(8**2-42**2*math.sin(dr)**2);a=2*rootx*24-16*5-7*(math.sqrt(32**2-9**2)-math.sqrt(24**2-9**2));b=(reach-8)*24;exp=[[a],[b-56,b]];need(all(eq(a,b)for a,b in zip(areas,exp)),'analytic exact section areas')
 exact_areas=[]
 for p,n in[((0,9,12),(0,1,0)),((0,0,12),(*pt(1,267.5),0))]:
  q=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));exact_areas.append(sorted(f.Area()for f in q.Faces()))
 need(all(eq(a,b)for a,b in zip(exact_areas,exp)),'exact BRep section material areas')
 return s,gs,{'faces':30,'actual_cylinders':cy,'actual_planes':planes,'actual_non_tangent_root_lobe_joins':shared,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'actual_normal_address_witnesses':probes,'actual_exact_BRep_section_areas_mm2':exact_areas,'A_also_crosses_Q':True}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0362',name='Диск учебный с криволинейными выступами',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0362')
  # This flat black drawing profile does not permit opaque nonblack overpaint (including local white masks).
  paths=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.)) and (r.get('color') is None or r.get('color')==(0.,0.,0.)) for r in paths),'unsupported overpaint / masked physical ink')
  bins={};arrows=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03) and eq(r,b,.03) for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=1):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return (q[0]+t*d[0],q[1]+t*d[1])
  def unit(v):l=math.hypot(*v);return(v[0]/l,v[1]/l)
  def arr(q,d,big=False):
   d=unit(d);h=5.5 if big else 2.7;b=plus(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
   need(any(all(any(eq(a,v,.045)for v in row)for a in (q,plus(b,n,w),plus(b,n,-w)))for row in arrows),'physical directed arrow actual fill');need(black(plus(q,d,-.7)),'actual arrow ink')
  F=lambda q:(155+2*q[0],70-2*q[1]);T=lambda q:(155+2*q[0],190-2*q[1]);D=lambda q:(410+2*q[0],190-2*q[1]);A=lambda q:(650+2*q[0],130-2*q[1]);B=lambda q:(650+2*q[0],320-2*q[1]);G=lambda q:(360+5*(q[0]-42),430-5*(q[1]-8));fns=(F,T,D,A,B)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  for q,r in [((280,22),(280,70)),((620,82),(620,92)),((594,306),(594,320))]:need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  for q,r in [((255,22),(282,22)),((255,70),(282,70)),((636,82),(618,82)),((636,92),(618,92)),((602,306),(592,306)),((602,320),(592,320))]:need(exact(q,r,.30),'actual geometric extension')
  marks=[((40,172),(-1,0),(0,1),'А',(37,156)),((270,172),(1,0),(0,1),'А',(285,156))];aa=math.radians(177.5);u=(math.cos(aa),math.sin(aa));direction=(math.sin(aa),-math.cos(aa))
  for k in(1,-1):
   out=(k*u[0],k*u[1]);q=(410+120*out[0],190+120*out[1]);marks.append((q,out,direction,'Б',(q[0]+(-9 if k==1 else 12),q[1]-12)))
  for q,out,d0,t,lab in marks:
   outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact(plus(q,d0,-13),q,.30),'actual open stroke 8 mm and arrow 2.5mm from outside end');arr(q,d0,True);need(abs(math.dist(outer,q)-2.5)<1e-9 and abs(math.dist(outer,inner)-8)<1e-9,'open stroke geometry')
  need(exact((275,88),(275,76),.30),'actual opposite sight');arr((275,76),(0,-1),True)
  rr=math.sqrt(.5);ray=lambda r,t:D((r*math.cos(math.radians(t)),-r*math.sin(math.radians(t))))
  leaders=[(T((-8*rr,-8*rr)),(55,290),(95,290)),(T((15+8*rr,9+8*rr)),(235,122),(268,122)),(T(pt(42,198)),(155+118*math.cos(math.radians(198)),190-118*math.sin(math.radians(198))),(25,190-118*math.sin(math.radians(198)))),(ray(32,165),(410+94*math.cos(math.radians(165)),190+94*math.sin(math.radians(165))),(295,190+94*math.sin(math.radians(165)))),(ray(24,195),(410+98*math.cos(math.radians(195)),190+98*math.sin(math.radians(195))),(293,190+98*math.sin(math.radians(195)))),(G((46,8*math.sqrt(3)/2)),(360+85*.5,470-85*math.sqrt(3)/2),(448,470-85*math.sqrt(3)/2))]
  for (q,el,end),ctr in zip(leaders,[(155,190),(185,172),(155,190),(410,190),(410,190),(360,470)]):
   need(exact(q,el,.30)and exact(el,end,.30),'actual addressed radius/diameter leader');arr(q,(q[0]-el[0],q[1]-el[1]));a0=unit((q[0]-ctr[0],q[1]-ctr[1]));a1=unit((el[0]-q[0],el[1]-q[1]));need(abs(a0[0]*a1[1]-a0[1]*a1[0])<1e-8 and a0[0]*a1[0]+a0[1]*a1[1]>.99,'actual radial line through true circle centre')
  for deg in(0,36):need(exact(ray(22,deg),ray(42,deg),.30),'actual angular centre rays')
  for deg in(150,205):need(exact(ray(32,deg),ray(39,deg),.30),'actual Q radial edges extension')
  need(exact(ray(18,150),ray(24,150),.30)and exact((410,190),ray(18,0),.30),'actual angle initial and positive X reference rays')
  for r,start,sweep in[(44,-36,36),(36,-150,150),(72,-205,55)]:
   a0=math.radians(start);a1=math.radians(start+sweep);a=(410+r*math.cos(a0),190-r*math.sin(a0));b=(410+r*math.cos(a1),190-r*math.sin(a1));arr(a,(math.sin(a0),math.cos(a0)));arr(b,(-math.sin(a1),-math.cos(a1)))
   need(any(abs((z.get('width')or 0)/U-.30)<.005 and any(it[0]=='c'and eq(tuple(v/U for v in it[1]),a,.05)for it in z['items'])and any(it[0]=='c'and eq(tuple(v/U for v in it[-1]),b,.05)for it in z['items'])for z in paths),'actual angular arc endpoints');need(black((410+r*math.cos((a0+a1)/2),190-r*math.sin((a0+a1)/2))),'actual angular arc ink')
  from centerlines import check_cross,center_segments
  axis_count=0
  for c in((155,190),(410,190)):
   check_cross(p,c)
   for a,b in[((c[0]-107,c[1]),(c[0]+107,c[1])),((c[0],c[1]-102),(c[0],c[1]+102))]:
    for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual dash-dot centreline');axis_count+=1
  c=T((15,9));check_cross(p,c)
  for a,b in[((c[0]-19,c[1]),(c[0]+19,c[1])),((c[0],c[1]-19),(c[0],c[1]+19))]:
   for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual P dash-dot centreline');axis_count+=1
  for q in[T(pt(42,k*36))for k in range(10)]+[D(pt(42,-k*36))for k in(0,1)]:need(exact((q[0]-3,q[1]),(q[0]+3,q[1]),.30)and exact((q[0],q[1]-3),(q[0],q[1]+3),.30)and black(q),'actual individual lobe centre cross')
  src=T((42,8));need(any(abs((z.get('width')or 0)/U-.30)<.004 and eq(tuple(v/U for v in z['rect']),(src[0]-18,src[1]-18,src[0]+18,src[1]+18),.04)and len(z['items'])==4 and all(it[0]=='c'for it in z['items'])for z in paths),'actual source marker circle')
  need(exact((src[0]+18*rr,src[1]-18*rr),(265,139),.30)and exact((265,139),(293,139),.30),'actual detail source marker leader')
  clips=[z for z in p.get_drawings(extended=True)if z['type']=='clip'and eq(tuple(v/U for v in z['scissor']),(315,385,405,475),.04)and len(z['items'])==4 and all(it[0]=='c'for it in z['items'])];need(len(clips)==1,'actual circular detail clip 5:1')
  detail=0;outside=[]
  for row in gs[1]['sharp']+gs[1]['silhouette']:
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)<1e-8:continue
    q,r=G(a),G(b);dist=math.dist(plus(q,(r[0]-q[0],r[1]-q[1]),.5),(360,430))
    if dist<44.6:need(exact(q,r,.60)and black(plus(q,(r[0]-q[0],r[1]-q[1]),.5),0),'actual true detail contour 5:1');detail+=1
    elif 46<dist<54 and 306<q[0]<414 and 376<q[1]<484:outside.append(black(plus(q,(r[0]-q[0],r[1]-q[1]),.5),0))
  need(detail>10 and outside and sum(outside)==0,'actual circular clip hides extended contours outside source');
  def distance(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,z))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],range(-49,50,2)),(1,B,gs[4],range(-49,50,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rrs.append(fn(q))
   need(rrs and all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,24,.7):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<24 or min(distance((x,z),a,b)for a,b in sec+full)<.45:continue
     p0=V(-x,9,z)if i==0 else V(*pt(-x,177.5),z);j=int(s.isInside(p0,1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for t,x,y in [('А-А',650,70),('Б-Б',650,260),('Г',410,78),('Г',292,85),('X',264,202),('Y',162,88),('0',243,199),('O',149,201),('P',190,149),('Q',355,212),('⌀16',75,288.5),('⌀16',251.5,120.5),('R42',(155+118*math.cos(math.radians(198))+25)/2,190-118*math.sin(math.radians(198))-1.5),('R32',(410+94*math.cos(math.radians(165))+295)/2,190+94*math.sin(math.radians(165))-1.5),('R24',(410+98*math.cos(math.radians(195))+293)/2,190+98*math.sin(math.radians(195))-1.5),('R8 (10 мест)',(360+85*.5+448)/2,470-85*math.sqrt(3)/2-1.5),('В',279,137.5),('В',355.56,374),('(5:1)',363.5,374),('36°',410+55*math.cos(math.radians(18)),190+55*math.sin(math.radians(18))),('150°',410+43*math.cos(math.radians(75)),190+43*math.sin(math.radians(75))),('55°',410+82*math.cos(math.radians(177.5)),190+82*math.sin(math.radians(177.5))+10)]:tx(t,x,y)
  tx('24',278,46,rot=True);tx('5',618,87,rot=True);tx('7',592,313,rot=True)
  for q,out,d0,t,lab in marks:tx(t,*lab)
  cols=(45,105,155,205,265);rows=[('Элемент','X','Y','Глубина'),('P','15','9','см.А-А'),('Q','0','0','см.Б-Б')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,383+11*i)
  for i,t in enumerate(['1. 10 круговых выступов; шаг угла 36°.','   Стыки с корнем не касательны.','2. P — передний, Q — задний карман.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,450+9*i,True)
  for i,t in enumerate(['X — луч через центр выступа 0.','Y — против часовой при взгляде с +Z.','10 центров на окружности корня R42.','На виде Г направление углов зеркально.','А-А также пересекает часть Q.']):tx(t,45,421+10*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':5,'actual_detail_5_to_1_segments':detail,'actual_detail_outside_clip_blank':len(outside),'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':4,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_angular_reference':3,'actual_axis_segments':axis_count,'actual_individual_lobe_centres':12,'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0362.step';pdf=ROOT/'SPURV-0362.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('root_R','nine_lobes','lobe_phase','lobe_R','bore_missing','P_missing','P_shift','P_reflect','P_through','P_depth','Q_missing','Q_phase','Q_sweep','Q_inner','Q_outer','Q_through','Q_depth'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('lobe_phase','P_shift','P_reflect','Q_phase'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_hatch_A','missing_hatch_B','reverse_А','reverse_Б','reverse_Г','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_thickness','solid_axis','wrong_bore','wrong_P_d','wrong_root','wrong_P_depth','wrong_increment','wrong_Q_start','wrong_Q_sweep','wrong_Q_outer','wrong_Q_inner','wrong_Q_depth','missing_detail_mark','missing_detail_clip','wrong_detail_scale','wrong_detail_caption','wrong_lobe_R','wrong_P_coord','wrong_radial_direction','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(65,21,95,23)),('masked_detail',(352,426,385,445)),('masked_R42',(26,221,43,228)),('masked_table',(119,391,140,397)),('masked_cut',(38,170,42,175))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','norm_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['requirements_unknown']['material']='steel'
   if mode=='tolerance_invent':raw['requirements_unknown']['tolerances']=.1
   if mode=='roughness_invent':raw['requirements_unknown']['surface_roughness']=3.2
   if mode=='norm_invent':raw['requirements_unknown']['tooth_standard']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0362','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
