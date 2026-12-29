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
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':12,'CYLINDER':6},'true six cylinders and twelve planes')
 vol=PROOF['analytic_nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<1e-5,'independent exact nominal volume')
 cap=PROOF['A_B_circular_segment_area_mm2'];xc=PROOF['A_centroid_x_mm'];roof=[];rf=[]
 for key,n,cen,ar,limit in [('A',(-.2,0,1),(xc,0,30+.2*(xc-6)),cap*math.sqrt(1.04),6),('B',(0,.1,1),(-xc,0,31),cap*math.sqrt(1.01),-6)]:
  ll=math.sqrt(sum(t*t for t in n));n=tuple(t/ll for t in n);fs=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.normalAt().toTuple(),n,1e-8)and eq(f.Center().toTuple(),cen,1e-6)and abs(accurate_area(f)-ar)<1e-5];need(len(fs)==1,'actual addressed true inclined plane normal center area')
  f=fs[0];rf.append(f);head=[q for q in s.Faces()if q.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(q.wrapped).Cylinder().Radius()-14)<1e-8];need(len(head)==1,'actual head cylinder')
  shared=[e for e in f.Edges()if any(k.isSame(e)for k in head[0].Edges())];need(shared,'actual shared roof/cylinder edge')
  count=0;worst=0.
  for e in shared:
   for t in np.linspace(0,1,51):
    x,y,z=e.positionAt(float(t)).toTuple();res=max(abs(math.hypot(x,y)-14),abs(z-(30+.2*(x-6)if key=='A'else 31-.1*y)));need(res<1e-6 and (x>=6-1e-6 if key=='A'else x<=-6+1e-6),'actual trimmed curved boundary on both exact surfaces');worst=max(worst,res);count+=1
  vertical=[p for p in s.Faces()if p.geomType()=='PLANE'and abs(p.Center().x-limit)<1e-8 and abs(abs(p.normalAt().x)-1)<1e-8 and abs(p.Center().z-32)<1.0];need(len(vertical)==1,'true vertical step plane')
  need(any(any(k.isSame(e)for k in vertical[0].Edges())for e in f.Edges()),'actual roof-step shared edge')
  roof.append({'feature':key,'normal':n,'center':cen,'area':accurate_area(f),'actual_shared_edge_curve_types':[e.geomType()for e in shared],'actual_boundary_samples':count,'max_residual_mm':worst})
 need(abs(rf[0].normalAt().x*rf[1].normalAt().x+rf[0].normalAt().y*rf[1].normalAt().y)<1e-10,'actual mutually orthogonal horizontal slope directions')
 cy=[]
 for key,r,c,lo,hi,ar in [('lower_stem',6,(0,0),0,10,120*math.pi),('upper_stem',6,(0,0),13,24,132*math.pi),('groove',5,(0,0),10,13,30*math.pi),('C1',2,(0,-1),29,34,10*math.pi),('C2',2,(0,5),29,34,10*math.pi)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8 and eq(BRepAdaptor_Surface(f.wrapped).Cylinder().Location().Coord()[:2],c)and eq((f.BoundingBox().zmin,f.BoundingBox().zmax),(lo,hi))];need(len(fs)==1,'unique actual addressed cylinder')
  f=fs[0];cc=BRepAdaptor_Surface(f.wrapped).Cylinder();need(abs(abs(cc.Axis().Direction().Z())-1)<1e-8 and abs(accurate_area(f)-ar)<1e-5,'actual cylinder axis extent and surface area')
  ee=[e for e in f.Edges()if e.geomType()=='CIRCLE'];need(len(ee)==2 and all(abs(e.Length()-(math.pi*r if key.startswith('C')else 2*math.pi*r))<1e-6 for e in ee),'actual two true end arcs, semicircle or full circle')
  cy.append({'feature':key,'radius':r,'center':c,'extent':[lo,hi],'area':accurate_area(f),'actual_boundary_arc_lengths':[e.Length()for e in ee]})
 fs=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(0,2,29))and abs(accurate_area(f)-(24+4*math.pi))<1e-5];need(len(fs)==1,'actual obround flat floor')
 need(Counter(e.geomType()for e in fs[0].outerWire().Edges())=={'CIRCLE':2,'LINE':2},'true obround 2 arcs+2 tangent straight edges')
 for e in fs[0].outerWire().Edges():
  if e.geomType()=='LINE':need(abs(e.Length()-6)<1e-8 and abs(abs(e.startPoint().x)-2)<1e-8 and abs(e.startPoint().x-e.endPoint().x)<1e-8,'actual tangent sides x±2 length6')
  else:
   cc=BRepAdaptor_Curve(e.wrapped).Circle();need(abs(cc.Radius()-2)<1e-8 and any(eq(cc.Location().Coord(),(0,y,29))for y in(-1,5))and abs(e.Length()-2*math.pi)<1e-6,'true semicircle floor edge address')
 for z in(10,13):
  f=[q for q in s.Faces()if q.geomType()=='PLANE'and eq(q.Center().toTuple(),(0,0,z))and abs(accurate_area(q)-11*math.pi)<1e-6];need(len(f)==1 and len(f[0].Wires())==2,'actual full annular groove shoulder')
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('source witness',q['xyz']))
 # actual complement separates both reliefs, capsule and full annular groove.
 envelope=cq.Solid.makeCylinder(6,24,V(0,0,0)).fuse(cq.Solid.makeCylinder(14,10,V(0,0,24))).clean();cmp=envelope.cut(s).clean();sol=cmp.Solids();need(cmp.isValid()and len(sol)==4,'actual four disconnected removed regions')
 vv=[accurate_volume(q)for q in sol];expected=[v for k,v in PROOF['component_volumes_mm3'].items()if not k.startswith('gross')];need(eq(sorted(vv),sorted(expected),1e-5),'true independent removed volumes')
 nominal=[492.4,14*math.sqrt(96),512.0]
 actual=[accurate_area(s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))))for p,n in [((0,0,20),(0,1,0)),((-10,0,29),(1,0,0)),((0,0,20),(1,0,0))]]
 need(eq(actual,nominal,1e-5),('actual sections',actual,nominal))
 return s,views(s),{'faces':18,'actual_cylinders':cy,'actual_roof_planes':roof,'actual_void_volumes':vv,'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
F=lambda q:(130+5*q[0],295-5*q[1]);T=lambda q:(130+5*q[0],430-5*q[1]);R=lambda q:(325+5*q[0],295-5*q[1]);A=lambda q:(515+5*q[0],295-5*q[1]);B=lambda q:(345+5*q[0],600-5*q[1]);C=lambda q:(720+5*q[0],295-5*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0412',name='Штифт учебный с двумя разнонаклонными участками головки',scale='5:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0412');z=Probe(p)
  for q,r,t,rot in [((60,111),(200,111),'⌀28',False),((100,310),(160,310),'⌀12',False),((40,125),(40,295),'34',True),((82,175),(82,295),'24',True),((178,230),(178,245),'3',True),((178,245),(178,295),'10',True),((802,125),(802,150),'5',True)]:z.dim(q,r,t,rot)
  for a,b in [((60,140),(60,109)),((200,137),(200,109)),((100,295),(100,312)),((160,295),(160,312)),((100,125),(38,125)),((100,295),(38,295)),((60,175),(84,175)),((100,295),(80,295)),((155,230),(180,230)),((155,245),(180,245)),((160,295),(180,295)),((755,125),(804,125)),((755,150),(804,150))]:
   need(z.exact(a,b,.30),'actual feature extension address')
   for k in(.25,.5,.75):need(z.black(pos(a,(b[0]-a[0],b[1]-a[1]),k)),'actual extension raster')
  z.leader((155,237.5),(201,216),(242,216),'⌀10');z.leader(T((0,7)),(209,383),(251,383),'R2')
  for q,out,xy in[((49,430),(-1,0),(35,448)),((211,430),(1,0),(225,448))]:z.cut(q,out,(0,-1),'А',xy)
  for xx,tag in[(80,'Б'),(130,'В')]:
   for q,out,xy in[((xx,350),(0,-1),(xx+11,343)),((xx,510),(0,1),(xx+11,528))]:z.cut(q,out,(-1,0),tag,xy)
  z.arr((237,192),(-1,0),True);need(z.exact((250,192),(237,192),.30),'actual sight arrow shaft');z.tx('Г',255,185);z.tx('Г',325,113)
  for t,x,y in [('А-А',515,113),('Б-Б',345,414),('В-В',720,113)]:z.tx(t,x,y)
  from centerlines import center_segments
  axis_strokes=0
  def axis(a,b,anchors):
   nonlocal axis_strokes
   rows=center_segments(a,b,anchors=anchors)
   for q,r in rows:
    need(z.exact(q,r,.30),'actual addressed centreline segment width')
    for t in(.25,.5,.75):need(z.black(pos(q,(r[0]-q[0],r[1]-q[1]),t)),'actual physical centreline ink')
   axis_strokes+=len(rows)
  for fn in(F,R,A,C):axis(fn((0,35)),fn((0,-1)),[fn((0,0)),fn((0,34))])
  axis(T((-15,0)),T((15,0)),[T((0,0))]);axis(T((0,-15)),T((0,15)),[T((0,0)),T((0,-1)),T((0,5))])
  z.table((440,505,565,625,690),359,[('Элемент','X','Y','Z'),('Головка','0','0','24–34'),('A','X>6','*','30–34'),('Б','X<-6','*','*'),('C1','0','-1','29–34'),('C2','0','5','29–34'),('Канавка','0','0','10–13')])
  z.tx('Координаты и уровни, мм',440,348,True)
  for i,t in enumerate(['* A: нижняя плоскость Z=30+0,2(X-6).','* Б: нижняя плоскость Z=31-0,1Y.','A и Б ограничены окружностью R14.','C: две полуокружности R2, центры C1 и C2,','две касательные стороны, плоское дно Z29.','Канавка кольцевая по всей окружности.','Начало X,Y — ось; X вправо, Y вверх на виде сверху;','Z0 — нижний торец.']):z.tx(t,440,451+9*i,True)
  for i,t in enumerate(['А-А: Y0; Б-Б: X=-10; В-В: X0.','Два наклонных участка независимы.']):z.tx(t,270,530+9*i,True)
  need(not any('A: Z=30-0,2' in ''.join(chr(c[0])for c in t['chars'])for t in z.tr),'false slope annotation')
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn) in enumerate(zip(gs,(F,T,R,A,B,C))):
   rows=g['sharp']+g['silhouette']if i<3 else g['full']['sharp']+g['full']['silhouette']+g['section'];aa,bb=z.contour(rows,fn);counts.append(aa);dense+=bb
  for g,fn,ai,co in [(gs[3],A,1,0),(gs[4],B,0,-10),(gs[5],C,0,0)]:
   sd=segdata(segs(g['section']));fd=segdata(segs(g['section'])+segs(g['full']['sharp']+g['full']['silhouette']));cnt=[0,0];ink=[0,0];rear=[]
   for a,b in segs(g['full']['sharp']+g['full']['silhouette']):
    for t in(.25,.5,.75):
     pt=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(pt,sd)>.2:rear.append(fn(pt))
   need(all(z.black(q)for q in rear),'actual rear-only ink')
   for x in np.arange(-15,15,.53):
    for y in np.arange(23.3 if co==-10 else .3,34,.47):
     xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/5
     if md((x,y),fd)<.13 or not 0<y<34:continue
     j=int(s.isInside(V(x,co,y)if ai==1 else V(co,x,y),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch',co,cnt,ratio));h.append({'sample_counts':cnt,'ratios':ratio,'rear_only':len(rear)})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_5_to_1':6,'actual_cut_arrows':6,'actual_sight_arrows':1,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'actual_centerline_segments':axis_strokes,'actual_extension_segments':13,'actual_extension_raster_samples':39,'selected_glyph_1200dpi':z.checked,'aux':aux}
def occ_mut(p,m):
 x,y,z=p;r=math.hypot(x,y)
 if not 0<z<34:return False
 if z<24:
  if r>=6:return False
  lo,hi=(12,15) if m=='groove_shift'else(10,13)
  return not(lo<z<hi and r>5)
 if r>=14:return False
 xx=-x if m=='mirror_reliefs'else x;roof=30+.2*(xx-6);mean=PROOF['A_mean_plane_z_for_same_volume_traps'];xb=PROOF['A_centroid_x_mm']
 if m=='A_reverse_centroid':roof=mean-.2*(xx-xb)
 if m=='A_flat_centroid':roof=mean
 B=31+.1*y if m=='B_slope_mirror'else 31-.1*y
 if xx>6 and z>roof or xx<-6 and z>B:return False
 lo,hi=(-5,1)if m=='C_mirror'else(-1,5)
 return not(z>29 and math.hypot(x,y-min(max(y,lo),hi))<2)
def main():
 step=ROOT/'SPURV-0412.step';pdf=ROOT/'SPURV-0412.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_BRep_section_areas_mm2'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_reliefs','A_reverse_centroid','A_flat_centroid','B_slope_mirror','C_mirror','groove_shift','wrong_A_slope','wrong_cap_boundary','missing_A','missing_B','wrong_C_radius','C_through','wrong_C_floor','missing_C','wrong_groove_root','partial_groove'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid()and len(q.Solids())==1,'actual new valid mutant')
   if mode in PROOF['equal_volume_traps']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<1e-5,'actual equal-volume address trap')
    probes=[{'xyz':w['xyz'],'mutated':occ_mut(w['xyz'],mode)}for w in PROOF['probes']if occ_mut(w['xyz'],mode)!=w['material']];need(len(probes)==PROOF['equal_volume_traps'][mode]['changed_address_count'],'independent full source flip count')
    for w in probes:need(bool(q.isInside(V(*w['xyz']),1e-8))==w['mutated'],('actual source addressed equal-volume mutant',mode,w))
    same[mode]={'delta_mm3':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_head_d','wrong_height','wrong_groove','wrong_R','wrong_C_depth','wrong_slope','wrong_note','wrong_caption','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','solid_axis','wrong_scale_B','missing_rear_A','missing_hatch_A'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(99,270,101,275)),('masked_cut',(47,428,51,432)),('masked_dimension',(39,225,41,238)),('masked_axis',(129,220,131,230)),('masked_table',(440,359,445,361)),('masked_relief_boundary',(559.5,141.4,561,142.8))]:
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
 report={'status':'pass','designation':'СПУРВ.0412','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger exact center; if [0.08,0.2] mm segment fails coarse quantized center, require exact local 1200dpi center, no expanded radius.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
