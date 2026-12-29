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
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
P=[(70,12),(94,12),(70,30)];Q=[(45,8),(65,8),(62,20),(48,20)]
def roof(x,y):return 24+.2*x+.1*y if y<=2*x/3 else 24-.1*x+.55*y
def inside(poly,p):return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0 for a,b in zip(poly,poly[1:]+poly[:1]))
def expected(x,y,z):
 return 0<x<120 and 0<y<80 and 0<z<roof(x,y)and not inside(P,(x,y))and not(0<x<22 and inside(Q,(y,z)))and not((x-35)**2+(y-55)**2<64 and z>35)
def envelope():
 # Independently construct two ruled triangular lofts, not the generator's shared shell.
 a=[(0,0),(120,0),(120,80)];b=[(0,0),(120,80),(0,80)];parts=[]
 for poly in(a,b):
  w=[]
  for z0 in(0,1):
   pts=[V(x,y,roof(x,y)if z0 else 0)for x,y in poly];w.append(cq.Wire.makePolygon(pts+[pts[0]]))
  parts.append(cq.Solid.makeLoft(w,ruled=True))
 e=parts[0].fuse(parts[1]).clean();need(e.isValid()and len(e.Solids())==1 and abs(e.Volume()-441600)<1e-5,'independent ruled envelope exact volume');return e
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':16,'CYLINDER':1},'actual cylinders/planes')
 vol=PROOF['predicted_net_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,68)),'actual bbox')
 cy=[];planes=[];roofs=[];ell=[]
 n1=np.array([-.2,-.1,1]);n1/=np.linalg.norm(n1);n2=np.array([.1,-.55,1]);n2/=np.linalg.norm(n2)
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
   for e in f.Edges():
    if e.geomType()=='ELLIPSE':
     q=BRepAdaptor_Curve(e.wrapped).Ellipse();ell.append((q.MajorRadius(),q.MinorRadius(),q.Location().Coord(),q.Axis().Direction().Coord()))
  else:
   n=f.normalAt().toTuple();planes.append((f.Center().toTuple(),f.Area(),n,(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))); 
   if eq(n,n1)or eq(n,n2):roofs.append(f)
 need(len(roofs)==2,'two actual distinct oblique roof planes')
 for n,ex,pt in[(n1,(4800-216)*math.sqrt(1.05),(120,0,48)),(n2,(4800-math.pi*64)*math.sqrt(1.3125),(0,80,68))]:
  f=[f for f in roofs if eq(f.normalAt().toTuple(),n)and abs(f.Area()-ex)<1e-5];need(len(f)==1 and f[0].distance(cq.Vertex.makeVertex(*pt))<1e-7,'actual plane normal, area and unique vertex')
 shared=[]
 for e in roofs[0].Edges():
  if any(e.isSame(h)for h in roofs[1].Edges()):shared.append(e)
 need(len(shared)==1 and shared[0].geomType()=='LINE' and abs(shared[0].Length()-math.sqrt(120**2+80**2+32**2))<1e-6,'actual shared full diagonal crease')
 ends=sorted([shared[0].startPoint().toTuple(),shared[0].endPoint().toTuple()]);need(eq(ends[0],(0,0,24))and eq(ends[1],(120,80,56)),'actual true shared crease endpoints')
 dot=float(np.dot(n1,n2));need(dot<.99,'distinct noncoplanar roof facets')
 for a,b in zip(P,P[1:]+P[:1]):
  ar=math.dist(a,b)*(roof(*a)+roof(*b))/2;bb0=(min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1]),0,max(roof(*a),roof(*b)))
  need(sum(abs(q[1]-ar)<1e-5 and eq(q[3],bb0)for q in planes)==1,'actual triangular through wall exact boundary address')
 for a,b in zip(Q,Q[1:]+Q[:1]):
  c=(11,(a[0]+b[0])/2,(a[1]+b[1])/2);need(sum(eq(q[0],c)and abs(q[1]-22*math.dist(a,b))<1e-5 and eq(q[3][:2],(0,22))for q in planes)==1,'actual trapezoid side recess wall and end depth')
 need(sum(abs(q[0][0]-22)<1e-8 and abs(q[1]-204)<1e-5 and eq(q[3],(22,22,45,65,8,20))for q in planes)==1,'actual B flat end plane')
 need(len(cy)==1 and abs(cy[0][0]-8)<1e-8 and eq(cy[0][1][:2],(35,55))and eq(cy[0][2],(0,0,1))and abs(cy[0][3]-2*math.pi*8*15.75)<1e-5 and abs(cy[0][4][0]-35)<1e-8,'true C vertical cylinder and sloped mouth axial integral')
 need(len(ell)==1 and eq(ell[0][:2],(8*math.sqrt(1.3125),8))and eq(ell[0][2],(35,55,50.75))and abs(abs(np.dot(ell[0][3],n2))-1)<1e-8,'actual analytical oblique ellipse mouth')
 need(sum(eq(q[0],(35,55,35))and abs(q[1]-64*math.pi)<1e-5 and eq(q[2],(0,0,1))for q in planes)==1,'actual C flat floor')
 e=envelope();comp=e.cut(s).clean();solids=comp.Solids();need(comp.isValid()and len(solids)==3,'actual complement three independent connected voids')
 matches=[]
 for v,p in zip([PROOF['A_volume_mm3'],PROOF['B_volume_mm3'],PROOF['C_volume_mm3']],[(78,18,20),(10,55,14),(35,55,40)]):
  a=[q for q in solids if q.isInside(V(*p),1e-8)];need(len(a)==1 and abs(a[0].Volume()-v)<.00001,'actual distinct void volume/address');matches.append(a[0])
 need(all(not a.isSame(b)for i,a in enumerate(matches)for b in matches[i+1:]),'actual independent complement voids')
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['id'],q['xyz']))
 cnt=Counter()
 for x in np.arange(.23,120,5.1):
  for y in np.arange(.41,80,4.2):
   for z in(.3,5.7,9.3,14.4,22.3,30.7,37.4,41.4,50.7,62.3):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 actual=[]
 for p,n in[((60,18,20),(0,1,0)),((60,55,20),(0,1,0)),((35,40,20),(1,0,0))]:
  cut=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));actual.append(sorted(f.Area()for f in cut.Faces()))
 need(eq([sum(a)for a in actual],PROOF['predicted_section_areas_mm2']),'actual exact section area each distinct station')
 g=views(s);return s,g,{'faces':17,'cylinders':cy,'planes':planes,'analytical_ellipse':ell,'roof_normals':[list(n1),list(n2)],'actual_shared_crease_endpoints':ends,'roof_normals_dot':dot,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_connected_void_components':[q.Volume()for q in matches],'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_exact_BRep_section_areas_mm2':actual,'analytic_circle_projection_source':g[1]['analytic_circle_source']}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0374',name='Блок учебный с наклонными гранями',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0374')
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
  F=lambda q:(90+2*q[0],185-2*q[1]);T=lambda q:(90+2*q[0],385-2*q[1]);D=lambda q:(550+2*q[0],185-2*q[1]);A=lambda q:(330+2*q[0],560-2*q[1]);B=lambda q:(620+2*q[0],385-2*q[1]);VV=lambda q:(670+2*q[0],385-2*q[1]);fns=(F,T,D,A,B,VV)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  # The unique top-view mouth is an analytic circle projection of actual STEP ellipse, not approximate HLR polygon.
  c=T((35,55));r0=16;circle=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),(c[0]-r0,c[1]-r0,c[0]+r0,c[1]+r0),.04)and len(d['items'])==4 and all(it[0]=='c'for it in d['items'])]
  need(len(circle)==1,'actual smooth PDF four cubic circle, not polygon')
  cubic_error=0
  for it in circle[0]['items']:
   q=[np.array(tuple(v/U for v in p))for p in it[1:]]
   for a in np.linspace(0,1,101):
    pt=(1-a)**3*q[0]+3*(1-a)**2*a*q[1]+3*(1-a)*a*a*q[2]+a**3*q[3];cubic_error=max(cubic_error,abs(math.dist(pt,c)-r0))
  need(cubic_error<.006,'actual PDF circle cubic approximation <.006mm on paper')
  for k in range(360):a=math.radians(k);need(black((c[0]+r0*math.cos(a),c[1]+r0*math.sin(a)),0),'actual smooth circle raster')
  marks=[]
  for yy,lab in[(349,'А'),(275,'Б')]:
   for q,out,xy in[((76,yy),(-1,0),(71,yy-16)),((344,yy),(1,0),(356,yy-16))]:
    marks.append((lab,xy));outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact((q[0],q[1]-13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,(0,1),True)
  for q,out,xy in[((160,213),(0,-1),(177,207)),((160,398),(0,1),(177,408))]:
   marks.append(('В',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and offset2.5');arr(q,(-1,0),True)
  dims=[((90,34),(330,34),'120',False),((55,225),(55,385),'80',True),((645,315),(645,385),'35',True)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in[((90,49),(90,32)),((330,73),(330,32)),((90,225),(53,225)),((90,385),(53,385)),((764,315),(643,315)),((670,385),(643,385))]:need(exact(q,r,.30),'actual exact extension address')
  lead=[];theta=math.radians(45);u=(math.cos(theta),-math.sin(theta));q=plus(c,u,16);el=plus(c,u,33);end=(224,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual C diameter radial through true normal projected circle center');arr(q,(-u[0],-u[1]));lead.append(('C ⌀16',(el[0]+end[0])/2,el[1]-1.5))
  q=(454,145);el=(478,164);end=(526,164);need(exact(q,el,.30)and exact(el,end,.30),'actual B depth leader at true trapezoid mouth vertex');arr(q,(q[0]-el[0],q[1]-el[1]));lead.append(('B, глуб. 22 мм',(el[0]+end[0])/2,el[1]-1.5))
  from centerlines import check_cross,center_segments
  axes=0;check_cross(p,c)
  for a,b in[((c[0]-21,c[1]),(c[0]+21,c[1])),((c[0],c[1]-21),(c[0],c[1]+21))]:
   for k,l in center_segments(a,b,anchors=[c]):need(exact(k,l,.30),'actual circular centerline');axes+=1
  c0=VV((55,35))
  for k,l in center_segments((c0[0],c0[1]+4),(c0[0],c0[1]-45),anchors=[c0]):need(exact(k,l,.30),'actual true vertical C axis in section');axes+=1
  # True diagonal roof crease as CAD HLR, physical distinct from dashed axes.
  need(exact(T((0,0)),T((120,80)),.60),'actual full projected common crease real outline')
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],np.arange(-119.3,0,2.3)),(1,B,gs[4],np.arange(-119.3,0,2.3)),(2,VV,gs[5],np.arange(.7,80,2.3))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,68,.9):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<68 or md((x,z),fd)<.45:continue
     j=int(s.isInside(V(-x,(18,55)[i],z)if i<2 else V(35,x,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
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
  for t,x,y in [('А-А',210,435),('Б-Б',500,242),('В-В',750,230),('R1',278,313),('R2',110,245),*lead]:tx(t,x,y)
  for x,y,t,off in[(0,0,'1',(9,10)),(120,0,'2',(-7,10)),(120,80,'3',(-7,-8)),(0,80,'4',(9,-8)),(70,12,'A1',(-9,8)),(94,12,'A2',(10,8)),(70,30,'A3',(-9,-7))]:
   q=T((x,y));tx(t,q[0]+off[0],q[1]+off[1])
  for y,z0,t,off in[(45,8,'B1',(8,10)),(65,8,'B2',(-9,10)),(62,20,'B3',(-9,-7)),(48,20,'B4',(8,-7))]:
   q=D((-y,z0));tx(t,q[0]+off[0],q[1]+off[1])
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*11),(cols[-1],y+i*11),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+11*i)
  table((592,648,704,815),44,[('Точка','Z','Грань'),('1','24','R1/R2'),('2','48','R1'),('3','56','R1/R2'),('4','68','R2')])
  table((592,637,682,727,815),137,[('Эл.','X','Y','Адрес'),('A1','70','12','Вершина'),('A2','94','12','Вершина'),('A3','70','30','Вершина'),('C','35','55','Ось')])
  table((380,422,469,516,610),434,[('Точка','Y','Z','Адрес'),('B1','45','8','Вершина'),('B2','65','8','Вершина'),('B3','62','20','Вершина'),('B4','48','20','Вершина')])
  for i,t in enumerate(['1. R1 и R2 — смежные наклонные грани.', '   Устье C — эллипс на наклонной грани.', '2. A, B и C не сообщаются.', '   Дно C плоское, на уровне Z35.', '3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,455+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_PDF_circle_cubic_max_error_mm':cubic_error,'actual_circle_raster_witnesses':360,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0374.step';pdf=ROOT/'SPURV-0374.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('roof_vertex','roof_planar','A_shape','A_reflect','A_shift','A_missing','A_blind','B_shape','B_shift_y','B_missing','B_mirror','B_closed','B_depth','C_missing','C_equal_shift','C_connect','C_other_facet','C_through','C_floor','C_d'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('A_shift','B_shift_y','B_mirror','C_equal_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','missing_hatch_A','missing_hatch_B','missing_hatch_V','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_X','wrong_Y','wrong_C_d','wrong_B_depth','wrong_C_floor','wrong_roof_z','wrong_A_coord','solid_axis','polygon_C_plan','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,184,130,186)),('masked_circle',(142,273,146,277)),('masked_table',(663,91,688,98)),('masked_cut',(74,347,78,351))]:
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
 report={'status':'pass','designation':'СПУРВ.0374','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
