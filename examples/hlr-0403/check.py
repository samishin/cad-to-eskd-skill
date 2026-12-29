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
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':6,'CYLINDER':5},'true cylinders planes, no additional connection surface')
 nom=PROOF['independent_analytic_geometry'];vol=PROOF['nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<1e-5,'independent exact nominal volume with adaptive quadrature')
 lens=nom['intersection_lens_area'];ix,iy=nom['intersection_lines_xy'][0];a=ix+6;b=7-ix
 arcA=2*9*math.acos(a/9);arcB=2*8*math.acos(b/8)
 cy=[];af=bf=None
 for key,r,loc,lo,hi,area in [('flange',38,(0,0),0,8,2*math.pi*38*8),('body',32,(0,0),8,40,2*math.pi*32*32),('A',9,(-6,0),0,28,2*math.pi*9*28-14*arcA),('B',8,(7,0),14,40,2*math.pi*8*26-14*arcB),('H',3,(16,-15),0,4,2*math.pi*3*4)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'unique actual addressed cylinder');f=fs[0];c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location().Coord();bb=f.BoundingBox()
  need(eq(p[:2],loc)and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((bb.zmin,bb.zmax),(lo,hi))and abs(accurate_area(f)-area)<1e-5,'actual cylinder addressed axis radius extent and clipped area')
  if key=='A':af=f
  elif key=='B':bf=f
  else:
   circles=[BRepAdaptor_Curve(e.wrapped).Circle()for e in f.Edges()if e.geomType()=='CIRCLE'];need(len(circles)==2 and eq(sorted(q.Location().Z()for q in circles),(lo,hi))and all(eq(q.Location().Coord()[:2],loc)and abs(q.Radius()-r)<1e-8 for q in circles),'two true full circle boundaries')
  cy.append({'feature':key,'axis':c.Axis().Direction().Coord(),'location':p,'radius':r,'extent':[lo,hi],'actual_area':accurate_area(f)})
 boundaries=[]
 for key,f,r,c,stations in [('A',af,9,(-6,0),[(0,2*math.pi*9),(14,arcA),(28,2*math.pi*9-arcA)]),('B',bf,8,(7,0),[(14,2*math.pi*8-arcB),(28,arcB),(40,2*math.pi*8)])]:
  evidence=[]
  for z,ln in stations:
   ed=[e for e in f.Edges()if e.geomType()=='CIRCLE'and abs(e.BoundingBox().zmin-z)<1e-8 and abs(e.BoundingBox().zmax-z)<1e-8];need(ed and abs(sum(e.Length()for e in ed)-ln)<1e-6,'true actual clipped circular arcs aggregate length at station')
   for e in ed:
    cc=BRepAdaptor_Curve(e.wrapped).Circle();need(eq(cc.Location().Coord(),(*c,z))and abs(cc.Radius()-r)<1e-8,'true circular arc center and radius')
   evidence.append({'z':z,'actual_count':len(ed),'aggregate_length':sum(e.Length()for e in ed),'actual_curve_types':[e.geomType()for e in ed]})
  boundaries.append({'feature':key,'actual_arc_levels':evidence})
 common=[]
 for e in af.Edges():
  if any(k.isSame(e)for k in bf.Edges()):
   need(e.geomType()=='LINE'and abs(e.Length()-14)<1e-8,'actual shared overlap intersection line')
   p,q=e.startPoint().toTuple(),e.endPoint().toTuple();need(eq(p[:2],q[:2])and abs(p[0]-ix)<1e-8 and abs(abs(p[1])-iy)<1e-8 and eq(sorted((p[2],q[2])),(14,28)),'actual overlap intersection exact address and finite extent')
   common.append({'xy':p[:2],'z':[14,28],'length':e.Length()})
 need(len(common)==2,'two actual common vertical BRep edges')
 planes=[]
 for key,z,ar,n in [('bottom',0,1354*math.pi,(0,0,-1)),('shoulder',8,420*math.pi,(0,0,1)),('top',40,960*math.pi,(0,0,1)),('A_floor',28,nom['A_actual_floor_crescent_area'],(0,0,-1)),('B_floor',14,nom['B_actual_floor_crescent_area'],(0,0,1)),('H_floor',4,9*math.pi,(0,0,-1))]:
  fs=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Center().z-z)<1e-8 and abs(accurate_area(f)-ar)<1e-5 and eq(f.normalAt().toTuple(),n)];need(len(fs)==1,'actual addressed partial crescent floor '+key)
  if key=='H_floor':need(eq(fs[0].Center().toTuple(),(16,-15,4)),'H floor address')
  if key in ('A_floor','B_floor'):
   ff=fs[0];ae=[e for e in ff.Edges()if any(k.isSame(e)for k in af.Edges())];be=[e for e in ff.Edges()if any(k.isSame(e)for k in bf.Edges())];need(ae and be and all(e.geomType()=='CIRCLE'for e in ae+be),'true crescent floor bounded by both actual cylindrical surfaces')
   la=2*math.pi*9-arcA if key=='A_floor'else arcA;lb=arcB if key=='A_floor'else 2*math.pi*8-arcB;need(abs(sum(e.Length()for e in ae)-la)<1e-6 and abs(sum(e.Length()for e in be)-lb)<1e-6,'actual partial floor shared arc lengths')
  planes.append({'feature':key,'z':z,'actual_area':accurate_area(fs[0]),'center':fs[0].Center().toTuple(),'normal':n})
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('independent source witness',q['xyz']))
 # Independent two-component complement: A/B union is one connected void, H a disjoint second void.
 envelope=cq.Solid.makeCylinder(38,8,V(0,0,0)).fuse(cq.Solid.makeCylinder(32,32,V(0,0,8))).clean();complement=envelope.cut(s).clean();sol=complement.Solids();need(complement.isValid()and len(sol)==2,'actual two complementary connected voids, not separate A/B or third connector')
 a=[g for g in sol if g.isInside(V(-6,0,2),1e-8)];h=[g for g in sol if g.isInside(V(16,-15,2),1e-8)];need(len(a)==len(h)==1 and not a[0].isSame(h[0]),'actual independent H and main connected void')
 q=a[0];need(q.isInside(V(7,0,38),1e-8)and all(q.isInside(V(0,0,z),1e-8)for z in(.1,10.1,14.1,20.1,27.9,28.1,39.9)),'actual connected lens region passes through common overlap, no independent third bore')
 vA=math.pi*(81*28+64*26)-14*lens;vH=9*math.pi*4;need(abs(accurate_volume(q)-vA)<1e-5 and abs(accurate_volume(h[0])-vH)<1e-5,'actual void volumes exact union and independent H')
 w=lambda r,y:2*math.sqrt(r*r-y*y)
 nominal=[76*8+64*32-18*28-16*26+4*14,8*w(38,15)+32*w(32,15)-6*4,nom['nominal_transverse_material_area_z10'],nom['nominal_transverse_material_area_z20'],nom['nominal_transverse_material_area_z34']]
 actual=[];actual_A_regions=[]
 for pp,n in [((0,0,20),(0,1,0)),((0,-15,20),(0,1,0)),((0,0,10),(0,0,1)),((0,0,20),(0,0,1)),((0,0,34),(0,0,1))]:
  ff=s.intersect(cq.Face.makePlane(400,400,V(*pp),V(*n)));actual.append(accurate_area(ff))
  if pp==(0,0,20)and n==(0,1,0):
   need(len(ff.Faces())==2,'actual two separate material regions in A, full cut required')
   for strips in [[(-38,-15,0,8),(-32,-15,8,14),(-32,-15,14,28),(-32,-1,28,40)],[(3,38,0,8),(3,32,8,14),(15,32,14,28),(15,32,28,40)]]:
    ar=[(x1-x0)*(z1-z0)for x0,x1,z0,z1 in strips];total=sum(ar);center=(sum(a*(x0+x1)/2 for a,(x0,x1,z0,z1)in zip(ar,strips))/total,0,sum(a*(z0+z1)/2 for a,(x0,x1,z0,z1)in zip(ar,strips))/total)
    hits=[f for f in ff.Faces()if abs(accurate_area(f)-total)<1e-5 and eq(f.Center().toTuple(),center)];need(len(hits)==1,'actual addressed disconnected material region area and centroid')
    actual_A_regions.append({'area':accurate_area(hits[0]),'center':hits[0].Center().toTuple()})
  else:need(len(ff.Faces())==1,'actual single material section')
 need(eq(actual,nominal,1e-5),'true section areas independently integrated')
 return s,views(s),{'faces':11,'actual_cylinders':cy,'actual_planar_faces':planes,'actual_partial_boundaries':boundaries,'actual_shared_intersection_lines':common,'actual_complement_void_volumes_mm3':[accurate_volume(q),accurate_volume(h[0])],'actual_complement_component_count':2,'actual_common_lens_through_probes':7,'actual_A_two_material_regions':actual_A_regions,'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
F=lambda q:(135+2*q[0],270-2*q[1]);T=lambda q:(135+2*q[0],375-2*q[1]);D=lambda q:(135+2*q[0],90-2*q[1]);A=lambda q:(350+2*q[0],300-2*q[1]);B=lambda q:(575+2*q[0],300-2*q[1]);C=lambda q:(350+2*q[0],100-2*q[1]);E=lambda q:(575+2*q[0],100-2*q[1]);G=lambda q:(575+2*q[0],420-2*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0403',name='Втулка учебная с перекрывающимися глухими участками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0403');z=Probe(p)
  for q,r,t,rot in[((59,286),(211,286),'⌀76',False),((71,176),(199,176),'⌀64',False),((38,190),(38,270),'40',True),((231,254),(231,270),'8',True),((330,244),(330,300),'28',True),((370,220),(370,272),'26',True),((607,292),(607,300),'4',True)]:z.dim(q,r,t,rot)
  for a,b in [((59,270),(59,288)),((211,270),(211,288)),((71,190),(71,174)),((199,190),(199,174)),((71,190),(36,190)),((59,270),(36,270)),((211,254),(233,254)),((211,270),(233,270)),((320,244),(332,244)),((320,300),(332,300)),((380,220),(368,220)),((380,272),(368,272)),((613,292),(605,292)),((613,300),(605,300))]:
   need(z.exact(a,b,.30),'actual feature extension address')
   for k in(.25,.5,.75):need(z.black(pos(a,(b[0]-a[0],b[1]-a[1]),k)),'actual extension raster')
  for fn,xy,rad,u,el,end,lab in [(D,(-6,0),18,(math.sqrt(.5),math.sqrt(.5)),(225,126),(270,126),'A: ⌀18'),(T,(7,0),16,(math.sqrt(.5),math.sqrt(.5)),(225,421),(270,421),'B: ⌀16'),(D,(16,15),6,(math.sqrt(.5),-math.sqrt(.5)),(218,33),(265,33),'H: ⌀6')]:z.leader(pos(fn(xy),u,rad),el,end,lab)
  for q,out,xy in[((45,375),(-1,0),(34,393)),((225,375),(1,0),(236,393))]:z.cut(q,out,(0,-1),'А',xy)
  for q,out,xy in[((45,60),(-1,0),(34,44)),((225,60),(1,0),(236,44))]:z.cut(q,out,(0,1),'Б',xy)
  for yy,tag in[(250,'В'),(230,'Г'),(202,'Д')]:
   for q,out,xy in[((45,yy),(-1,0),(29,yy+18)),((225,yy),(1,0),(244,yy+18))]:z.cut(q,out,(0,1),tag,xy)
  for t,x,y in [('А-А',350,204),('Б-Б',575,204),('В-В',350,16),('Г-Г',575,16),('Д-Д',575,332)]:z.tx(t,x,y)
  from centerlines import center_segments
  axis_strokes=0
  def axis(a,b,anchors):
   nonlocal axis_strokes
   rows=center_segments(a,b,anchors=anchors)
   for q,r in rows:
    need(z.exact(q,r,.30),'actual addressed centreline segment width')
    for t in(.25,.5,.75):need(z.black(pos(q,(r[0]-q[0],r[1]-q[1]),t)),'actual physical centreline ink')
   axis_strokes+=len(rows)
   need(len(rows)>1,'actual dash-dot axis pattern')
  for a,b,c in [((135,273),(135,187),[(135,270),(135,190)]),((350,303),(350,217),[(350,300),(350,220)]),((338,303),(338,241),[(338,300),(338,244)]),((364,275),(364,217),[(364,272),(364,220)])]:axis(a,b,c)
  for fn,local,r0 in[(D,[(-6,0)],38),(T,[(7,0)],38),(C,[(-6,0)],38),(E,[(-6,0),(7,0)],38),(G,[(7,0)],38)]:
   c=fn((0,0));sz=2*r0+4;aa=[c]+[fn(q)for q in local];axis((c[0]-sz,c[1]),(c[0]+sz,c[1]),aa);axis((c[0],c[1]-sz),(c[0],c[1]+sz),[c])
   for x,y in local:
    cc=fn((x,y));r1=9 if x<0 else 8;ss=2*r1+4;axis((cc[0],cc[1]-ss),(cc[0],cc[1]+ss),[cc])
  c=D((16,15));axis((c[0]-10,c[1]),(c[0]+10,c[1]),[c]);axis((c[0],c[1]-10),(c[0],c[1]+10),[c])
  z.table((325,360,400,440,488),350,[('Эл.','X','Y','Z'),('A','-6','0','0–28'),('B','7','0','14–40'),('H','16','-15','0–4')])
  for tx,y in [('Координаты центров и уровни, мм',340),('Начало — центр нижнего торца.',405),('X вправо, Y вверх на виде сверху.',414),('Z от нижней плоскости.',423),('A, B — глухие участки с перекрытием.',450),('Открытия — с противоположных торцов.',459),('Днища A и B частичные, Z28 и Z14.',468),('H — отдельное нижнее глухое.',477),('Общая линза сквозная; не третье отверстие.',486),('В-В: Z10; Г-Г: Z20; Д-Д: Z34.',500)]:z.tx(tx,325,y,True)
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn)in enumerate(zip(gs,(F,T,D,A,B,C,E,G))):
   rows=g['sharp']+g['silhouette']if i<3 else g['full']['sharp']+g['full']['silhouette']+g['section']
   aa,bb=z.contour(rows,fn);counts.append(aa);dense+=bb
  for g,fn,co,ai in[(gs[3],A,0,1),(gs[4],B,-15,1),(gs[5],C,10,2),(gs[6],E,20,2),(gs[7],G,34,2)]:
   full=g['full'];sd=segdata(segs(g['section']));fd=segdata(segs(g['section'])+segs(full['sharp']+full['silhouette']));rr=[]
   for a,b in segs(full['sharp']+full['silhouette']):
    for t in(.25,.5,.75):
     q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(q,sd)>.4:rr.append(fn(q))
   need(all(z.black(q)for q in rr),'actual rear-only ink');cnt=[0,0];ink=[0,0]
   for x in np.arange(-39.3,39.3,.77):
    for y in np.arange(-39.3 if ai==2 else .3,39.3 if ai==2 else 40,.67):
     xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/2
     if md((x,y),fd)<.26 or ai==1 and not 0<y<40:continue
     j=int(s.isInside(V(x,co,y)if ai==1 else V(x,y,co),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch',co,cnt,ratio));h.append({'rear_only':len(rr),'sample_counts':cnt,'ratios':ratio})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'short_segment_1200dpi_exact_center_checks':z.high_dpi_short_segments,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':8,'actual_cut_arrows':10,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'actual_centerline_segments':axis_strokes,'actual_extension_segments':14,'actual_extension_raster_samples':42,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0403.step';pdf=ROOT/'SPURV-0403.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_BRep_section_areas_mm2'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_A_B_centers_x','reverse_A_B_openings','shift_A_B_y_together','rotate_A_B_90','mirror_H_y','A_B_different_separation','no_actual_overlap','A_depth_wrong','B_depth_wrong','A_full_through','B_full_through','swap_A_B_radii_without_depth','remove_H','H_wrong_floor','H_communicates_wrong','missing_A','missing_B'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid()and len(q.Solids())==1,'actual new valid mutant')
   if mode in PROOF['same_volume_mutations']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<1e-5,'actual equal-volume address trap')
    probes=PROOF['same_volume_mutations'][mode]['changed_address_probes']
    for w in probes:need(bool(q.isInside(V(*w['xyz']),1e-8))==w['mutated'],('actual source addressed equal-volume mutant',mode,w))
    same[mode]={'delta_mm3':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_flange_d','wrong_H','wrong_A_d','wrong_B_d','wrong_H_d','wrong_A_depth','wrong_B_depth','wrong_H_depth','wrong_B_center','wrong_note','wrong_caption','wrong_station','reverse_А','reverse_Б','reverse_В','reverse_Г','reverse_Д','bad_offset','short_stroke','solid_axis','wrong_axis_address','wrong_scale_E','missing_rear_E','missing_hatch_A'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(59,268,70,272)),('masked_cut',(43,373,47,377)),('masked_dimension',(36,225,40,238)),('masked_axis',(134,220,136,230)),('masked_table',(330,356,358,360)),('masked_overlap_boundary',(576.8,88.55,577.8,89.6))]:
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
 report={'status':'pass','designation':'СПУРВ.0403','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger exact center; if [0.08,0.2] mm segment fails coarse quantized center, require exact local 1200dpi center, no expanded radius.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
