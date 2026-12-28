import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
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
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())['0366']
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':23,'CYLINDER':17,'EXTRUSION':1},'actual cylinders/planes/elliptical extrusion')
 vol=PROOF['planned_net_vol_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,190,0,86,-8.192631645125638,9.189339828220177)),'actual bbox')
 cy=[];arcs=[];pl=[];ellipse=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.ymin,b.ymax)))
   if abs(c.Axis().Direction().Y())>.99:arcs.append(f)
  elif f.geomType()=='PLANE':pl.append(f)
  else:
   need(abs(a.Direction().Z())>.99,'true elliptic extrusion axis')
   for e in f.Edges():
    if e.geomType()=='ELLIPSE':
     q=BRepAdaptor_Curve(e.wrapped).Ellipse();ellipse.append((q.MajorRadius(),q.MinorRadius(),q.Location().Coord(),q.XAxis().Direction().Coord()))
   need(len(ellipse)==2 and all(eq(q[:2],(11,6))and eq(q[2][:2],(88,42))and abs(abs(q[3][0])-1)<1e-8 for q in ellipse)and eq(sorted(q[2][2]for q in ellipse),(-.75,.75)),'two actual analytical elliptical edges, address/axes/through')
 for R0,ang,centers in [(4,45,[(22,4.75),(34.37436867076458,3.689339828220177),(52.37436867076458,3.689339828220177),(64.74873734152916,4.75)]),(6.5,30,[(115,-7.25),(131.77627944162882,-.192631645125638),(147.77627944162882,-.192631645125638),(164.55255888325763,-7.25)])]:
  for x,z in centers:
   for R in(R0,R0+1.5):
    need(sum(abs(q[0]-R)<1e-8 and eq((q[1][0],q[1][2]),(x,z))and abs(abs(q[2][1])-1)<1e-8 and abs(q[3]-R*86*math.radians(ang))<1e-6 and eq(q[4],(0,86))for q in cy)==1,'actual distinct offset arc center/radius/sweep and open edges')
 need(sum(abs(q[0]-7)<1e-8 and eq(q[1][:2],(190,62))and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-7*math.pi*1.5)<1e-6 for q in cy)==1,'actual open semicircular N wall')
 tangent=[]
 for f in arcs:
  joins=[]
  for g in pl:
   for edge in f.Edges():
    if abs(edge.Length()-86)<1e-5 and any(edge.isSame(e)for e in g.Edges()):
     v=edge.positionAt(.5);dot=f.normalAt(v).dot(g.normalAt(v));need(abs(abs(dot)-1)<1e-8,'actual tangent cylinder-plane join');joins.append((v.toTuple(),dot))
  need(len(joins)==2,'two actual tangent shared edges per arc face');tangent.extend(joins)
 counts={}
 # Independent source station coordinates, actual inside/outside across both physical normal faces.
 for band in PROOF['bands']:
  n=0
  for st in band['station_coordinates']:
   X,Z=st['middle'];lo=np.array(st['lower']);hi=np.array(st['upper']);nn=(hi-lo)/1.5
   for y in(0.1,18,43,85.9):
    for off,inside in [(-.77,False),(-.73,True),(0,True),(.73,True),(.77,False)]:
     p=np.array([X,Z])+off*nn;need(s.isInside(V(p[0],y,p[1]),1e-8)==inside,('actual normal thickness address',band['id'],st['part'],p.tolist()));n+=1
  counts[band['id']]=n
  # Tangent plane stations independent lengths and sign explicitly tested above.
 for deg in range(0,360,10):
  a=math.radians(deg)
  for scale in(.97,1.03):
   for z in(-.70,0,.70):
    p=88+11*scale*math.cos(a),42+6*scale*math.sin(a),z;need(s.isInside(V(*p),1e-8)==(scale>1),'true E elliptical wall/through')
 for deg in range(95,270,10):
  a=math.radians(deg)
  for r in(6.9,7.1):
   for z in(-.70,0,.70):
    p=190+r*math.cos(a),62+r*math.sin(a),z;need(s.isInside(V(*p),1e-8)==(r>7),'true N open half-cylinder wall')
 for y in(55.1,61.9,62.1,68.9):need(not s.isInside(V(189.99,y,0),1e-8),'open N intersects right edge')
 actual=[]
 for p,n in[((95,18,0),(0,1,0)),((88,43,0),(1,0,0))]:
  cut=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));actual.append(sorted(f.Area()for f in cut.Faces()))
 need(eq(actual[0],[1.5*PROOF['planned_total_centerline_length']])and eq(actual[1],[54,57]),'actual independent section areas and islands')
 return s,views(s),{'faces':41,'cylinders':cy,'analytical_elliptical_edges':ellipse,'actual_tangent_shared_edges':tangent,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_normal_address_witnesses':counts,'actual_exact_BRep_section_areas_mm2':actual,'actual_E_wall_probes':216,'actual_N_wall_probes':108}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0366',name='Панель декоративная двухстороннего профиля',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0366')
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
  F=lambda q:(80+2*q[0],76-2*q[1]);T=lambda q:(80+2*q[0],284-2*q[1]);A=lambda q:(460+2*q[0],365-2*q[1]);B=lambda q:(570+2*q[0],265-2*q[1]);P=lambda q:(63+5*(q[0]+67),500-5*q[1]);Q=lambda q:(345+5*(q[0]+167),468-5*q[1]);fns=(F,T,A,B)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  marks=[]
  for q,out,d0,lab,xy in[((66,248),(-1,0),(0,1),'А',(62,232)),((474,248),(1,0),(0,1),'А',(485,232)),((256,98),(0,-1),(-1,0),'Б',(271,94)),((256,298),(0,1),(-1,0),'Б',(272,305))]:
   marks.append((lab,xy));outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact(plus(q,d0,-13),q,.30),'actual cut stroke 8 and 2.5 offset');arr(q,d0,True)
  for q,r in [((80,44),(460,44)),((55,112),(55,284)),((234,170),(278,170)),((298,188),(298,212))]:
   need(exact(q,r,.30),'actual dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in [((80,74.5),(80,42)),((460,74.5),(460,42)),((80,112),(53,112)),((80,284),(53,284)),((234,200),(234,168)),((278,200),(278,168)),((256,188),(300,188)),((256,212),(300,212))]:need(exact(q,r,.30),'actual dimension extension address')
  from centerlines import check_cross,center_segments
  axes=0
  for x,y,rx,ry in[(88,42,11,6),(190,62,7,7)]:
   q=T((x,y));check_cross(p,q)
   for a,b in[((q[0]-2*rx-5,q[1]),(q[0]+2*rx+5,q[1])),((q[0],q[1]-2*ry-5),(q[0],q[1]+2*ry+5))]:
    for k,l in center_segments(a,b,anchors=[q]):need(exact(k,l,.30),'actual true ellipse/notch axes');axes+=1
  c=T((190,62));v=(-math.sqrt(.5),-math.sqrt(.5));q=plus(c,v,14);el=plus(c,v,31);end=(398,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual N radial leader');arr(q,(-v[0],-v[1]));lead=[('R7',(el[0]+end[0])/2,el[1]-1.5)]
  # Confirm actual source-region boxes and exact independently linked 5:1 clip windows.
  for box,q,el,end,t in [((326,339,420.8,369),(326,339),(318,325),(303,325),'В'),((126,357.8,234,385.8),(126,385.8),(111,401),(95,401),'Г')]:
   corners=[(box[0],box[1]),(box[2],box[1]),(box[2],box[3]),(box[0],box[3])]
   need(any(abs((z.get('width')or 0)/U-.30)<.005 and eq(tuple(v/U for v in z['rect']),box,.04)and len(z['items'])==1 and z['items'][0][0]=='re' for z in paths),'actual source detail closed rectangle');need(exact(q,el,.30)and exact(el,end,.30),'actual detail source leader');lead.append((t,(el[0]+end[0])/2,el[1]-1.5))
  details=[];outside=[]
  for fn,box in[(P,(63,435,300,510)),(Q,(345,450,615,520))]:
   clips=[z for z in p.get_drawings(extended=True)if z['type']=='clip'and eq(tuple(v/U for v in z['scissor']),box,.04)and len(z['items'])>=1];need(len(clips)==1,'actual detail clip')
   ns=0;blank=[]
   for row in gs[2]['section']:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);k=((q[0]+r[0])/2,(q[1]+r[1])/2)
     if box[0]+.5<k[0]<box[2]-.5 and box[1]+.5<k[1]<box[3]-.5:
      need(exact(q,r,.60)and black(k,1 if math.dist(q,r)<.08 else 0),'actual detail physical 5:1 contour');ns+=1
     elif box[0]-7<k[0]<box[2]+7 and box[1]-4<k[1]<box[3]+4 and (k[0]<box[0]-.7 or k[0]>box[2]+.7):
      blank.append(black(k,0))
   need(ns>150,'actual detail contains full band contours');details.append(ns)
   # Actual path segments are sampled coarsely on straight flats: use direct paper witnesses beyond clip.
   yy=500 if fn==P else 468
   for x in(box[0]-2,box[2]+2):
    for z in(-3.75,3.75):
     need(not black((x,yy+z),0),'actual detail extended flat masked by clip');outside.append((x,yy+z))
  def coord(x,z,fn):return fn((-x,z))
  for fn,cx,cz,R,beta,elr,end,lab in[(P,22,4.75,4,-22.5,44,235,'R4 (4 места)'),(Q,115,-7.25,6.5,195,54,524,'R6,5 (4 места)')]:
   a=math.radians(beta);u=(math.sin(a),math.cos(a));ctr=coord(cx,cz,fn);q=plus(ctr,u,5*R);el=plus(ctr,u,elr);e=(end,el[1]);need(exact(q,el,.30)and exact(el,e,.30),'actual inner radius collinear with real arc centre');arr(q,(-u[0],-u[1]));lead.append((lab,(el[0]+e[0])/2,el[1]-1.5))
  p1=coord(52.37436867076458,9.189339828220177,P);p2=coord(34.37436867076458,9.189339828220177,P);z=-8.192631645125638;q1=coord(147.77627944162882,z,Q);q2=coord(131.77627944162882,z,Q)
  plateau=[]
  for a,b,off,lab in[(p1,p2,-14,'18'),(q1,q2,17,'16')]:
   q,r=(a[0],a[1]+off),(b[0],b[1]+off);need(exact(q,r,.30)and exact(a,(q[0],q[1]+math.copysign(2,off)),.30)and exact(b,(r[0],r[1]+math.copysign(2,off)),.30),'actual distinct plateau dimension span and extensions');arr(q,(-1,0));arr(r,(1,0));plateau.append((lab,(q[0]+r[0])/2,q[1]-1.6))
  aligned=[]
  for fn,x0,z0,x1,z1,sg,lab in [(P,25.3587572106361,1.3912427893638992,31.01561146012848,7.0480970388562785,1,'8'),(Q,118.625,-.9713158225628193,128.15127944162882,-6.4713158225628185,-1,'11')]:
   a,b=coord(x0,z0,fn),coord(x1,z1,fn);theta=math.atan2(b[1]-a[1],b[0]-a[0]);nn=(math.sin(theta),-math.cos(theta));nn=(-nn[0],-nn[1])if sg==1 else nn;a,b=plus(a,nn,3.75),plus(b,nn,3.75)
   aligned.append((a,b,nn,18,lab))
  th=math.radians(45);c=coord((55.73312588140068+61.389980130893065)/2,(7.0480970388562785+1.3912427893638992)/2,P);nn=(math.sin(th),math.cos(th));aligned.append((plus(c,nn,-3.75),plus(c,nn,3.75),(-math.cos(th),math.sin(th)),45,'1,5'))
  at=[]
  for a,b,n,off,lab in aligned:
   q,r=plus(a,n,off),plus(b,n,off);dv=unit((r[0]-q[0],r[1]-q[1]));need(exact(q,r,.30)and exact(a,plus(q,n,2),.30)and exact(b,plus(r,n,2),.30),'actual ramp/normal thickness extent and extensions');arr(q,(-dv[0],-dv[1]));arr(r,dv);at.append((lab,(q[0]+r[0])/2+7*n[0],(q[1]+r[1])/2+7*n[1]))
  # Section true material hatch tested independently with inside, B full rear geometry visible.
  def distance(q,a,b):
   d=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d[0]+(q[1]-a[1])*d[1])/max(1e-20,sum(x*x for x in d))));return math.dist(q,plus(a,d,z))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[2],np.arange(-189.35,0,1.7)),(1,B,gs[3],np.arange(.65,85,1.7))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(-8.8,10,.4):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not -9<z<10 or min(distance((x,z),a,b)for a,b in sec+full)<.20:continue
     if i==0 and 125<X<235 and (abs(Y-357.8)<.5 or abs(Y-385.8)<.5) or i==0 and 325<X<422 and (abs(Y-339)<.5 or abs(Y-369)<.5):continue
     j=int(s.isInside(V(-x,18,z)if i==0 else V(88,x,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  need(rears[1]>0,'B has independent visible rear geometry')
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for t,x,y in [('А-А',270,335),('Б-Б',660,235),('190',270,42.4),('22',256,168.4),('E',245,182),('N',448,133),*lead,*plateau,*at]:tx(t,x,y)
  tx('86',53,198,rot=True);tx('12',296,200,rot=True)
  for t,q in marks:tx(t,*q)
  for x,t in[(180,'В'),(480,'Г')]:
   # separate captions, physical approximate actual placement plus exact text and glyph pixels.
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])=='(5:1)' and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<12 and abs(r['chars'][0][2][1]/U-422)<.1];need(len(hs)==1,'actual detail scale caption');tx('(5:1)',(hs[0]['bbox'][0]+hs[0]['bbox'][2])/2/U,422)
  cols=(520,556,596,636,805);rows=[('Эл.','X','Y','Примечание'),('E','88','42','Центр эллипса'),('N','190','62','Центр открытой выемки'),('P','22','—','Начало профиля'),('Q','115','—','Начало профиля')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,58+11*i)
  tx('P: угол наклонного участка 45°.',63,545,True);tx('Q: угол наклонного участка 30°.',345,545,True)
  for i,t in enumerate(['1. Толщина 1,5 задана по нормали.','2. P и Q — раздельные профили.','   Дуги и прямые участки касательны.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,439+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':4,'actual_detail_5_to_1_segments':details,'actual_detail_outside_clip_blank':len(outside),'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':4,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_aligned_ramp_and_normal_dimensions':3,'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0366.step';pdf=ROOT/'SPURV-0366.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('P_shift','Q_shift','P_mirror','Q_mirror','both_mirror','P_radius','Q_radius','P_angle','Q_angle','P_ramp','Q_ramp','P_plateau','Q_plateau','thickness','polygon_arcs','vertical_offset','E_shift','E_y','E_move','E_circle','E_rotate','E_missing','N_shift','N_mirror','N_radius','N_closed','N_missing'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('P_shift','Q_shift','P_mirror','Q_mirror','both_mirror','E_shift','E_y','E_circle','E_rotate','N_shift','N_mirror'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_B','missing_hatch_A','missing_hatch_B','reverse_А','reverse_Б','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_width','wrong_Y','solid_axis','wrong_ellipse_major','wrong_ellipse_minor','wrong_notch','wrong_notch_addr','missing_detail_clip','wrong_detail_scale','wrong_detail_caption','wrong_P_radius','wrong_Q_radius','wrong_P_plateau','wrong_Q_plateau','wrong_thickness','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,74,130,78)),('masked_detail',(170,452,190,460)),('masked_table',(570,63,580,71)),('masked_cut',(64,246,68,251))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','flat_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['roughness']=3.2
   if mode=='flat_invent':raw['unknown_fields']['flat_pattern']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0366','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
