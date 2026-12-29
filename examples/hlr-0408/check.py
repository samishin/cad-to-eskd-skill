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
  for q,r in center_segments(a,b,anchors=c if isinstance(c,list)else[c],solid=solid):
   need(self.exact(q,r,.30),'actual addressed centreline');need(all(self.black(pos(q,(r[0]-q[0],r[1]-q[1]),t))for t in(.25,.5,.75)),'actual centerline raster')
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
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':16,'CYLINDER':5},'actual five cylinders and sixteen planes')
 nom=PROOF['independent_analytic_geometry'];vol=PROOF['nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<1e-5,'independent exact nominal volume')
 cy=[]
 for key,r,c,lo,hi,ar in [('major',12,(-10,0),32,42,120*nom['large_arc_angle']),('minor',8,(14,0),32,42,80*nom['small_arc_angle']),('stem',7,(-10,0),0,32,2*math.pi*7*32-140*math.acos(5/7)),('through',2.5,(14,0),32,42,50*math.pi),('H',2,(-10,0),0,5,20*math.pi)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'unique actual cylinder')
  f=fs[0];cc=BRepAdaptor_Surface(f.wrapped).Cylinder();bb=f.BoundingBox()
  need(eq(cc.Location().Coord()[:2],c)and abs(abs(cc.Axis().Direction().Z())-1)<1e-8 and eq((bb.zmin,bb.zmax),(lo,hi))and abs(accurate_area(f)-ar)<1e-5,'actual cylinder address axis extent area')
  cy.append({'feature':key,'radius':r,'center':c,'area':accurate_area(f)})
 headfaces=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.BoundingBox().zmin-32)<1e-8 and abs(f.BoundingBox().zmax-42)<1e-8]
 need(len(headfaces)==2 and all(abs(accurate_area(f)-10*nom['true_tangent_length'])<1e-5 for f in headfaces),'two true tangent side planes')
 top=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Center().z-42)<1e-8];need(len(top)==1,'one top face')
 outer=top[0].outerWire();need(Counter(e.geomType()for e in outer.Edges())=={'CIRCLE':2,'LINE':2},'true arc and tangent boundary')
 for e in outer.Edges():
  if e.geomType()=='LINE':
   pp,qq=e.startPoint().toTuple(),e.endPoint().toTuple();need(abs(e.Length()-nom['true_tangent_length'])<1e-6,'true tangent length')
   for p in (pp,qq):need(any(eq(p[:2],x)for x in nom['tangent_endpoints']),'actual tangent endpoint')
   for p in (pp,qq):
    cen=(-10,0)if p[0]<0 else(14,0);d=(qq[0]-pp[0],qq[1]-pp[1]);need(abs(sum(d[i]*(p[i]-cen[i])for i in(0,1)))<1e-6,'actual tangent perpendicular radius')
  else:
   c=BRepAdaptor_Curve(e.wrapped).Circle();r=c.Radius();need((abs(r-12)<1e-8 and eq(c.Location().Coord(),(-10,0,42))and abs(e.Length()-12*nom['large_arc_angle'])<1e-6)or(abs(r-8)<1e-8 and eq(c.Location().Coord(),(14,0,42))and abs(e.Length()-8*nom['small_arc_angle'])<1e-6),'actual addressed exact circular arc')
 for z,a,c in [(36,nom['hexagonal_floor_area'],(-10,0,36)),(5,4*math.pi,(-10,0,5))]:
  fs=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),c)and abs(accurate_area(f)-a)<1e-5];need(len(fs)==1,'actual flat blind floor')
  if z==36:
   vs=[v.toTuple()for v in fs[0].Vertices()];need(len(vs)==6 and all(any(eq(v,(-10+5*math.cos(math.radians(k*60)),5*math.sin(math.radians(k*60)),36))for v in vs)for k in range(6)),'actual six addressed hex vertices')
 flat=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(-10,5,15))];need(len(flat)==1 and abs(accurate_area(flat[0])-20*math.sqrt(24))<1e-6,'actual finite plane Y5 and extent')
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('source witness',q['xyz']))
 # A includes full head width and two holes; B intersects major head and actual flat; C transverse stem.
 nominal=[14*32+44*10-10*6-5*10-4*5,14*32+24*10-2*math.sqrt(3)*5/2*6-4*5-2*10,nom['nominal_stem_section_area_z15']]
 actual=[accurate_area(s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))))for p,n in [((0,0,20),(0,1,0)),((-10,0,20),(1,0,0)),((0,0,15),(0,0,1))]]
 need(eq(actual,nominal,1e-5),('actual sections',actual,nominal))
 return s,views(s),{'faces':21,'actual_cylinders':cy,'actual_two_tangent_planes':2,'actual_top_boundary_types':['CIRCLE','CIRCLE','LINE','LINE'],'actual_hex_vertices':6,'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
F=lambda q:(150+2*q[0],250-2*q[1]);T=lambda q:(150+2*q[0],355-2*q[1]);D=lambda q:(150+2*q[0],80-2*q[1]);R=lambda q:(315+2*q[0],250-2*q[1]);A=lambda q:(475+2*q[0],250-2*q[1]);B=lambda q:(625+2*q[0],250-2*q[1]);C=lambda q:(475+2*q[0],380-2*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0408',name='Палец учебный с двурадиусной касательной головкой',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0408');z=Probe(p)
  # No unstarred redundant 10 closed axial dimension 42=32+10.
  need(not z.exact((209,166),(209,186),.30),'closed linear dimension chain 42=32+10')
  need(not z.exact((194,166),(211,166),.30)and not z.exact((194,186),(211,186),.30),'residual redundant dimension extension')
  need(not any(''.join(chr(c[0])for c in t['chars'])=='10' and t['dir'][1]<-.99 and abs(t['chars'][0][2][0]/U-207.2)<1.5 and abs((t['bbox'][1]+t['bbox'][3])/2/U-176)<1.5 for t in z.tr),'residual redundant text')
  for q,r,t,rot in [((116,265),(144,265),'⌀14',False),((83,166),(83,250),'42',True),((97,186),(97,250),'32',True),((130,399),(178,399),'24',False),((414,166),(414,178),'6',True),((415,240),(415,250),'5',True)]:z.dim(q,r,t,rot)
  for a,b in [((116,250),(116,267)),((144,250),(144,267)),((106,166),(81,166)),((116,250),(81,250)),((106,186),(95,186)),((116,250),(95,250)),((130,355),(130,401)),((178,355),(178,401)),((445,166),(412,166)),((445,178),(412,178)),((451,240),(413,240)),((451,250),(413,250))]:
   need(z.exact(a,b,.30),'actual feature extension address')
   for k in(.25,.5,.75):need(z.black(pos(a,(b[0]-a[0],b[1]-a[1]),k)),'actual extension raster')
  for fn,xy,rad,u,el,end,lab in [(T,(-10,0),24,(-1,0),(88,328),(55,328),'R12'),(T,(14,0),16,(1,0),(215,328),(254,328),'R8'),(T,(14,0),5,(0,-1),(213,300),(253,300),'⌀5'),(D,(-10,0),4,(0,-1),(190,38),(236,38),'⌀4')]:z.leader(pos(fn(xy),u,rad),el,end,lab)
  for q,out,xy in[((95,355),(-1,0),(79,374)),((205,355),(1,0),(221,374))]:z.cut(q,out,(0,-1),'А',xy)
  for q,out,xy in[((130,319),(0,-1),(142,307)),((130,391),(0,1),(142,408))]:z.cut(q,out,(-1,0),'Б',xy)
  for q,out,xy in[((106,220),(-1,0),(91,237)),((156,220),(1,0),(174,237))]:z.cut(q,out,(0,1),'В',xy)
  z.arr((215,200),(-1,0),True);need(z.exact((228,200),(215,200),.30),'actual sight arrow shaft');z.tx('Г',235,193);z.tx('Г',315,151)
  for t,x,y in [('А-А',475,151),('Б-Б',625,151),('В-В',455,350)]:z.tx(t,x,y)
  for fn in(T,D):
   z.axes(fn((-24,0)),fn((24,0)),[fn((-10,0)),fn((14,0))])
   for x,r1 in[(-10,12),(14,8)]:z.axes(fn((x,-r1-2)),fn((x,r1+2)),[fn((x,0))])
  for fn in(F,A):
   z.axes(fn((-10,43.5)),fn((-10,-1.5)),[fn((-10,0)),fn((-10,42))]);z.axes(fn((14,43.5)),fn((14,30.5)),[fn((14,32)),fn((14,42))])
  for fn in(R,B):z.axes(fn((0,43.5)),fn((0,-1.5)),[fn((0,0)),fn((0,42))])
  z.axes(C((-19,0)),C((-1,0)),[C((-10,0))]);z.axes(C((-10,-9)),C((-10,7)),[C((-10,0))])
  z.table((40,95,140,185,235,285),453,[('Элемент','X','Y','Z','Размер'),('Стержень','-10','0','0–32','⌀14'),('Головка 1','-10','0','32–42','R12'),('Головка 2','14','0','32–42','R8'),('Шестигр.','-10','0','36–42','R5'),('Сквозное','14','0','32–42','⌀5'),('Глухое','-10','0','0–5','⌀4')])
  for i,t in enumerate(['Положение X, Y по виду сверху; Z от торца стержня.','Контур головки — две общие внешние касательные к дугам.','Шесть вершин на окружности R5; первая вершина по +X.','Лыска: Y=5; Z=10–20. В-В: Z=15.','А-А: Y=0; Б-Б: X=-10.']):z.tx(t,320,460+10*i,True)
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn) in enumerate(zip(gs,(F,T,D,R,A,B,C))):
   rows=g['sharp']+g['silhouette']if i<4 else g['full']['sharp']+g['full']['silhouette']+g['section'];aa,bb=z.contour(rows,fn);counts.append(aa);dense+=bb
  for g,fn,ai,co in [(gs[4],A,1,0),(gs[5],B,0,-10),(gs[6],C,2,15)]:
   sd=segdata(segs(g['section']));fd=segdata(segs(g['section'])+segs(g['full']['sharp']+g['full']['silhouette']));cnt=[0,0];ink=[0,0];rear=[]
   for a,b in segs(g['full']['sharp']+g['full']['silhouette']):
    for t in(.25,.5,.75):
     pt=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(pt,sd)>.4:rear.append(fn(pt))
   need(all(z.black(q)for q in rear),'actual rear-only ink')
   for x in np.arange(-23,23,.71):
    for y in np.arange(-13 if ai==2 else .3,13 if ai==2 else 42,.67):
     xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/2
     if md((x,y),fd)<.26 or ai!=2 and not 0<y<42:continue
     j=int(s.isInside(V(x,co,y)if ai==1 else V(co,x,y)if ai==0 else V(x,y,co),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch',co,cnt,ratio));h.append({'sample_counts':cnt,'ratios':ratio,'rear_only':len(rear)})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':7,'actual_cut_arrows':6,'actual_sight_arrows':1,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0408.step';pdf=ROOT/'SPURV-0408.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_BRep_section_areas_mm2'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_head_and_minor_180','rotate_head_and_minor_90','rotate_hex_30','shift_minor_hole','flip_stem_flat','shift_stem_flat_z','shift_bottom_H','wrong_minor_radius','wrong_head_height','wrong_hex_depth','wrong_minor_through','wrong_H_depth','wrong_flat_y','remove_socket'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid()and len(q.Solids())==1,'actual new valid mutant')
   if mode in PROOF['same_volume_mutations']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<1e-5,'actual equal-volume address trap')
    probes=PROOF['same_volume_mutations'][mode]['changed_address_probes']
    for w in probes:need(bool(q.isInside(V(*w['xyz']),1e-8))==w['mutated'],('actual source addressed equal-volume mutant',mode,w))
    same[mode]={'delta_mm3':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_stem_d','wrong_height','missing_stem_length','old_closed_chain','wrong_distance','wrong_R12','wrong_hex_depth','wrong_H_depth','wrong_note','wrong_caption','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','solid_axis','wrong_scale_C','missing_rear_C','missing_hatch_A'):
   f=td/'bad.pdf';render(step,f,mode);
   if mode=='old_closed_chain':need(sha(f)=='a67627a8b08681a0376e3b21520da343c05df456b1c7e0ea4552772ba1d20800','old actual exact replay')
   reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(105,165,110,167)),('masked_cut',(93,353,97,357)),('masked_dimension',(82,225,84,238)),('masked_axis',(129,220,131,230)),('masked_table',(40,453,44,456)),('masked_tangent',(150,333,151,336))]:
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
 report={'status':'pass','designation':'СПУРВ.0408','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger exact center; if [0.08,0.2] mm segment fails coarse quantized center, require exact local 1200dpi center, no expanded radius.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
