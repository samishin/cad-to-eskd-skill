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
def pos(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
class Probe:
 def __init__(self,p):
  self.p=p;self.paths=p.get_drawings();need(all((r.get('fill')is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in self.paths),'unsupported overpaint / masked physical ink');self.bins={};self.arrows=[];self.dots=[];self.checked=0;self.high_dpi_short_segments=0
  for dr in self.paths:
   w=(dr.get('width')or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in((a,b),(b,a)):self.bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f':
    if pts:self.arrows.append(pts)
    elif all(it[0]=='c'for it in dr['items']):self.dots.append(tuple(v/U for v in dr['rect']))
  self.pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);self.im=np.frombuffer(self.pix.samples_mv,dtype=np.uint8).reshape((self.pix.height,self.pix.stride));self.tr=p.get_texttrace()
 def exact(self,q,r,w):
  xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03)and eq(r,b,.03)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in self.bins.get((xx+dx,yy+dy),[]))
 def black(self,q,r=1):
  x,y=[round(v*U*4)for v in q];return self.im[y-r:y+r+1,x-r:x+r+1].min()<140
 def arr(self,q,d,big=False):
  ll=math.hypot(*d);d=(d[0]/ll,d[1]/ll);h=5.5 if big else 2.7;b=pos(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
  need(any(all(any(eq(a,v,.045)for v in row)for a in(q,pos(b,n,w),pos(b,n,-w)))for row in self.arrows),'actual directed arrow fill');need(self.black(pos(q,d,-.7)),'actual arrow ink')
 def tx(self,t,x,y,base=False,rot=False):
  hs=[r for r in self.tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
  for c in hs[0]['chars']:
   if chr(c[0]).isspace():continue
   px=self.p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected glyph physical ink');self.checked+=1
 def contour(self,rows,fn):
  count=dense=0
  for row in rows:
   a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
   if l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2) and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):row=[a,b]
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)<1e-8:continue
    q,r=fn(a),fn(b);need(self.exact(q,r,.6),('native contour exact address + physical scale',q,r));n=max(1,math.ceil(math.dist(q,r)));count+=1
    for j in range(n):
     pt=pos(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n)
     hit=self.black(pt,1 if math.dist(q,r)<.08 else 0)
     if not hit and .08<=math.dist(q,r)<=.2:
      # Physical subpixel cap: exact local 1200dpi center, no expanded low-res acceptance.
      x,y=pt;pix=self.p.get_pixmap(dpi=1200,clip=fitz.Rect((x-.3)*U,(y-.3)*U,(x+.3)*U,(y+.3)*U),colorspace=fitz.csGRAY,alpha=False)
      ix=int(x*1200/25.4)-pix.x;iy=int(y*1200/25.4)-pix.y
      hit=0<=ix<pix.width and 0<=iy<pix.height and pix.samples[iy*pix.stride+ix]<140;self.high_dpi_short_segments+=1
     need(hit,('actual black contour raster',q,r,j,n));dense+=1
  return count,dense
 def dim(self,q,r,t,rot=False):
  need(self.exact(q,r,.30),'actual dimension span');d=(r[0]-q[0],r[1]-q[1]);self.arr(q,(-d[0],-d[1]));self.arr(r,d)
  if rot:self.tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
  else:self.tx(t,(q[0]+r[0])/2,q[1]-1.6)
 def cut(self,q,out,d,t,xy):
  need(self.exact(pos(q,out,2.5),pos(q,out,-5.5),.8)and self.exact(pos(q,d,-13),q,.30),'actual cut stroke8 and outer offset2.5');self.arr(q,d,True);self.tx(t,*xy)
 def leader(self,q,el,end,t,dot=False):
  need(self.exact(q,el,.30)and self.exact(el,end,.30),'actual addressed leader')
  if dot:need(any(eq(v,(q[0]-.6,q[1]-.6,q[0]+.6,q[1]+.6),.04)for v in self.dots)and self.black(q),'actual position dot')
  else:self.arr(q,(q[0]-el[0],q[1]-el[1]))
  self.tx(t,(el[0]+end[0])/2,el[1]-1.5)
 def table(self,cols,y,rows,dy=11):
  for i in range(len(rows)+1):need(self.exact((cols[0],y+i*dy),(cols[-1],y+i*dy),.30),'actual table row')
  for x in cols:need(self.exact((x,y),(x,y+dy*len(rows)),.30),'actual table column')
  for i,row in enumerate(rows):
   for j,t in enumerate(row):self.tx(t,(cols[j]+cols[j+1])/2,y+8+dy*i)
 def axes(self,a,b,c,solid=False):
  from centerlines import center_segments
  for q,r in center_segments(a,b,anchors=c if isinstance(c,list)else[c],solid=solid):need(self.exact(q,r,.30),'actual addressed centreline')
def segdata(rows):
 a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
def md(q,dat):
 a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
def segs(rows):return[(a,b)for row in rows for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8]
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def accurate_area(s):
 p=GProp_GProps();er=BRepGProp.SurfaceProperties_s(s.wrapped,p,1e-10,False);need(er<1e-8,'adaptive section area convergence');return p.Mass()
def accurate_volume(s):
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-12,True,False);need(er<1e-8,'adaptive volume convergence');return p.Mass()
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':13,'CYLINDER':4,'BSPLINE':4},'four exact bilinear, four cylinders, thirteen planes')
 nom=PROOF['independent_analytic_geometry'];vol=PROOF['nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<1e-5,'independent exact nominal volume')
 stations={w['z']:w['vertices']for w in nom['station_vertices']};a=np.array(stations[8]);b=np.array(stations[28]);faces=[f for f in s.Faces()if f.geomType()=='BSPLINE'];patches=[]
 for i in range(4):
  j=(i+1)%4;pts=[a[i],a[j],b[i],b[j]];hits=[]
  for f in faces:
   bs=BRepAdaptor_Surface(f.wrapped).BSpline();need(bs.UDegree()==bs.VDegree()==1 and bs.NbUPoles()==bs.NbVPoles()==2 and not bs.IsURational()and not bs.IsVRational(),'actual nonrational degree1x1 2x2 poles')
   poles=[bs.Pole(u,v).Coord()for u,v in [(1,1),(2,1),(1,2),(2,2)]]
   if all(any(eq(p,q,1e-8)for q in poles)for p in pts):hits.append((f,bs,poles))
  need(len(hits)==1,'unique actual addressed four-pole patch')
  f,bs,poles=hits[0];need(all(eq(p,q,1e-8)for p,q in zip(poles,pts)),'fixed actual u/v corner correspondence, no cyclic mismap')
  triple=float(np.dot(np.cross(a[j]-a[i],b[i]-a[i]),b[j]-a[i]));need(abs(abs(triple)-abs(nom['four_nonplanarity_triple_products'][i]))<1e-6,'actual nonplanarity triple product')
  # actual surface D0 and D1 throughout, exact affine rulings, both directions.
  from OCP.gp import gp_Pnt,gp_Vec
  from OCP.BRepClass import BRepClass_FaceClassifier
  from OCP.TopAbs import TopAbs_IN,TopAbs_ON
  from OCP.gp import gp_Pnt2d
  ad=BRepAdaptor_Surface(f.wrapped);count=0;res=0.
  for u in np.linspace(.05,.95,11):
   for t in np.linspace(.05,.95,11):
    p=gp_Pnt();du=gp_Vec();dv=gp_Vec();ad.D1(float(u),float(t),p,du,dv)
    q=(1-t)*((1-u)*a[i]+u*a[j])+t*((1-u)*b[i]+u*b[j]);dx=(1-t)*(a[j]-a[i])+t*(b[j]-b[i]);dy=(1-u)*(b[i]-a[i])+u*(b[j]-a[j])
    r=max(math.dist(p.Coord(),q),math.dist(du.Coord(),dx),math.dist(dv.Coord(),dy));need(r<1e-8,'actual linear ruling and exact D1')
    need(BRepClass_FaceClassifier(f.wrapped,gp_Pnt2d(float(u),float(t)),1e-9).State() in(TopAbs_IN,TopAbs_ON),'actual trimmed patch, not merely underlying surface')
    res=max(res,r);count+=1
  patches.append({'index':i+1,'degree':[1,1],'poles':poles,'triple_product':triple,'samples':count,'max_residual_mm':res})
 # actual shared edges between entrance, exit and all four bilinear patches.
 for f in faces:
  edges=f.Edges();need(len(edges)==4,'four real edges');need(all(abs(e.Length()-e.startPoint().sub(e.endPoint()).Length)<1e-6 for e in edges),'actual straight boundary rulings')
  shared=[]
  for e in edges:
   peers=[q for q in s.Faces()if not q.isSame(f)and any(t.isSame(e)for t in q.Edges())];need(len(peers)==1,'actual shared unique BRep edge');shared.append(peers[0].geomType())
  need(Counter(shared)=={'PLANE':2,'BSPLINE':2},'true adjacency to two patches and two end planes')
 cy=[]
 for key,r,c,lo,hi in [('outer',24,(0,0),0,32),('flange',31,(0,0),32,40),('H',3,(17,0),0,5),('K',2.5,(-20,0),35,40)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-9];need(len(fs)==1,'unique cylinder')
  f=fs[0];cc=BRepAdaptor_Surface(f.wrapped).Cylinder();bb=f.BoundingBox()
  need(eq(cc.Location().Coord()[:2],c)and abs(abs(cc.Axis().Direction().Z())-1)<1e-8 and eq((bb.zmin,bb.zmax),(lo,hi))and abs(accurate_area(f)-2*math.pi*r*(hi-lo))<1e-5,'actual cylinder addressed axis extent area')
  cy.append({'feature':key,'radius':r,'center':c,'extent':[lo,hi]})
 for z,r,c in [(5,3,(17,0)),(35,2.5,(-20,0))]:
  fs=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(*c,z))and abs(accurate_area(f)-math.pi*r*r)<1e-5];need(len(fs)==1,'actual independent blind floor')
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('source witness',q['xyz']))
 # Independently construct exterior envelope only; actual complementary voids must be exactly three.
 envelope=cq.Solid.makeCylinder(24,32,V(0,0,0)).fuse(cq.Solid.makeCylinder(31,8,V(0,0,32))).clean();complement=envelope.cut(s).clean();sol=complement.Solids();need(complement.isValid()and len(sol)==3,'actual three disconnected voids')
 vv=[accurate_volume(q)for q in sol];need(eq(sorted(vv),sorted([nom['analytic_channel_volume'],45*math.pi,31.25*math.pi]),1e-5),'actual three void volumes')
 main=max(sol,key=accurate_volume);rows=[]
 for z,pp in stations.items():
  g=main.intersect(cq.Face.makePlane(200,200,V(0,0,z),V(0,0,1)));need(len(g.Faces())==1,'actual single passage at station');f=g.Faces()[0];vs=[v.toTuple()for v in f.Vertices()]
  need(len(vs)==4 and all(any(eq(p,q)for q in vs)for p in pp),'actual station exact four ordered vertices')
  for i in range(4):
   p,q=pp[i],pp[(i+1)%4];need(any((eq(e.startPoint().toTuple(),p)and eq(e.endPoint().toTuple(),q)or eq(e.endPoint().toTuple(),p)and eq(e.startPoint().toTuple(),q))and abs(e.Length()-math.dist(p,q))<1e-6 for e in f.Edges()),'actual station ordered edges')
  t=max(0,min(1,(z-8)/20));ar=4*(40-23.6*t+31.6*t*t);need(abs(accurate_area(f)-ar)<1e-5,'actual station determinant area');rows.append({'z':z,'vertices':vs,'area':accurate_area(f)})
 # Independently integrate two longitudinal plane intersections from source polygons.
 from scipy.integrate import quad
 def width(z,axis):
  t=max(0,min(1,(z-8)/20));pp=(1-t)*a+t*b;cc=[]
  for p,q in zip(pp,np.roll(pp,-1,axis=0)):
   if p[axis]*q[axis]<0:cc.append(float(p[1-axis]-(q[1-axis]-p[1-axis])*p[axis]/(q[axis]-p[axis])))
   elif abs(p[axis])<1e-12:cc.append(float(p[1-axis]))
  return max(cc)-min(cc)if len(cc)>=2 else 0
 def integ(axis):
  breaks=[0,8,28,40]
  for p,q in zip(a,b):
   if p[axis]*q[axis]<0:breaks.append(8-20*p[axis]/(q[axis]-p[axis]))
  breaks=sorted(set(breaks));return sum(quad(lambda z:width(z,axis),l,h,epsabs=1e-9)[0]for l,h in zip(breaks,breaks[1:]))
 nominal=[48*32+62*8-integ(1)-6*5-5*5,48*32+62*8-integ(0),nom['nominal_transverse_material_area_z4'],nom['nominal_transverse_material_area_z18'],nom['nominal_transverse_material_area_z37']]
 actual=[accurate_area(s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))))for p,n in [((0,0,20),(0,1,0)),((0,0,20),(1,0,0)),((0,0,4),(0,0,1)),((0,0,18),(0,0,1)),((0,0,37),(0,0,1))]]
 need(eq(actual,nominal,1e-5),('actual sections',actual,nominal))
 return s,views(s),{'faces':21,'actual_cylinders':cy,'actual_bilinear_patches':patches,'actual_station_vertices':rows,'actual_void_volumes':vv,'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
F=lambda q:(130+2*q[0],250-2*q[1]);T=lambda q:(130+2*q[0],375-2*q[1]);D=lambda q:(130+2*q[0],79-2*q[1]);R=lambda q:(310+2*q[0],250-2*q[1]);A=lambda q:(490+2*q[0],250-2*q[1]);B=lambda q:(680+2*q[0],250-2*q[1]);C=lambda q:(310+2*q[0],385-2*q[1]);E=lambda q:(490+2*q[0],385-2*q[1]);G=lambda q:(680+2*q[0],385-2*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0409',name='Втулка учебная с пространственным четырёхугольным проходом',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0409');z=Probe(p)
  for q,r,t,rot in [((68,156),(192,156),'⌀62',False),((82,265),(178,265),'⌀48',False),((44,170),(44,250),'40',True),((59,186),(59,250),'32',True),((568,240),(568,250),'5',True),((412,170),(412,180),'5',True)]:z.dim(q,r,t,rot)
  # Source-specific rejection of an added third flange-size annotation.
  need(not any(z.exact((210,170),(210,186),w) for w in (.30,.60,.80)),'unsupported closed flange dimension chain 40 = 32 + 8')
  # Reject any text in the former vertical dimension corridor, including altered value.
  need(not any(203<((t['bbox'][0]+t['bbox'][2])/2/U)<213 and 170<((t['bbox'][1]+t['bbox'][3])/2/U)<186 and t['dir'][1]<-.99 for t in z.tr),'redundant flange dimension label')
  for a,b in [((68,170),(68,154)),((192,170),(192,154)),((82,250),(82,267)),((178,250),(178,267)),((68,170),(42,170)),((82,250),(42,250)),((82,186),(57,186)),((82,250),(57,250)),((530,240),(570,240)),((530,250),(570,250)),((445,170),(410,170)),((445,180),(410,180))]:
   need(z.exact(a,b,.30),'actual feature extension address')
   for k in(.25,.5,.75):need(z.black(pos(a,(b[0]-a[0],b[1]-a[1]),k)),'actual extension raster')
  for fn,xy,rad,u,el,end,lab in [(D,(17,0),6,(math.sqrt(.5),-math.sqrt(.5)),(218,32),(270,32),'H: ⌀6'),(T,(-20,0),5,(-math.sqrt(.5),math.sqrt(.5)),(52,451),(92,451),'K: ⌀5')]:z.leader(pos(fn(xy),u,rad),el,end,lab)
  for q,out,xy in[((55,375),(-1,0),(41,391)),((205,375),(1,0),(220,391))]:z.cut(q,out,(0,-1),'А',xy)
  for q,out,xy in[((130,300),(0,-1),(145,293)),((130,450),(0,1),(145,468))]:z.cut(q,out,(-1,0),'Б',xy)
  for yy,tag in[(242,'В'),(214,'Г'),(176,'Д')]:
   for q,out,xy in[((238,yy),(-1,0),(226,yy+15)),((382,yy),(1,0),(397,yy+15))]:z.cut(q,out,(0,1),tag,xy)
  z.arr((221,198),(-1,0),True);need(z.exact((234,198),(221,198),.30),'actual sight arrow shaft');z.tx('Е',240,191);z.tx('Е',310,155)
  for t,x,y in [('А-А',490,155),('Б-Б',680,155),('В-В',310,305),('Г-Г',490,305),('Д-Д',680,305)]:z.tx(t,x,y)
  from centerlines import center_segments
  axis_strokes=0
  def axis(a,b,anchors,solid=False):
   nonlocal axis_strokes
   rows=center_segments(a,b,anchors=anchors,solid=solid)
   for q,r in rows:
    need(z.exact(q,r,.30),'actual addressed centreline segment width')
    for t in(.25,.5,.75):need(z.black(pos(q,(r[0]-q[0],r[1]-q[1]),t)),'actual physical centreline ink')
   axis_strokes+=len(rows)
  for fn in(F,R,A,B):axis(fn((0,43)),fn((0,-3)),[fn((0,0)),fn((0,40))])
  axis(A((17,6.5)),A((17,-1.5)),[A((17,0)),A((17,5))]);axis(A((-20,41.5)),A((-20,33.5)),[A((-20,35)),A((-20,40))])
  for fn,local in[(D,(17,0)),(T,(-20,0)),(C,(17,0)),(G,(-20,0)),(E,None)]:
   cc=fn((0,0));span=52 if fn in(C,E)else 66;axis((cc[0]-span,cc[1]),(cc[0]+span,cc[1]),[cc]+([fn(local)]if local else[]));axis((cc[0],cc[1]-span),(cc[0],cc[1]+span),[cc])
   if local:
    cc=fn(local);h=9 if local[0]==17 else 8;axis((cc[0],cc[1]-h),(cc[0],cc[1]+h),[cc],local[0]==-20)
  fake=center_segments(A((4,43)),A((4,-3)),anchors=[A((4,0))]);need(not all(z.exact(q,r,.30)for q,r in fake),'false common passage axis')
  z.table((290,335,390,445,500,555),37,[('Вершина','X при Z8','Y при Z8','X при Z28','Y при Z28'),('1','-10','-5','5,8','-10,6'),('2','6','-5','13','-1'),('3','6','5','0,2','8,6'),('4','-10','5','-7','-1')])
  z.tx('Соответствие вершин прохода (X; Y), мм',290,27,True)
  for i,t in enumerate(['Z0–8: нижние вершины постоянны. Z28–40: верхние постоянны.','При Z8–28: X=X8+(X28-X8)(Z-8)/20; Y аналогично.','Соответствие 1–1, 2–2, 3–3, 4–4.','Начало X,Y — наружная ось; X вправо, Y вверх на виде сверху; Z0 — нижний торец.','H (17; 0), Z0–5; K (-20; 0), Z35–40.']):z.tx(t,290,105+9*i,True)
  for i,t in enumerate(['А-А: Y0; Б-Б: X0.','В-В: Z4; Г-Г: Z18; Д-Д: Z37.','Продольные оси относятся к наружным цилиндрам, не к проходу.']):z.tx(t,280,470+9*i,True)
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn) in enumerate(zip(gs,(F,T,D,R,A,B,C,E,G))):
   rows=g['sharp']+g['silhouette']if i<4 else g['full']['sharp']+g['full']['silhouette']+g['section'];aa,bb=z.contour(rows,fn);counts.append(aa);dense+=bb
  for g,fn,ai,co in [(gs[4],A,1,0),(gs[5],B,0,0),(gs[6],C,2,4),(gs[7],E,2,18),(gs[8],G,2,37)]:
   sd=segdata(segs(g['section']));fd=segdata(segs(g['section'])+segs(g['full']['sharp']+g['full']['silhouette']));cnt=[0,0];ink=[0,0];rear=[]
   for a,b in segs(g['full']['sharp']+g['full']['silhouette']):
    for t in(.25,.5,.75):
     pt=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(pt,sd)>.4:rear.append(fn(pt))
   need(all(z.black(q)for q in rear),'actual rear-only ink')
   for x in np.arange(-32,32,1.13):
    for y in np.arange(-32 if ai==2 else .3,32 if ai==2 else 40,1.07):
     xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/2
     if md((x,y),fd)<.26 or ai!=2 and not 0<y<40:continue
     j=int(s.isInside(V(x,co,y)if ai==1 else V(co,x,y)if ai==0 else V(x,y,co),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch',co,cnt,ratio));h.append({'sample_counts':cnt,'ratios':ratio,'rear_only':len(rear)})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':9,'actual_cut_arrows':10,'actual_sight_arrows':1,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'actual_centerline_segments':axis_strokes,'actual_extension_segments':12,'actual_extension_raster_samples':36,'closed_chain_4_13':'Z40 and Z32 controlling, flange thickness derived; separate bore Z8 table preserved','selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0409.step';pdf=ROOT/'SPURV-0409.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_BRep_section_areas_mm2'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_twist_y','rotate_bore_90','rotate_bore_180','shift_bore_y','shift_H','mirror_K_x','wrong_correspondence_one_corner','wrong_upper_phase','wrong_transition_level','wrong_lower_rect','wrong_upper_rect','wrong_H_depth','wrong_K_depth','H_full_through','missing_H','missing_K'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid()and len(q.Solids())==1,'actual new valid mutant')
   if mode in PROOF['same_volume_mutations']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<1e-5,'actual equal-volume address trap')
    probes=PROOF['same_volume_mutations'][mode]['changed_address_probes']
    for w in probes:need(bool(q.isInside(V(*w['xyz']),1e-8))==w['mutated'],('actual source addressed equal-volume mutant',mode,w))
    same[mode]={'delta_mm3':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_flange_d','wrong_H','wrong_H_d','wrong_K_d','wrong_H_depth','wrong_K_depth','wrong_corner','wrong_note','wrong_caption','wrong_station','reverse_А','reverse_Б','reverse_В','reverse_Г','reverse_Д','bad_offset','short_stroke','solid_axis','fake_common_axis','wrong_scale_E','missing_rear_E','missing_hatch_A','old_closed_chain','missing_overall','missing_shoulder','wrong_flange_width'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(81,240,83,247)),('masked_cut',(53,373,57,377)),('masked_dimension',(43,225,45,238)),('masked_axis',(129,220,131,230)),('masked_table',(290,37,295,39)),('masked_passage_boundary',(501.4,237,502.6,239))]:
   f=td/'bad.pdf'
   with fitz.open(str(pdf))as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(name,lambda:check_pdf(f,s,g))
  for mode in ('material_invent','tolerance_invent','roughness_invent','load_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['roughness']=3.2
   if mode=='load_invent':raw['unknown_fields']['load']=123
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact fresh PDF replay')
 report={'status':'pass','designation':'СПУРВ.0409','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger exact center; if [0.08,0.2] mm segment fails coarse quantized center, require exact local 1200dpi center, no expanded radius.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
