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
  self.p=p;self.paths=p.get_drawings();need(all((r.get('fill')is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in self.paths),'unsupported overpaint / masked physical ink');self.bins={};self.arrows=[];self.dots=[];self.checked=0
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
    for j in range(n):need(self.black(pos(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),'actual black contour raster');dense+=1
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
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':8,'CYLINDER':6,'EXTRUSION':1},'true cylinders planes and exact ellipse extrusion')
 vol=PROOF['nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<1e-5,'independent exact nominal volume with adaptive quadrature')
 cy=[]
 for key,r,loc,lo,hi in [('flange',38,(0,0),0,7),('outer_body',30,(0,0),7,40),('well_upper',24,(0,0),18,40),('well_lower',20,(0,0),8,18),('island',8,(4,-3),8,26),('H',3,(-31,0),0,4)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'unique actual addressed cylinder');f=fs[0];c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location().Coord();b=f.BoundingBox()
  need(eq(p[:2],loc)and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((b.zmin,b.zmax),(lo,hi))and abs(f.Area()-2*math.pi*r*(hi-lo))<1e-5,'actual cylinder address axis radius extent')
  circles=[BRepAdaptor_Curve(e.wrapped).Circle()for e in f.Edges()if e.geomType()=='CIRCLE'];need(len(circles)==2 and eq(sorted(q.Location().Z()for q in circles),(lo,hi))and all(eq(q.Location().Coord()[:2],loc)and abs(q.Radius()-r)<1e-8 for q in circles),'two actual circular boundaries')
  cy.append({'feature':key,'axis':c.Axis().Direction().Coord(),'location':p,'radius':r,'extent':[lo,hi],'true_circle_edges':2})
 f=[f for f in s.Faces()if f.geomType()=='EXTRUSION'][0];ad=BRepAdaptor_Surface(f.wrapped);c=ad.BasisCurve().Ellipse();need(eq((c.MajorRadius(),c.MinorRadius()),(3,2))and eq(c.Location().Coord()[:2],(4,-3))and abs(abs(c.XAxis().Direction().X())-1)<1e-8 and abs(abs(ad.Direction().Z())-1)<1e-8,'true analytical ellipse semiaxes orientation/center and extrusion')
 ed=[BRepAdaptor_Curve(e.wrapped).Ellipse()for e in f.Edges()if e.geomType()=='ELLIPSE'];need(len(ed)==2 and eq(sorted(e.Location().Z()for e in ed),(20,26))and all(eq(e.Location().Coord()[:2],(4,-3))and eq((e.MajorRadius(),e.MinorRadius()),(3,2))for e in ed),'actual two complete ellipse boundaries')
 err=ner=0;cnt=0
 for u in np.linspace(ad.FirstUParameter(),ad.LastUParameter(),121):
  for v in np.linspace(ad.FirstVParameter(),ad.LastVParameter(),7):
   x,y,z=ad.Value(float(u),float(v)).Coord();err=max(err,abs(((x-4)/3)**2+((y+3)/2)**2-1));n=np.array([(x-4)/9,(y+3)/4,0]);n/=np.linalg.norm(n);nn=np.array(f.normalAt(V(x,y,z)).toTuple());ner=max(ner,abs(abs(np.dot(n,nn))-1));cnt+=1
 need(err<1e-8 and ner<1e-8,'actual analytic ellipse and normal')
 planes=[]
 for key,z,ar,n in [('bottom',0,1435,(0,0,-1)),('flange_shoulder',7,544,(0,0,1)),('well_floor',8,336,(0,0,1)),('well_step',18,176,(0,0,1)),('top_rim',40,324,(0,0,1)),('island_top',26,58,(0,0,1)),('ellipse_floor',20,6,(0,0,1)),('H_floor',4,9,(0,0,-1))]:
  fs=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Center().z-z)<1e-8 and abs(accurate_area(f)-math.pi*ar)<1e-5 and eq(f.normalAt().toTuple(),n)];need(len(fs)==1,'actual addressed planar face/floor '+key)
  if key=='ellipse_floor':need(eq(fs[0].Center().toTuple(),(4,-3,20)),'ellipse floor address')
  if key=='H_floor':need(eq(fs[0].Center().toTuple(),(-31,0,4)),'lower blind floor address')
  planes.append({'feature':key,'z':z,'actual_area':accurate_area(fs[0]),'center':fs[0].Center().toTuple(),'normal':n})
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('independent source witness',q['xyz']))
 # Section areas independently derived as exact circular chords, one ellipse chord and one round hole chord.
 w=lambda r,y:2*math.sqrt(r*r-y*y)
 nominal=[7*w(38,3)+33*w(30,3)-10*w(20,3)-22*w(24,3)+18*16-6*6,7*76+33*60-10*40-22*48+18*w(8,3)-4*6,math.pi*(324+58)]
 actual=[];faces=[]
 for p,n in [((0,-3,20),(0,1,0)),((0,0,20),(0,1,0)),((0,0,23),(0,0,1))]:
  f=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));actual.append(accurate_area(f));faces.append(sorted(accurate_area(g)for g in f.Faces()))
 need(eq(actual,nominal,1e-5)and len(faces[0])==len(faces[1])==1 and eq(faces[2],[58*math.pi,324*math.pi],1e-5),'true section areas and two discrete material regions in C')
 # Integral island: actual planar material areas immediately below and above the well floor.
 for zz,ar in [(7.9,900),(8.1,900-400+64),(17.9,900-400+64),(18.1,900-576+64),(19.9,900-576+64),(20.1,900-576+58),(25.9,900-576+58),(26.1,900-576)]:
  q=s.intersect(cq.Face.makePlane(200,200,V(0,0,zz),V(0,0,1)));need(abs(accurate_area(q)-math.pi*ar)<1e-5,'actual material/void layer area')
 gs=views(s);need(len(gs[3]['tangent_zero_area'])==1 and abs(gs[3]['material_section_area']-actual[0])<1e-5,'only exact tangent line excluded from hatch contour physical face')
 return s,gs,{'faces':15,'actual_cylinders':cy,'actual_planar_faces':planes,'actual_elliptical_extrusion':{'semiaxes':[3,2],'actual_center':c.Location().Coord(),'actual_samples':cnt,'max_equation_residual':err,'max_normal_dot_error':ner,'true_ellipse_edges':2},'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'nonadaptive_default_volume_not_authoritative':s.Volume(),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal,'actual_material_faces_by_section':faces,'A_tangent_zero_area':gs[3]['tangent_zero_area'],'integral_material_layer_probes':8,'C_two_actual_material_regions':True}
F=lambda q:(135+2*q[0],283-2*q[1]);T=lambda q:(135+2*q[0],385-2*q[1]);D=lambda q:(135+2*q[0],95-2*q[1]);A=lambda q:(360+2*q[0],283-2*q[1]);B=lambda q:(560+2*q[0],283-2*q[1]);C=lambda q:(400+2*q[0],105-2*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0397',name='Стакан учебный с эксцентричным островком',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0397');z=Probe(p)
  for q,r,t,rot in[((59,301),(211,301),'⌀76',False),((75,186),(195,186),'⌀60',False),((38,203),(38,283),'40',True),((230,269),(230,283),'7',True),((512,216),(608,216),'⌀48',False),((352,215),(384,215),'⌀16',False),((498,275),(498,283),'4',True)]:z.dim(q,r,t,rot)
  for a,b in [((59,283),(59,303)),((211,283),(211,303)),((75,203),(75,184)),((195,203),(195,184)),((75,203),(36,203)),((59,283),(36,283)),((211,269),(232,269)),((211,283),(232,283)),((512,203),(512,218)),((608,203),(608,218)),((352,231),(352,213)),((384,231),(384,213)),((504,275),(496,275)),((504,283),(496,283))]:
   need(z.exact(a,b,.30),'actual feature extension address')
   for k in(.25,.5,.75):need(z.black(pos(a,(b[0]-a[0],b[1]-a[1]),k)),'actual extension raster')
  z.leader((135-20*math.sqrt(3),365),(65,335),(30,335),'П1: ⌀40')
  c=D((-31,0));u=(math.sqrt(.5),-math.sqrt(.5));q=pos(c,u,6);el=pos(c,u,30);z.leader(q,el,(132,el[1]),'H: ⌀6')
  c=T((4,-3));z.leader(pos(c,(1,0),6),(235,420),(275,420),'Э: 6×4')
  for q,out,xy in[((45,391),(-1,0),(34,409)),((225,391),(1,0),(236,409))]:z.cut(q,out,(0,-1),'А',xy)
  for q,out,xy in[((45,95),(-1,0),(34,79)),((225,95),(1,0),(236,79))]:z.cut(q,out,(0,1),'Б',xy)
  for q,out,xy in[((45,237),(-1,0),(34,255)),((225,237),(1,0),(236,255))]:z.cut(q,out,(0,1),'В',xy)
  for t,x,y in [('А-А',360,188),('Б-Б',560,188),('В-В',400,21)]:z.tx(t,x,y)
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
  axis((135,286),(135,200),[(135,283),(135,203)])
  from centerlines import center_segments_with_breaks
  for q,r in center_segments_with_breaks((560,286),(560,200),anchors=[(560,283),(560,203)],width=.30,break_boxes=[(555,207.5,565,215.8)]):
   need(z.exact(q,r,.30),'actual centered B-B axis excluding measured label')
   for t in(.25,.5,.75):need(z.black(pos(q,(r[0]-q[0],r[1]-q[1]),t)),'actual B-B centreline raster')
   axis_strokes+=1
  for fn,cx,cy,r0 in[(T,0,0,38),(D,0,0,38),(C,0,0,38),(T,4,-3,8),(C,4,-3,8),(D,-31,0,3)]:
   c=fn((cx,cy));sz=2*r0+4;axis((c[0]-sz,c[1]),(c[0]+sz,c[1]),[c]);axis((c[0],c[1]-sz),(c[0],c[1]+sz),[c])
  axis((368,269),(368,228),[(368,267),(368,231)])
  z.table((652,688,726,765,816),62,[('Эл.','X','Y','Z'),('Фл.','0','0','0–7'),('Нар.','0','0','7–40'),('П1','0','0','8–18'),('П2','0','0','18–40'),('О','4','-3','8–26'),('Э','4','-3','20–26'),('H','-31','0','0–4')])
  for tx,y in [('Координаты центров и уровни, мм',52),('Начало — центр нижнего торца.',157),('X вправо, Y вверх на виде сверху.',166),('Z от нижней плоскости.',175),('П1, П2 — ступени открытой полости.',205),('О — цельный островок, ⌀16.',214),('Э — глухое эллиптическое:',223),('   оси X6, Y4; глубина 6 мм.',232),('H — независимое нижнее глухое.',241)]:z.tx(tx,652,y,True)
  for tx,y in [('В-В: разрез Z23.',322),('Островок соединён с нижним телом.',331),('Днища и уступы заданы уровнями Z.',340)]:z.tx(tx,335,y,True)
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn)in enumerate(zip(gs,(F,T,D,A,B,C))):
   rows=g['sharp']+g['silhouette']if i<3 else g['full']['sharp']+g['full']['silhouette']+g['section']
   aa,bb=z.contour(rows,fn);counts.append(aa);dense+=bb
  for g,fn,co,ai in[(gs[3],A,-3,1),(gs[4],B,0,1),(gs[5],C,23,2)]:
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
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':6,'actual_cut_arrows':6,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'actual_centerline_segments':axis_strokes,'actual_extension_segments':14,'actual_extension_raster_samples':42,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0397.step';pdf=ROOT/'SPURV-0397.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_BRep_section_areas_mm2'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_island_and_ellipse_y','shift_ellipse_only','shift_lower_hole_azimuth','shift_island_and_ellipse_x','ellipse_axes_swap','wrong_well_step_z','wrong_well_radius','wrong_island_top','island_not_integral','wrong_ellipse_depth','lower_hole_wrong_depth','lower_hole_through','remove_island','wrong_flange_r','missing_lower_hole','missing_ellipse'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid(),'actual new valid mutant')
   if mode in PROOF['same_volume_mutations']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<1e-5,'actual equal-volume address trap')
    probes=PROOF['same_volume_mutations'][mode]['changed_address_probes']
    for w in probes:need(bool(q.isInside(V(*w['xyz']),1e-8))==w['mutated'],('actual source addressed equal-volume mutant',mode,w))
    same[mode]={'delta_mm3':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_flange_d','wrong_H','wrong_well_d','wrong_lower_well_d','wrong_lower_d','wrong_ellipse_axes','wrong_ellipse_center','wrong_ellipse_depth','wrong_lower_depth','wrong_note','wrong_caption','wrong_station','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','solid_axis','wrong_axis_address','wrong_scale_C','missing_rear_C','missing_hatch_C'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(59,281,70,285)),('masked_cut',(43,389,47,393)),('masked_dimension',(36,233,40,246)),('masked_axis',(134,230,136,240)),('masked_table',(660,67,683,72))]:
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
 report={'status':'pass','designation':'СПУРВ.0397','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
