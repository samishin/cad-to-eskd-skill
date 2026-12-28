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
def expected_material(x,y,z):
 a=0<x<126 and 0<y<88 and 0<z<26
 r0=math.hypot(x,y);r1=math.hypot(x-126,y-88)
 A=22<r0<30 and 16<z<26
 B=27<r1<37 and (18<z<26 or z<=18 and (r1-32)**2+(z-18)**2<25)
 return (a and not A and not B)or (54<x<70 and -16<y<0 and 6<z<20+y/2)or(47<x<82 and 30<y<54 and -4<z<0)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':19,'CYLINDER':4,'TORUS':1},'true actual torus/cylinder/plane faces')
 vol=126*88*26-80*26*math.pi/2-(80+25*math.pi/2)*32*math.pi/2+16*16*10+35*24*4
 need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,126,-16,88,-4,26)),'actual bbox')
 cy=[];planes=[];tor=[];tf=None;cf=[]
 for f in s.Faces():
  b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':c=q.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)));cf.append(f)
  elif f.geomType()=='TORUS':c=q.Torus();tor.append((c.MajorRadius(),c.MinorRadius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)));tf=f
  else:planes.append((f.Center().toTuple(),q.Plane().Axis().Direction().Coord(),f.Area(),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
 for r,xy,z0,z1 in[(22,(0,0),16,26),(30,(0,0),16,26),(27,(126,88),18,26),(37,(126,88),18,26)]:need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],xy)and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-r*math.pi/2*(z1-z0))<1e-5 and eq(q[4],(z0,z1))for q in cy)==1,'actual addressed channel cylindrical side')
 t=tor[0];need(eq(t[:2],(32,5))and eq(t[2],(126,88,18))and abs(abs(t[3][2])-1)<1e-8 and abs(t[4]-32*5*math.pi**2/2)<1e-5 and eq(t[5],(13,18)),'actual half toroidal bottom')
 tangent=[]
 for f in cf:
  for e in f.Edges():
   if any(e.isSame(q)for q in tf.Edges()):
    for t0 in(.1,.3,.5,.7,.9):
     p=e.positionAt(t0);en=tf.normalAt(p);cn=f.normalAt(p);need(abs(en.dot(cn)-1)<1e-8,'actual tangent shared edge');tangent.append(p.toTuple())
 need(len(tangent)==10,'two true shared tangent edges')
 for xy,z,aa in[((64.5,42),-4,840),((16.682702752812,16.682702752812),16,((30**2-22**2)*math.pi/4))]:need(sum(eq(q[0][:2],xy,1e-5)and abs(q[0][2]-z)<1e-7 and abs(q[2]-aa)<1e-6 for q in planes)==1,'actual floor/pad area address')
 need(sum(eq(q[0],(62,-8,16))and eq(q[1],(0,1/math.sqrt(5),-2/math.sqrt(5)))and abs(q[2]-16*math.hypot(16,8))<1e-5 for q in planes)==1,'actual tongue independent slope direction')
 cnt=Counter();probes=0
 for x in np.arange(.17,126,3.3):
  for y in np.arange(-15.73,88,3.7):
   for z in(-3.7,.3,5.7,6.3,11.7,12.3,12.7,13.3,15.7,16.3,17.7,18.3,19.7,20.3,25.7):
    p=(x,y,z);need(s.isInside(V(*p),1e-8)==expected_material(*p),('actual material/void witness',p));cnt['material'if expected_material(*p)else'void']+=1
 for aa in(5,25,45,65,85):
  for deg,cx,cy,r0,rad,z0 in[(aa,0,0,26,4,16),(180+aa,126,88,32,5,18)]:
   t0=math.radians(deg)
   for dr in(-rad-.1,-rad+.1,0,rad-.1,rad+.1):
    for z in(12.9,13.1,15.9,16.1,17.9,18.1,25.9):
     p=(cx+(r0+dr)*math.cos(t0),cy+(r0+dr)*math.sin(t0),z);need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual radial normal-profile station');probes+=1
 for x,y,z in [(26,.1,17),(.1,26,17),(94,87.9,17),(125.9,56,17),(26,.1,15.9),(94,87.9,12.9),(55,-15.9,6.1),(55,-15.9,12.1),(62,-8,15.9),(62,-8,16.1),(62,-.1,19.8),(62,-.1,20.1),(47.1,42,-3.9),(46.9,42,-3.9),(81.9,42,-3.9),(82.1,42,-3.9)]:need(s.isInside(V(x,y,z),1e-7)==expected_material(x,y,z),'actual open edge or wedge/pad station');probes+=1
 gs=views(s);exact_areas=[];q=math.sqrt(.5)
 for p,n in[((44,44,13),(-q,q,0)),((82,44,13),(q,-q,0)),((62,36,13),(1,0,0))]:
  a=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));need(len(a.Faces())==1,'one actual connected material section');exact_areas.append(a.Area())
 wanted=[88*math.sqrt(2)*26+7*math.sqrt(2)*4-80,88*math.sqrt(2)*26+14*math.sqrt(2)*4-(80+25*math.pi/2),88*26+16*10+24*4];need(eq(exact_areas,wanted,1e-5),'exact BRep section material areas')
 approx=[sum(area(lp)for lp in closed_loops(g['section']))for g in gs[3:]];need(eq(approx,exact_areas,.02),'section sampling tessellation error bounded separate from true BRep area')
 return s,gs,{'faces':24,'actual_cylinders':cy,'actual_torus':tor,'actual_tangent_shared_edges':2,'actual_tangent_witnesses':tangent,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'actual_normal_address_witnesses':probes,'actual_exact_BRep_section_areas_mm2':exact_areas,'section_sampled_areas_mm2':approx}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0358',name='Образец держателя декоративных световодов',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0358')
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
  F=lambda q:(75+2*q[0],105-2*q[1]);T=lambda q:(75+2*q[0],340-2*q[1]);D=lambda q:(430+2*q[0],140-2*q[1]);A=lambda q:(330+2*q[0],465-2*q[1]);B=lambda q:(730+2*q[0],465-2*q[1]);C=lambda q:(700+2*q[0],100-2*q[1]);fns=(F,T,D,A,B,C)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=g['section'] if i in(3,4) else h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),0),'actual black contour raster');dense+=1
   count.append(n0)
  for q,r in [((75,133),(327,133)),((65,53),(65,105)),((712,140),(712,316)),((270,395),(286,395)),((279,413),(279,433)),((785,413),(785,429)),((700,25),(732,25))]:need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  need(exact((579,94),(579,114),.30)and exact((592,100),(577,100),.30)and exact((592,108),(577,108),.30),'actual pad height extension');arr((579,100),(0,1));arr((579,108),(0,-1))
  for q,r in [((75,105),(75,135)),((327,105),(327,135)),((75,53),(63,53)),((75,105),(63,105)),((682,140),(714,140)),((682,316),(714,316)),((270,413),(270,393)),((286,413),(286,393)),((286,413),(277,413)),((286,433),(277,433)),((676,413),(787,413)),((676,429),(787,429)),((700,60),(700,23)),((732,76),(732,23))]:need(exact(q,r,.30),'actual extension from feature')
  rr=math.sqrt(.5);marks=[((75,340),(-rr,rr),(rr,rr),'А',(-10,22)),((251,164),(rr,-rr),(rr,rr),'А',(13,-13)),((327,164),(rr,-rr),(-rr,-rr),'Б',(12,-13)),((151,340),(-rr,rr),(-rr,-rr),'Б',(-9,22)),((199,164),(0,-1),(1,0),'В',(-20,-2)),((199,372),(0,1),(1,0),'В',(-20,4))]
  for corner,out,d0,t,delta in marks:
   q=plus(corner,out,12);outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact(plus(q,d0,-13),q,.30),'actual open stroke 8 mm and arrow 2.5mm from outside end');arr(q,d0,True);need(abs(math.dist(outer,q)-2.5)<1e-9 and abs(math.dist(outer,inner)-8)<1e-9,'open stroke geometry')
  need(exact((347,125),(347,113),.30),'actual bottom sight');arr((347,113),(0,-1),True)
  def pt(c,r,t):a=math.radians(t);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
  c0,c1=(75,340),(327,164);q0=pt(c0,52,25);e0=pt(c0,90,25);q1=pt(c1,64,200);e1=pt(c1,94,200);r0=(666+5*math.sqrt(2),429+5*math.sqrt(2));el=(630,393)
  for q,e,end in [(q0,e0,(205,e0[1])),(q1,e1,(185,e1[1])),(r0,el,(590,393))]:need(exact(q,e,.30)and exact(e,end,.30),'actual radial dimension leader through own axis');arr(q,(q[0]-e[0],q[1]-e[1]))
  # Mean radius on actual dash segments, physical visible gap elsewhere, not a solid line. Match true arc endpoints.
  arc_count=0;gap_ink=[];expected_arcs=[]
  for c,r,start in[(c0,52,0),(c1,64,180)]:
   at=0;i=0;total=math.pi*r/2;pattern=(10,3,1,3)
   while at<total-1e-8:
    ln=min(pattern[i%4],total-at);a=pt(c,r,start+math.degrees(at/r));b=pt(c,r,start+math.degrees((at+ln)/r));mid=pt(c,r,start+math.degrees((at+ln/2)/r))
    if i%2==0:
     need(any(abs((z.get('width')or 0)/U-.30)<.005 and any(it[0]=='c'and eq(tuple(v/U for v in it[1]),a,.05)for it in z['items'])and any(it[0]=='c'and eq(tuple(v/U for v in it[-1]),b,.05)for it in z['items'])for z in paths),'actual mean axis curved dash');need(black(mid),'actual axis curve ink');arc_count+=1;expected_arcs.append((c,r,a,b))
    elif ln>1.5:gap_ink.append(black(mid,0))
    at+=ln;i+=1
  actual_arcs=[]
  for z in paths:
   if abs((z.get('width')or 0)/U-.30)>.005:continue
   cs=[it for it in z['items']if it[0]=='c']
   if not cs:continue
   a,b=tuple(v/U for v in cs[0][1]),tuple(v/U for v in cs[-1][-1])
   for c,r in((c0,52),(c1,64)):
    if abs(math.dist(a,c)-r)<.04 and abs(math.dist(b,c)-r)<.04:actual_arcs.append((c,r,a,b))
  need(len(actual_arcs)==arc_count and all(any(eq(a,b,.05)and eq(p,q,.05)and eq(u,v,.05)for b,j,q,v in expected_arcs if j==i)for a,i,p,u in actual_arcs),'no extra or solid mean-axis curve')
  need(gap_ink and sum(gap_ink)<=1,'actual dash-dot gaps remain blank')
  def distance(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,z))
  roughs=[('A.floor',A((-23,16)),(300,387),(325,387),'Ra 3,2',A,gs[3]['section']),('B.round_floor',B((-32,13)),(700,386),(720,386),'Ra 1,6',B,gs[4]['section']),('pad.bottom',C((-42,-4)),(600,120),(610,120),'Ra 3,2',C,gs[5]['section'])]
  for address,face,el,tip,ra,fn,rows in roughs:
   seg=[(fn(a),fn(b))for row in rows for a,b in zip(row,row[1:])];need(min(distance(face,a,b)for a,b in seg)<.02,'actual physical surface anchor')
   need(exact(face,el,.30)and exact(el,tip,.30),'actual roughness leader and shelf address');arr(face,(face[0]-el[0],face[1]-el[1]));x,y=tip;a=(x-4/math.sqrt(3),y-4);b=(x+7.8/math.sqrt(3),y-7.8);c=(x+4/math.sqrt(3),y-4);e=(x+28,y-7.8)
   need(exact(a,tip,.30)and exact(tip,b,.30)and exact(b,e,.30)and not exact(a,c,.30),'actual unspecified-method roughness sign, no removal bar')
  hatches=[];rears=[];absent=[]
  for i,fn,g,xx in[(0,A,gs[3],range(-123,-1,2)),(1,B,gs[4],range(-123,-1,2)),(2,C,gs[5],range(-87,16,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rearpts=[];missing=0
   for a,b in full:
    q=plus(a,(b[0]-a[0],b[1]-a[1]),.5)
    if min(distance(q,x,y)for x,y in sec)>.4:
     if i<2:need(not exact(fn(a),fn(b),.60),'removed section must exclude real rear-only contours');missing+=1
     else:rearpts.append(fn(q))
   if i<2:need(missing>0,'actual distinct rear-only contour witnesses');absent.append(missing)
   else:need(all(black(q)for q in rearpts),'actual full section rear-only ink');rears.append(len(rearpts))
   cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(-3.7,26,.7):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not -4<z<26 or min(distance((x,z),a,b)for a,b in sec+(full if i==2 else []))<.45:continue
     p0=V(-x*rr,-x*rr,z)if i==0 else V(126+x*rr,88+x*rr,z)if i==1 else V(62,-x,z)
     j=int(s.isInside(p0,1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for t,x,y in [('А-А',205,402),('Б-Б',605,402),('В-В',624,17),('Г',455,124),('126±0,2',201,131.4),('Г',360,120),('R26±0,1',(e0[0]+205)/2,e0[1]-1.5),('R32±0,1',(e1[0]+185)/2,e1[1]-1.5),('8±0,1',278,393.4),('R5±0,1',610,391.5),('16',716,23.4),('4±0,1',563,115)]:tx(t,x,y)
  for corner,out,d0,t,delta in marks:q=plus(corner,out,12);tx(t,q[0]+delta[0],q[1]+delta[1])
  tx('26±0,1',63,79,rot=True);tx('88±0,2',710,228,rot=True);tx('10±0,1',277,423,rot=True);tx('8±0,1',783,421,rot=True)
  for _,_,_,tip,ra,_,_ in roughs:tx(ra,tip[0]+5,tip[1]-2.7,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(sorted(t for t in texts if t.startswith('Ra '))==['Ra 1,6','Ra 3,2','Ra 3,2'],'three distinct addressed Ra, no overall')
  cols=(45,100,155,210,265,320,410);rows=[('Элемент','X начала','Y начала','Длина X','Ширина Y','Уровень Z'),('Язычок','54','-16','16','см.В-В','6 / 12 / 20'),('Площадка','47','30','35','24','см.В-В')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,498+11*i)
  for i,t in enumerate(['1. Каналы A, B раздельны, открыты','   сверху и на двух торцах каждый.','2. Ra только на указанных поверхностях.','3. Неуказанные Ra и допуски не заданы.','4. Материал, технология и назначение','   не определены.','5. Учебный лист. Не для производства.']):tx(t,652,480+8*i,True)
  for i,t in enumerate(['A: угол (0; 0); B: угол (126; 88). Дуги по 90°.','R26 и R32 — средние радиусы каналов.','Z0 — нижняя плоскость основного тела.','Уровни язычка: низ / верх конца / верх корня.']):tx(t,45,535+10*i,True)
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_full_cut_witnesses':rears,'actual_rear_only_removed_section_exclusion':absent,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_addressed_table_cells':18,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_sight_role_arrows':1,'actual_curved_axis_dashes':arc_count,'actual_axis_gap_witnesses':len(gap_ink),'actual_axis_gap_ink_count':int(sum(gap_ink)),'actual_local_roughness':[{'address':a,'pointer':list(f),'Ra':r,'method':None,'removal':False}for a,f,e,t,r,fn,rows in roughs],'no_general_Ra':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0358.step';pdf=ROOT/'SPURV-0358.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('body_length','A_missing','A_R','A_width','A_depth','A_closed','B_rect','B_missing','B_R','B_bottom_R','B_depth','B_closed','tongue_shift','tongue_mirror','extension','pad_shift','pad_height'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('tongue_shift','tongue_mirror','pad_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('false_full_A','false_full_B','missing_hatch_A','missing_hatch_B','missing_hatch_C','reverse_А','reverse_Б','reverse_В','reverse_Г','bad_offset','short_stroke','axis_solid','wrong_scale_A','wrong_caption','wrong_L','wrong_H','wrong_W','wrong_A_path','wrong_B_path','wrong_A_width','wrong_A_depth','wrong_B_wall','wrong_B_bottom','swap_Ra','A_wrong_pointer','B_wrong_pointer','P_wrong_pointer','false_removal','general_Ra','wrong_extension','wrong_pad_height','wrong_table','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,52,130,54)),('masked_A_Ra',(330,381,350,386)),('masked_B_pointer',(664,437,668,441)),('masked_table',(168,505,185,512)),('masked_cut',(196,144,202,153))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('Ra_swap','method_invent','tolerance_invent','functional_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='Ra_swap':raw['surface_authority']['A.floor']['Ra_max_um']=1.6
   if mode=='method_invent':raw['surface_authority']['B.round_floor']['method']='Шлифовать'
   if mode=='tolerance_invent':raw['dimension_authority']['other_tolerances']=.1
   if mode=='functional_invent':raw['other_requirements']['functional_clip']=True
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0358','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'full_cut_C_limitation':'actual retained-half HLR contours coincide with section boundary in this sight direction. No separate rear-only ink exists; no no-op negative claimed.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
