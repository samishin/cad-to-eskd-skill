import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import views,make_model,validate_authority
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
def expected(x,y,z):
 return x>0 and y>0 and 400<x*x+y*y<2500 and 0<z<12+.12*x and (x-30)**2+(y-15)**2>16 and not(z<5 and (x-15)**2+(y-35)**2<9)
def envelope():
 # Independently build circular annulus, intersect Cartesian quadrant, trim by true planar wedge.
 s=cq.Solid.makeCylinder(50,30).cut(cq.Solid.makeCylinder(20,30)).intersect(cq.Solid.makeBox(60,60,30))
 pts=[V(x,0,z)for x,z in[(0,0),(60,0),(60,19.2),(0,12)]]
 w=cq.Wire.makePolygon(pts+[pts[0]]);body=cq.Solid.extrudeLinear(w,[],V(0,60,0))
 return s.intersect(body).clean()
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':5,'CYLINDER':4},'true planes and cylinders')
 vol=PROOF['predicted_material_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,50,0,50,0,18),1e-4),'actual bbox')
 n=np.array([-.12,0,1.]);n/=np.linalg.norm(n);nn=math.sqrt(1+.12**2)
 top=[f for f in s.Faces()if f.geomType()=='PLANE' and eq(f.normalAt().toTuple(),n)];need(len(top)==1 and abs(top[0].Area()-((2500-400)*math.pi/4-16*math.pi)*nn)<1e-5,'actual single true oblique plane and area')
 need(all(abs(v.Z-12-.12*v.X)<1e-7 for v in top[0].Vertices()),'actual top plane equation on all real vertices')
 for pt in [(0,50,12),(50,0,18),(20,0,14.4),(0,20,12)]:need(top[0].distance(cq.Vertex.makeVertex(*pt))<1e-7,'actual plane station vertex')
 for expected_area,normal in[(486,(0,-1,0)),(360,(-1,0,0))]:
  need(sum(f.geomType()=='PLANE'and abs(f.Area()-expected_area)<1e-5 and eq(f.normalAt().toTuple(),normal)for f in s.Faces())==1,'actual radial end planes area and 90 degree normal')
 lower=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Center().z)<1e-8 and eq(f.normalAt().toTuple(),(0,0,-1))];need(len(lower)==1 and abs(lower[0].Area()-((2500-400)*math.pi/4-25*math.pi))<1e-5,'actual lower face with both addressed openings')
 cy=[];ell=[]
 for r,x,y,area in[(50,0,0,50*(6*math.pi+6)),(20,0,0,20*(6*math.pi+2.4)),(4,30,15,2*math.pi*4*15.6),(3,15,35,2*math.pi*3*5)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-7];need(len(fs)==1,'unique actual cylinder')
  f=fs[0];ad=BRepAdaptor_Surface(f.wrapped);c=ad.Cylinder();need(eq(c.Location().Coord()[:2],(x,y))and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and abs(f.Area()-area)<1e-5,'actual cylinder addressed axis, radius and area')
  need(abs((ad.LastUParameter()-ad.FirstUParameter())-(math.pi/2 if r>10 else 2*math.pi))<1e-7,'true quarter/full angular interval')
  cy.append({'radius':r,'center':c.Location().Coord(),'axis':c.Axis().Direction().Coord(),'area':f.Area(),'angular_span_rad':ad.LastUParameter()-ad.FirstUParameter()})
  for e in f.Edges():
   if e.geomType()=='ELLIPSE':
    b=BRepAdaptor_Curve(e.wrapped).Ellipse();need(eq((b.MajorRadius(),b.MinorRadius()),(r*nn,r))and eq(b.Location().Coord(),(x,y,12+.12*x))and abs(abs(np.dot(n,b.Axis().Direction().Coord()))-1)<1e-8,'actual analytic oblique ellipse, not nominal hole diameter')
    maxerr=0;planeerr=0
    for j in range(361):
     p=e.positionAt(j/360);maxerr=max(maxerr,abs(math.hypot(p.x-x,p.y-y)-r));planeerr=max(planeerr,abs(p.z-12-.12*p.x))
    need(maxerr<1e-7 and planeerr<1e-7,'actual ellipse maps to circle in true top projection')
    ell.append({'r':r,'major':b.MajorRadius(),'minor':b.MinorRadius(),'actual_projection_error_mm':maxerr,'actual_plane_error_mm':planeerr,'samples':361})
 need(sorted(e['r']for e in ell)==[4,20,50],'three exact oblique elliptic rims')
 floor=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(15,35,5))];need(len(floor)==1 and abs(floor[0].Area()-9*math.pi)<1e-6 and eq(floor[0].normalAt().toTuple(),(0,0,-1)),'actual blind flat floor')
 env=envelope();q=env.cut(s).clean();sol=q.Solids();need(q.isValid()and len(sol)==2,'actual complement independent two voids')
 expected_vol=[16*math.pi*15.6,9*math.pi*5];actual_void=[]
 for pt,v in zip([(30,15,7),(15,35,3)],expected_vol):
  hits=[g for g in sol if g.isInside(V(*pt),1e-8)];need(len(hits)==1 and abs(hits[0].Volume()-v)<1e-5,'actual independent addressed void volume');actual_void.append(hits[0].Volume())
 need(abs(env.Volume()-(12*(2500-400)*math.pi/4+.12*(50**3-20**3)/3))<1e-5,'independent envelope analytical volume')
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['xyz']))
 cnt=Counter()
 for x in np.arange(.23,50,2.7):
  for y in np.arange(.41,50,2.8):
   for z in(.3,2.7,5.3,8.4,11.3,12.7,15.4,17.4):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 lo,hi=math.sqrt(175),math.sqrt(2275);nominal=[12*(hi-lo)+.06*(hi**2-lo**2)-8*15.6,13.8*(hi-lo)-6*5]
 actual=[]
 for p,n0 in[((25,15,7),(0,1,0)),((15,25,7),(1,0,0))]:actual.append(sorted(f.Area()for f in s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n0))).Faces()))
 need(eq([sum(a)for a in actual],nominal,.0001),'actual independent section area each addressed station')
 return s,views(s),{'faces':9,'actual_cylinders':cy,'actual_ellipses':ell,'actual_top_plane_normal':n.tolist(),'actual_top_angle_deg':math.degrees(math.atan(.12)),'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_independent_void_volumes_mm3':actual_void,'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A2 sheet');p=d[0];verify_form1(p,page_format='А2',designation='СПУРВ.0384',name='Сектор учебный кольцевой с наклонным торцом',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0384')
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
  F=lambda q:(90+2*q[0],215-2*q[1]);T=lambda q:(90+2*q[0],350-2*q[1]);D=lambda q:(90+2*q[0],45-2*q[1]);A=lambda q:(250+2*q[0],185-2*q[1]);B=lambda q:(405+2*q[0],185-2*q[1]);fns=(F,T,D,A,B)
  count=[];dense=0;curved_rows=[]
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    iscurve=(i in(1,2)and len(row)>20 and any(max(abs(math.hypot(a-x,b-y)-r)for a,b in row)<.35 for x,y,r in [(0,0,20),(0,0,50),(30,15 if i==1 else -15,4),(15,-35,3)]))
    if iscurve:
     curved_rows.append((i,len(row)))
     continue
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  curves=[]
  for fn,n in((T,1),(D,-1)):
   for x,y,r0 in [(0,0,20),(0,0,50),(30,15*n,4)]+([(15,-35,3)]if n==-1 else[]):
    c=fn((x,y));r=2*r0
    bb=(c[0],c[1]-r,c[0]+r,c[1])if r0>10 and n==1 else(c[0],c[1],c[0]+r,c[1]+r)if r0>10 else(c[0]-r,c[1]-r,c[0]+r,c[1]+r)
    ni=1 if r0>10 else 4
    ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),bb,.04)and len(d['items'])==ni and all(it[0]=='c'for it in d['items'])]
    need(len(ds)==1,'actual smooth native arc/circle, not approximate HLR polygon')
    err=0
    for it in ds[0]['items']:
     q=np.asarray([tuple(v/U for v in p)for p in it[1:]])
     for a in np.linspace(0,1,101):
      pt=(1-a)**3*q[0]+3*(1-a)**2*a*q[1]+3*(1-a)*a*a*q[2]+a**3*q[3];err=max(err,abs(math.dist(pt,c)-r))
    need(err<.029,'actual measured native PDF cubic radius approximation')
    sweep=90 if r0>10 else 360
    for k in range(sweep+1):
     a=math.radians(k);q=(c[0]+r*math.cos(a),c[1]-n*r*math.sin(a));need(black(q,1 if k in(0,sweep)else 0),'actual analytical circle/quarter arc raster')
    curves.append({'r':r0,'error_mm_paper':err,'stations':sweep+1})
  need(len(curved_rows)==7,'exactly seven analytically projected curved HLR rows')
  marks=[]
  for q,out,xy in[((76,320),(-1,0),(68,337)),((204,320),(1,0),(216,337))]:
   marks.append(('А',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0],q[1]+13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,(0,-1),True)
  for q,out,xy in[((120,31),(0,-1),(136,26)),((120,159),(0,1),(136,163))]:
   marks.append(('Б',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and offset2.5');arr(q,(-1,0),True)
  dims=[((71,191),(71,215),'12',True),((205,179),(205,215),'18',True),((525,175),(525,185),'5',True)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in[((90,191),(69,191)),((90,215),(69,215)),((190,179),(207,179)),((190,215),(207,215)),((481,175),(527,175)),((505,185),(527,185))]:need(exact(q,r,.30),'actual exact extension address')
  lead=[]
  for c,u,r,R2,endx,t in[(T((0,0)),(math.sqrt(.5),-math.sqrt(.5)),100,122,235,'R50'),(D((0,0)),(math.sqrt(.5),math.sqrt(.5)),40,15,55,'R20'),(T((30,15)),(math.sqrt(.5),-math.sqrt(.5)),8,38,232,'T: ⌀8'),(D((15,-35)),(-math.sqrt(.5),-math.sqrt(.5)),6,30,55,'B: ⌀6')]:
   q=plus(c,u,r);el=plus(c,u,R2);end=(endx,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual radial leader true addressed center');arr(q,(q[0]-el[0],q[1]-el[1]));lead.append((t,(el[0]+end[0])/2,el[1]-1.5))
  c=T((0,0));need(exact((130,350),(116,350),.30)and exact((90,310),(90,324),.30),'actual sector radial dimension extensions')
  ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.30)<.005 and eq(tuple(v/U for v in d['rect']),(90,322,118,350),.04)and len(d['items'])==1 and d['items'][0][0]=='c'];need(len(ds)==1,'actual angular dimension 90° arc')
  arr((118,350),(0,1));arr((90,322),(-1,0))
  for k in range(91):a=math.radians(k);need(black((c[0]+28*math.cos(a),c[1]-28*math.sin(a)),1),'actual angular dimension arc ink')
  from centerlines import center_segments
  axes=0
  for a,b,c in[((83,350),(114,350),T((0,0))),((90,357),(90,326),T((0,0))),((83,45),(130,45),D((0,0))),((90,38),(90,85),D((0,0)))]:
   for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual radial origin axes');axes+=1
  for fn,xy,r in[(T,(30,15),4),(D,(30,-15),4),(D,(15,-35),3)]:
   c=fn(xy);sz=2*r+5
   for a,b in[((c[0]-sz,c[1]),(c[0]+sz,c[1])),((c[0],c[1]-sz),(c[0],c[1]+sz))]:
    for q,r0 in center_segments(a,b,anchors=[c]):need(exact(q,r0,.30),'actual addressed circular centerline');axes+=1
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],np.arange(.7,50,1.3)),(1,B,gs[4],np.arange(.7,50,1.3))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,18,.6):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<18 or md((x,z),fd)<.45:continue
     j=int(s.isInside(V(x,15,z)if i==0 else V(15,x,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for q,r,t,rot in dims:
   if rot:tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
   else:tx(t,(q[0]+r[0])/2,q[1]-1.6)
  for t,x,y in [('А-А',310,130),('Б-Б',470,130),('90°',110,326),*lead]:tx(t,x,y)
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*11),(cols[-1],y+i*11),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+11*i)
  table((260,310,350,390),234,[('Эл.','X','Y'),('T','30','15'),('B','15','35')])
  for t,y in [('Координаты центров, мм',225),('T — вертикальное сквозное.',278),('B — глухое с нижней стороны.',287),('Начало — центр кольцевых дуг.',296),('X вправо, Y вверх на виде сверху.',305),('Z от нижней плоскости, мм.',314)]:tx(t,260,y,True)
  for i,t in enumerate(['1. Верхняя плоскость Z=12+0,12X.','   T: диаметр цилиндра, не эллипса.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']):tx(t,405,310+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':5,'actual_covered_HLR_curve_rows':curved_rows,'actual_PDF_curve_approximation':curves,'actual_circle_arc_raster_witnesses':sum(q['stations']for q in curves),'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':4,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0384.step';pdf=ROOT/'SPURV-0384.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('inner_r','outer_r','angle','slope','flat_top','height','slope_y','T_shift','T_r','T_blind','T_missing','B_shift','B_r','B_through','B_depth','B_missing','mirror_all'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('T_shift','B_shift','mirror_all'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_hatch_A','missing_hatch_B','reverse_А','reverse_Б','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_H0','wrong_H50','wrong_R50','wrong_R20','wrong_angle','wrong_T_d','wrong_B_d','wrong_B_depth','wrong_T_addr','wrong_B_addr','solid_axis','polygon_plan','wrong_slope_note','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(95,214,120,216)),('masked_arc',(159,278,162,281)),('masked_table',(300,245,305,247)),('masked_cut',(74,318,78,322))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','process_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['general_tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='process_invent':raw['unknown_fields']['manufacturing_process']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0384','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
