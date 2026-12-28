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
COS=math.sqrt(3)/2;SIN=.5
def world(u,v,z=0):return(30+COS*u-SIN*v,25+SIN*u+COS*v,z)
def local(x,y,z=0):return(COS*(x-30)+SIN*(y-25),-SIN*(x-30)+COS*(y-25),z)
def expected_material(x,y,z):
 u,v,_=local(x,y,z);base=0<x<160 and 0<y<100 and 0<z<12
 P1=(x-max(40,min(65,x)))**2+(y-12)**2<16
 P2=(x-max(110,min(133,x)))**2+(y-12)**2<25 and z>7
 P3=130<x<148 and 0<y<5 and z>9
 strip=0<u<100 and 0<v<18 and 12<z<25
 P4=30<u<64 and 4<v<9 and z>21
 P5=70<u<83 and 0<v<5 and z>17
 step=15<u<85 and 12<v<18 and 25<z<29
 return(base and not(P1 or P2 or P3))or(strip and not(P4 or P5))or step
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':33,'CYLINDER':4},'actual cylinders/planes')
 vol=160*100*12+100*18*13+70*6*4-34*5*4-13*5*8-(25*8+16*math.pi)*12-(23*10+25*math.pi)*5-18*5*3
 need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,160,0,100,0,29)),'actual bbox')
 cy=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':c=q.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
  else:planes.append((f.Center().toTuple(),q.Plane().Axis().Direction().Coord(),f.Area(),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
 for r,xy,z0,z1 in[(4,(40,12),0,12),(4,(65,12),0,12),(5,(110,12),7,12),(5,(133,12),7,12)]:need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],xy)and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-r*math.pi*(z1-z0))<1e-5 and eq(q[4],(z0,z1))for q in cy)==1,'actual addressed capsule true cylindrical end')
 for xyz,aa in[((121.5,12,7),230+25*math.pi),((139,2.5,9),90),(world(47,6.5,21),170),(world(76.5,2.5,17),65),(world(50,15,29),420)]:need(sum(eq(q[0],xyz)and abs(q[2]-aa)<1e-6 for q in planes)==1,'actual floor/raised step physical address')
 for p,n,aa in[(world(0,9,18.5),(COS,SIN,0),234),(world(100,9,18.5),(COS,SIN,0),234),(world(50,12,27),(-SIN,COS,0),280)]:need(sum(eq(q[0],p)and abs(abs(sum(x*y for x,y in zip(q[1],n)))-1)<1e-8 and abs(q[2]-aa)<1e-6 for q in planes)==1,'actual oblique physical planes and 30 degree axis')
 cnt=Counter();probes=0
 for x in np.arange(.17,160,3.8):
  for y in np.arange(.23,100,3.9):
   for z in(1.3,6.7,7.3,8.7,9.3,11.7,12.3,16.7,17.3,20.7,21.3,24.7,25.3,28.7):
    p=(x,y,z);need(s.isInside(V(*p),1e-8)==expected_material(*p),('actual material/void witness',p));cnt['material'if expected_material(*p)else'void']+=1
 for x,y,r,zs,angs in[(40,12,4,(.1,6,11.9),range(90,271,15)),(65,12,4,(.1,6,11.9),range(-90,91,15)),(110,12,5,(7.1,10,11.9),range(90,271,15)),(133,12,5,(7.1,10,11.9),range(-90,91,15))]:
  for deg in angs:
   t=math.radians(deg)
   for z in zs:
    for rr,ok in[(r-.1,False),(r+.1,True)]:need(s.isInside(V(x+rr*math.cos(t),y+rr*math.sin(t),z),1e-7)==ok,'actual addressed capsule normal');probes+=1
 for q in[(45,6,20.9),(45,6,21.1),(29.9,6,23),(30.1,6,23),(64.1,6,23),(45,3.9,23),(45,4.1,23),(45,9.1,23),(76,2,16.9),(76,2,17.1),(76,.1,22),(76,5.1,22),(69.9,2,22),(83.1,2,22),(76,15,28),(5,15,28),(15.1,15,28),(84.9,15,28),(85.1,15,28)]:
  p=world(*q);need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual independent oblique notch floor, opening, upper step');probes+=1
 for p in[(139,.1,10),(139,5.1,10),(139,2,8.9),(139,2,9.1),(129.9,2,10),(110,12,6.9),(110,12,7.1),(52.5,12,.1)]:need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual separate through/blind/open base');probes+=1
 gs=views(s);areas=[sorted(area(lp)for lp in closed_loops(g['section']))for g in gs[2:]]
 # C at u76 physically crosses the P2 blind capsule and the open side step P3 in addition to P5.
 base=100/COS*12;C_v0=-(25+38)/COS;C_v130=(30+COS*76-130)/.5;C_p3=(C_v130-C_v0)*3;wanted=[[432,927],[base+18*13+6*4-5*4],[base+18*13+6*4-5*8-(10/COS)*5-C_p3]]
 need(all(eq(a,b)for a,b in zip(areas,wanted)),'actual analytic section areas, including C crosses P2/P3')
 exact_areas=[]
 for p,n in[((80,12,6),(0,1,0)),(world(45,0,10),(COS,SIN,0)),(world(76,0,10),(COS,SIN,0))]:
  q=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));exact_areas.append(sorted(f.Area()for f in q.Faces()))
 need(all(eq(a,b)for a,b in zip(exact_areas,wanted)),'exact BRep section material areas')
 return s,gs,{'faces':37,'actual_cylinders':cy,'actual_planes':planes,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'actual_normal_address_witnesses':probes,'actual_exact_BRep_section_areas_mm2':exact_areas,'C_additional_cuts_P2_P3':True,'C_P3_section_removed_mm2':C_p3}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0360',name='Планка угловая учебная с площадками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0360')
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
  F=lambda q:(60+2*q[0],96-2*q[1]);T=lambda q:(60+2*q[0],330-2*q[1]);A=lambda q:(450+2*q[0],96-2*q[1]);B=lambda q:(560+2*q[0],205-2*q[1]);C=lambda q:(600+2*q[0],315-2*q[1]);fns=(F,T,A,B,C)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),0),'actual black contour raster');dense+=1
   count.append(n0)
  for q,r in [((450,112),(770,112)),((35,130),(35,330)),((45,72),(45,96))]:need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  for q,r in [((450,96),(450,114)),((770,96),(770,114)),((60,130),(33,130)),((60,330),(33,330)),((60,72),(43,72)),((60,96),(43,96))]:need(exact(q,r,.30),'actual geometric extension')
  marks=[((48,306),(-1,0),(0,-1),'А',(46,292)),((392,306),(1,0),(0,-1),'А',(399,292))]
  for u,tag in[(45,'Б'),(76,'В')]:
   for y,out in[(0,(.5,COS)),(100,(-.5,-COS))]:
    v=(y-25-.5*u)/COS;corner=T(world(u,v)[:2]);q=plus(corner,out,12);lab=(q[0]+16,q[1]+3)if y==100 else(q[0]+16,q[1]+13);marks.append((q,out,(-COS,.5),tag,lab))
  for q,out,d0,t,lab in marks:
   outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact(plus(q,d0,-13),q,.30),'actual open stroke 8 mm and arrow 2.5mm from outside end');arr(q,d0,True);need(abs(math.dist(outer,q)-2.5)<1e-9 and abs(math.dist(outer,inner)-8)<1e-9,'open stroke geometry')
  O=T((30,25));start=(O[0]+45,O[1]);end=(O[0]+45*COS,O[1]-45*.5);need(exact(O,(O[0]+55,O[1]),.30)and exact(O,(O[0]+55*COS,O[1]-55*.5),.30),'actual angular rays from physical origin');arr(start,(0,1));arr(end,(-.5,-COS))
  need(any(abs((z.get('width')or 0)/U-.30)<.005 and any(it[0]=='c'and eq(tuple(v/U for v in it[1]),start,.05)for it in z['items'])and any(it[0]=='c'and eq(tuple(v/U for v in it[-1]),end,.05)for it in z['items'])for z in paths),'actual angular radius endpoints')
  need(black((O[0]+45*math.cos(math.radians(15)),O[1]-45*math.sin(math.radians(15)))),'actual angular arc ink')
  for q,el,end in[(T((36,12)),(110,294),(80,294)),(T((138,12)),(340,280),(305,280))]:need(exact(q,el,.30)and exact(el,end,.30),'actual capsule radius leader');arr(q,(q[0]-el[0],q[1]-el[1]))
  from centerlines import check_cross,center_segments
  axis_count=0
  for x0,x1,g0,g1,r in[(140,190,157,173,8),(280,326,295,311,10)]:
   for x in(x0,x1):
    check_cross(p,(x,306));need(black((x,306)),'actual capsule center crossing ink')
    for a,b in center_segments((x,306-r-3),(x,306+r+3),anchors=[(x,306)]):need(exact(a,b,.30),'actual capsule dash-dot axis');axis_count+=1
   for a,b,c in[((x0-r-3,306),(g0,306),(x0,306)),((g1,306),(x1+r+3,306),(x1,306))]:
    for q,r0 in center_segments(a,b,anchors=[c]):need(exact(q,r0,.30),'actual capsule longitudinal centerline');axis_count+=1
  def distance(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,z))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[2],range(1,160,2)),(1,B,gs[3],range(-54,80,2)),(2,C,gs[4],range(-72,80,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rr=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rr.append(fn(q))
   need(rr and all(black(q)for q in rr),'actual rear-only visible ink');rears.append(len(rr));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,29,.7):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<29 or min(distance((x,z),a,b)for a,b in sec+full)<.45:continue
     p0=V(x,12,z)if i==0 else V(*world(45 if i==1 else 76,x,z));j=int(s.isInside(p0,1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for t,x,y in [('А-А',610,20),('Б-Б',590,130),('В-В',610,240),('Y=12 мм',665,20),('u=45 мм',660,130),('u=76 мм',680,240),('В-В пересекает также P2 и P3.',610,330),('160',610,110.4),('30°',O[0]+58*math.cos(math.radians(15)),O[1]-58*math.sin(math.radians(15))),('R4 (2 места)',95,292.5),('R5 (2 места)',322.5,278.5)]:tx(t,x,y)
  tx('100',33,230,rot=True);tx('12',43,84,rot=True)
  for q,out,d0,t,lab in marks:tx(t,*lab)
  for x,y,t in[(52.5,12,'P1'),(121.5,12,'P2'),(139,2.5,'P3')]:tx(t,*T((x,y)))
  for u,v,t in[(20,5,'W1'),(50,15,'W2'),(47,6.5,'P4'),(76.5,2.5,'P5')]:tx(t,*T(world(u,v)[:2]))
  for t,p0 in [('P1',A((52.5,7))),('P2',A((121.5,9.5))),('P4',B((6.5,23))),('P5',C((2.5,21)))]:tx(t,*p0)
  cols=(45,75,120,165,210,270,325,380,445);rows=[('Зона','Система','X / u','Y / v','Длина','Ширина','Выс./глуб.','Открытие'),('W1','X,Y','30','25','100','18','13','Выступ'),('W2','u,v','15','12','70','6','4','Ступень'),('P1','X,Y','40','12','25','По R4','Сквозное','По Z'),('P2','X,Y','110','12','23','По R5','5','Сверху'),('P3','X,Y','130','0','18','5','3','Y=0'),('P4','u,v','30','4','34','5','4','Сверху'),('P5','u,v','70','0','13','5','8','v=0')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,398+11*i)
  for i,t in enumerate(['1. W1, W2 — выступ и ступень.','2. P1 — сквозной паз; P2 — глухой.','3. P3 и P5 открыты на указанные грани.','4. Материал, допуски, шероховатость','   и технология не заданы.','5. Учебный лист. Не для производства.']):tx(t,652,450+9*i,True)
  for i,t in enumerate(['X,Y — от нижнего левого угла на виде сверху.','u,v — от начала W1; u под 30° к X, v под 90° к u.','P1/P2: X,Y первого центра; длина между центрами.','Высота W1 от Z12, W2 от Z25; Z0 — низ тела.','Глубины P2/P3 от Z12, P4/P5 от Z25.','W1: X,Y — начало; длина по u, ширина по v.']):tx(t,45,490+10*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':5,'actual_addressed_table_cells':64,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_angular_reference':True,'actual_capsule_axis_segments':axis_count,'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0360.step';pdf=ROOT/'SPURV-0360.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('base_L','P1_missing','P1_shift','P1_R','P1_blind','P2_square','P2_shift','P2_through','P3_missing','P3_closed','P3_depth','W2_flip','W2_h','P4_missing','P4_shift','P4_depth','P5_missing','P5_closed','P5_depth','angle','origin_shift'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('P1_shift','P2_shift','P3_closed','P4_shift','P5_closed','angle','origin_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_C','missing_hatch_A','missing_hatch_B','missing_hatch_C','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_L','wrong_W','wrong_H','wrong_angle','wrong_arc','wrong_R4','wrong_R5','solid_axis','wrong_P2_depth','wrong_P4_addr','wrong_P5_open','wrong_W2','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,71,130,73)),('masked_R4',(85,288,104,293)),('masked_angle',(162,256,178,269)),('masked_table',(268,430,290,435)),('masked_cut',(390,302,395,310))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(x*U for x in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','fit_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unverified_requirements']['material']='steel'
   if mode=='tolerance_invent':raw['unverified_requirements']['tolerances']=.1
   if mode=='roughness_invent':raw['unverified_requirements']['roughness']=3.2
   if mode=='fit_invent':raw['unverified_requirements']['functional_fit']='verified'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0360','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
