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
def cap(R,a):return R*R*math.acos(a/R)-a*math.sqrt(R*R-a*a)
def expected_material(x,y,z):
 body=0<z<18 and math.hypot(x,y)<46 and math.hypot(x-8,y+5)>18 and x>-39 and not(0<z<9 and y>40)
 r=math.hypot(x-8,y+5);a=math.degrees(math.atan2(y+5,x-8));front=18<z<20 and 24<r<32 and -30<a<90
 q=(min(max(x,-24),-11),min(max(y,18),28));rear=-2<z<0 and math.dist((x,y),q)<3
 return body or front or rear
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':13,'CYLINDER':8},'actual cylinders and planes')
 areaA=math.pi*(32**2-24**2)/3;areaB=19*16-(4-math.pi)*9;vol=(math.pi*(46**2-18**2)-cap(46,39))*18-cap(46,40)*9+2*(areaA+areaB)
 need(abs(s.Volume()-vol)<1e-5,('independent exact nominal volume',s.Volume(),vol));bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-39,46,-46,46,-2,20)),'actual bbox')
 cy=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':c=q.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax),f.Center().toTuple()))
  else:planes.append((f.Center().toTuple(),f.Area(),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
 for r,xy,z0,z1,a0 in [(46,(0,0),0,18,46*(2*math.pi-2*math.acos(39/46))*18-46*2*math.acos(40/46)*9),(18,(8,-5),0,18,2*math.pi*18*18),(24,(8,-5),18,20,24*2*math.pi/3*2),(32,(8,-5),18,20,32*2*math.pi/3*2)]+[(3,q,-2,0,3*math.pi)for q in[(-24,18),(-11,18),(-11,28),(-24,28)]]:
  need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],xy)and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-a0)<1e-6 and eq(q[4],(z0,z1))for q in cy)==1,('true local cylinder and world address',r,xy,z0,z1))
 # Actual independent front/back planar lands with exact area and distinct locations; not merely roughness text.
 for z,aa,xy in [(20,areaA,(28.190,6.657)),(-2,areaB,(-17.5,23))]:need(sum(abs(q[0][2]-z)<1e-8 and abs(q[1]-aa)<1e-6 and eq(q[0][:2],xy,.002)for q in planes)==1,'actual distinct physical land face address')
 for ax,pos,aa in [(0,-39,2*math.sqrt(46**2-39**2)*18),(1,40,2*math.sqrt(46**2-40**2)*9),(2,9,cap(46,40))]:need(sum(abs(q[0][ax]-pos)<1e-7 and abs(q[1]-aa)<1e-6 for q in planes)==1,'actual flat face and separate axial relief')
 # Check angular boundaries from actual radial planar faces rather than trusting area alone.
 for deg in(-30,90):
  aa=math.radians(deg);c=(8+28*math.cos(aa),-5+28*math.sin(aa),19);need(sum(eq(q[0],c,1e-6)and abs(q[1]-16)<1e-6 for q in planes)==1,'actual front sector radial boundary')
 counts=Counter()
 for x in np.arange(-46.37,47,2.7):
  for y in np.arange(-46.63,47,2.9):
   for z in(-1.3,1.3,8.7,9.3,17.3,19.1):
    p=(x,y,z);need(s.isInside(V(*p),1e-8)==expected_material(*p),('actual material/void witness',p));counts['material'if expected_material(*p)else'void']+=1
 probes=0
 for z in(1,8.8,9.2,17.8):
  for deg in range(0,360,15):
   t=math.radians(deg)
   for r,want in [(17.9,False),(18.1,True)]:need(s.isInside(V(8+r*math.cos(t),-5+r*math.sin(t),z),1e-7)==want,'actual local bore wall normal');probes+=1
 for deg in(-31,-29,0,45,89,91):
  t=math.radians(deg)
  for r in(23.9,24.1,28,31.9,32.1):need(s.isInside(V(8+r*math.cos(t),-5+r*math.sin(t),19),1e-7)==(-30<deg<90 and 24<r<32),'actual addressed sector boundary');probes+=1
 for p in [(-26.9,23,-1),(-27.1,23,-1),(-17.5,15.1,-1),(-17.5,14.9,-1),(-26.9,15.1,-1),(-24,18,-1),(-8.1,23,-1),(-7.9,23,-1),(-17.5,30.9,-1),(-17.5,31.1,-1),(-39.1,0,8),(-38.9,0,8),(0,40.1,8.9),(0,40.1,9.1)]:need(s.isInside(V(*p),1e-7)==expected_material(*p),'actual rear corner / flat station');probes+=1
 gs=views(s);aa=sorted(area(lp)for lp in closed_loops(gs[3]['section']));bb0=sorted(area(lp)for lp in closed_loops(gs[4]['section']));x=math.sqrt(46**2-5**2);y=math.sqrt(46**2-17.5**2);expA=sorted([29*18,(x-26)*18+8*2]);expB=[2*y*18-(y-40)*9+32];need(eq(aa,expA,1e-5)and eq(bb0,expB,1e-5),('actual section areas/islands',aa,bb0,expA,expB))
 return s,gs,{'faces':21,'actual_cylinders':cy,'actual_planes':planes,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(counts),'actual_normal_address_witnesses':probes,'actual_section_material_areas_mm2':[aa,bb0],'section_material_islands':[2,1],'actual_land_areas_mm2':[areaA,areaB]}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0341',name='Кольцо со смещённым отверстием и торцевыми площадками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0341')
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
  F=lambda q:(145+2*q[0],90-2*q[1]);T=lambda q:(145+2*q[0],240-2*q[1]);D=lambda q:(395+2*q[0],240-2*q[1]);A=lambda q:(460+2*q[0],90-2*q[1]);B=lambda q:(700+2*q[0],260-2*q[1]);fns=(F,T,D,A,B)
  count=[];dense=0
  for fn,g in zip(fns,gs):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),0),'actual black contour raster');dense+=1
   count.append(n0)
  # Independent physical dimensions and extension sources.
  for q,r in [((48,54),(48,90)),((67,126),(145,126)),((341,316),(379,316)),((329,270),(329,302)),((515,240),(515,320)),((585,242),(585,260))]:need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  for q,r,a,b,d0 in [((140,365),(166,365),(145,365),(161,365),(1,0)),((279,235),(279,262),(279,240),(279,250),(0,1)),((360,44),(360,60),(360,50),(360,54),(0,1)),((607,255),(607,271),(607,260),(607,264),(0,1))]:need(exact(q,r,.30),'actual short dimension span');arr(a,d0);arr(b,(-d0[0],-d0[1]))
  for q,r in [((67,54),(46,54)),((67,90),(46,90)),((67,191.2148),(67,124)),((145,143),(145,124)),((145,337),(145,367)),((161,291),(161,367)),((242,240),(281,240)),((202,250),(281,250)),((341,296),(341,318)),((379,296),(379,318)),((347,270),(327,270)),((347,302),(327,302)),((492,240),(517,240)),((395,320),(517,320)),((380,50),(358,50)),((380,54),(358,54)),((620,242),(583,242)),((620,260),(583,260)),((638,260),(605,260)),((638,264),(605,264))]:need(exact(q,r,.30),'actual extension from geometric feature')
  rt=math.sqrt(2);pt=lambda r,aa:T((8+r*math.cos(math.radians(aa)),-5+r*math.sin(math.radians(aa))))
  leaders=[(T((-46/rt,46/rt)),(55,142),(31,142)),(T((8-18/rt,-5-18/rt)),(85,365),(42,365)),(pt(32,45),(260,172),(299,172)),(pt(24,10),(263,198),(299,198)),(D((-24-3/rt,-18+3/rt)),(345,346),(315,346))]
  for q,el,end in leaders:need(exact(q,el,.30)and exact(el,end,.30),'actual dimension leader from addressed feature');arr(q,(q[0]-el[0],q[1]-el[1]))
  for q,d0,u0 in [((54,250),(0,1),(1,0)),((250,250),(0,1),(1,0)),((110,139),(1,0),(0,1)),((110,339),(1,0),(0,1))]:need(exact(plus(q,u0,-5),plus(q,u0,5),.8)and exact(plus(q,d0,-12),q,.30),'actual cut station and direction');arr(q,d0,True)
  need(exact((245,121),(245,108),.30),'actual opposite-end sight direction');arr((245,108),(0,-1),True)
  q=(161,250);t0=math.radians(-30);start=lambda r:(q[0]+r*math.cos(t0),q[1]-r*math.sin(t0));end=lambda r:(q[0],q[1]-r)
  need(exact(q,(240,250),.30)and exact(pt(32,-30),start(94),.30)and exact(pt(32,90),end(94),.30),'actual separate angular reference rays')
  arr(start(72),(math.sin(t0),math.cos(t0)));arr((233,250),(0,-1));arr(start(87),(math.sin(t0),math.cos(t0)));arr(end(87),(-1,0))
  # Arc endpoints are actual curved paths, not a text-only angle. Raster witnesses selected at midpoint.
  for r,aa,bb in [(72,-30,0),(87,-30,90)]:
   a=(q[0]+r*math.cos(math.radians(aa)),q[1]-r*math.sin(math.radians(aa)));b=(q[0]+r*math.cos(math.radians(bb)),q[1]-r*math.sin(math.radians(bb)))
   need(any(abs((z.get('width')or 0)/U-.30)<.005 and any(it[0]=='c'and eq(tuple(v/U for v in it[1]),a,.04)for it in z['items'])and any(it[0]=='c'and eq(tuple(v/U for v in it[-1]),b,.04)for it in z['items'])for z in paths),'actual angular arc endpoints');need(black((q[0]+r*math.cos(math.radians((aa+bb)/2)),q[1]-r*math.sin(math.radians((aa+bb)/2)))),'actual angle arc ink')
  from centerlines import check_cross,center_segments
  axis_lines=0
  for fn in(T,D):
   for q0,r0 in[(fn((0,0)),97),(fn((8,-5 if fn is T else 5)),41)]:
    check_cross(p,q0);need(black(q0),'actual centre crossing ink')
    for a,b in[((q0[0]-r0,q0[1]),(q0[0]+r0,q0[1])),((q0[0],q0[1]-r0),(q0[0],q0[1]+r0))]:
     for q,r in center_segments(a,b,anchors=[q0]):need(exact(q,r,.30),'actual dash-dot centreline not solid');axis_lines+=1
  # Separate physical surface pointer/role/method. Coordinates independently derived from actual section and confirmed face locations.
  roughs=[('A.top',A((-36,20)),(383,29),(430,29),'Ra 0,8',True,'Шлифовать'),('B.bottom',B((-23,-2)),(660,310),(688,310),'Ra 3,2',False,None),('bore.wall',A((10,9)),(540,115),(560,115),'Ra 1,6',False,None)]
  # Independent actual physical topology: face tip must lie on a real section outline, and true local surface is known by model check.
  def distance(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,z))
  for address,face,el,tip,ra,rem,method in roughs:
   fn,g=(B,gs[4])if address=='B.bottom'else(A,gs[3]);seg=[(fn(a),fn(b))for row in g['section']for a,b in zip(row,row[1:])];need(min(distance(face,a,b)for a,b in seg)<.02,'actual physical section surface anchor')
   need(exact(face,el,.30)and exact(el,tip,.30),'actual roughness leader and shelf address');arr(face,(face[0]-el[0],face[1]-el[1]))
   x,y=tip;a=(x-4/math.sqrt(3),y-4);b=(x+7.8/math.sqrt(3),y-7.8);c=(x+4/math.sqrt(3),y-4);e=(x+(38 if method else 28),y-7.8)
   need(exact(a,tip,.30)and exact(tip,b,.30)and exact(b,e,.30),'actual roughness V and upper shelf')
   need(exact(a,c,.30)==rem,'actual removal bar only for A.top')
   for p0,q0 in [(face,el),(el,tip),(a,tip),(tip,b),(b,e)]+([(a,c)]if rem else[]):
    for j in range(1,8):need(black(plus(p0,(q0[0]-p0[0],q0[1]-p0[1]),j/8)),'actual physical roughness sign ink')
  # Actual material hatch witness in both sections, including separated areas and rear-only curves.
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],range(-45,40,2)),(1,B,gs[4],range(-45,46,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rr=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rr.append(fn(q))
   need(all(black(q)for q in rr),'actual rear-only visible ink');rears.append(len(rr));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(-1.7,20,.7):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not -2<z<20 or min(distance((x,z),a,b)for a,b in sec+full)<.45:continue
     p0=V(-x,-5,z)if i==0 else V(-17.5,-x,z);j=int(s.isInside(p0,1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace()
  def tx(t,xy,baseline=False):
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2])if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.25)];need(len(hs)==1,('addressed text',t,xy))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    x0,y0,x1,y1=[round(q*4)for q in c[3]];need((im[y0:y1+1,x0:x1+1]<140).sum()>2,'actual individual text glyph ink')
  targets=[('В',(395,130.197)),('А-А',(510,32.197)),('Б-Б',(700,196.197)),('18',(45.298,72.001)),('А',(42,234.197)),('А',(263,234.197)),('Б',(123,115.197)),('Б',(98,349.197)),('В',(258,113.197)),('⌀92±0,2',(43,139.599)),('⌀36±0,1',(63.5,362.599)),('39',(106,123.498)),('8±0,1',(153,362.099)),('5±0,1',(276.098,258)),('R32',(279.5,169.599)),('R24',(281,195.598)),('30°',(238.274,269.804)),('120°',(243.273,201.598)),('19',(360,313.499)),('16',(326.298,286.001)),('R3 (4 места)',(330,343.599)),('40',(512.298,280)),('2±0,1',(344,42.098)),('9',(582.298,251)),('2±0,1',(588,278.099)),('Ra 0,8',(440.845,25.399)),('Шлифовать',(445.255,18.699)),('Ra 3,2',(698.764,306.399)),('Ra 1,6',(570.519,111.399))]
  for t0,xy in targets:tx(t0,xy)
  # No general sign / blanket Ra, no second method, physical method text above shelf only.
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(sorted(t0 for t0 in texts if t0.startswith('Ra '))==['Ra 0,8','Ra 1,6','Ra 3,2']and texts.count('Шлифовать')==1,'exact three address-only Ra and one method')
  for i,t0 in enumerate(['B: X начала = -27 мм; Y начала = 15 мм.','Координаты от оси наружной окружности.','Y вверх на виде сверху, вниз на виде В.','Сектор A от оси отверстия, углы против часовой.']):tx(t0,(320,388+10*i),True)
  for i,t0 in enumerate(['1. A — торцевая площадка на стороне +Z.','   Требование относится лишь к её торцу.','2. B — отдельная обратная площадка.','3. Неуказанные Ra и допуски не заданы.','4. Материал, посадки и технология','   не определены.','5. Учебный лист. Не для производства.']):tx(t0,(652,450+9*i),True)
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':5,'actual_axis_segments':axis_lines,'actual_addressed_text_count':len(targets)+11,'actual_local_roughness':[{'address':a,'pointer':list(f),'Ra':r,'removal':rm,'method':m}for a,f,e,t,r,rm,m in roughs],'no_general_Ra':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0341.step';pdf=ROOT/'SPURV-0341.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('outer_d','bore_d','bore_axis_shift','F1_wrong','F2_missing','F2_wrong_half','F2_full','A_missing','A_wrong_axis','A_phase_shift','A_inner','A_outer','A_height','B_missing','B_shift','B_height','B_corner'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   if mode in('bore_axis_shift','F2_wrong_half','A_wrong_axis','A_phase_shift','B_shift'):
    vv=cq.importers.importStep(str(f)).val().Volume();need(abs(vv-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=vv-s.Volume()
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in('missing_rear_A','missing_rear_B','missing_hatch_A','missing_hatch_B','reverse_А','reverse_Б','reverse_В','wrong_scale_A','wrong_caption','wrong_body_height','wrong_outer_tol','wrong_bore_tol','wrong_F1','wrong_X','wrong_Y','wrong_A_ro','wrong_A_ri','wrong_A_start','wrong_A_sweep','wrong_B_width','wrong_B_heightplan','wrong_B_radius','wrong_F2','wrong_A_h','wrong_F2_length','wrong_B_h','swap_Ra','wrong_A_Ra','grind_missing','A_removal_missing','grind_wrong_face','A_wrong_pointer','B_wrong_pointer','bore_wrong_pointer','B_false_removal','bore_false_removal','general_Ra','wrong_note','solid_axis'):
   f=td/'bad.pdf';print('PDF',mode,flush=True);render(step,f,mode)
   try:check_pdf(f,s,gs)
   except(AssertionError,ValueError)as e:neg['pdf_'+mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,53,105,55)),('masked_A_method',(437,16,450,21)),('masked_A_bar',(427,24,433,26)),('masked_B_Ra',(693,304,705,309)),('masked_bore_pointer',(479,70,483,74))]:
   f=td/(mode+'.pdf');print('MASK',mode,flush=True)
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(x*U for x in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual target mask removes ink');doc.save(f)
   try:check_pdf(f,s,gs)
   except(AssertionError,ValueError)as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in('authority_grind','authority_B_method','authority_swap_Ra','authority_general_Ra','authority_release'):
   data=json.loads((ROOT/'requirements.json').read_text());a=data['surface_authority']
   if mode=='authority_grind':a['A.top']['method_sole_permitted_in_educational_spec']=False
   if mode=='authority_B_method':a['B.bottom']['method']='Шлифовать'
   if mode=='authority_swap_Ra':a['A.top']['Ra_max_um'],a['B.bottom']['Ra_max_um']=3.2,.8
   if mode=='authority_general_Ra':data['other_requirements']['other_roughness']=3.2
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   r=td/'bad.json';r.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=r)
   except ValueError as e:need(not f.exists(),'invalid raw must not output');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0341','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
