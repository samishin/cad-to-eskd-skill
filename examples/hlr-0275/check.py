from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from section_geometry import closed_loops
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='787b9d122cf860f81e780837669ec636a51f42c9d14f2b82f1991d86c3ad697f'
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def material(x,y,z):
 if abs(x)>=55 or abs(y)>=40:return False
 holes=math.hypot(x+43,y+31)<2.5 or math.hypot(x-44,y-31)<3.5
 if holes:return False
 if not(abs(x)<19 and abs(y)<25):return 0<z<2
 if abs(y)>=8:return False
 if z>5:return 14<math.hypot(x,z-5)<16
 if 0<z<5 and 14<abs(x)<19:return 3<math.hypot(abs(x)-19,z-5)<5
 return False
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH,'authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==22,'one solid 22 faces')
 volume=(110*80-38*50-math.pi*(2.5**2+3.5**2))*2+16*(math.pi/2*(16**2-14**2)+math.pi/2*(5**2-3**2))
 props=GProp_GProps();er=BRepGProp.VolumePropertiesGK_s(s.wrapped,props,1e-10,True,False,False,False,False);need(abs(volume-props.Mass())<2e-6 and er<1e-7,'analytic independent material volume')
 cylinders=[];planes=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cylinders.append((c.Radius(),*c.Location().Coord(),*c.Axis().Direction().Coord(),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  else:
   need(f.geomType()=='PLANE','actual analytic faces');planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
 exp=[(2.5,-43,-31,-1,0,0,1,-45.5,-40.5,-33.5,-28.5,0,2),(3.5,44,31,-1,0,0,1,40.5,47.5,27.5,34.5,0,2)]
 for r,xc,zlo,xlo,xhi in ((3,-19,2,-19,-16),(3,19,2,16,19),(5,-19,0,-19,-14),(5,19,0,14,19),(14,0,5,-14,14),(16,0,5,-16,16)):
  exp.append((r,xc,-8,5,0,-1,0,xlo,xhi,-8,8,zlo,r+5 if xc==0 else 5))
 need(len(cylinders)==8 and all(any(eq(a,b) for a in cylinders) for b in exp),'eight analytic true cylinder addresses')
 pp=[(-55,-55,-40,40,0,2),(55,55,-40,40,0,2),(-55,55,-40,-40,0,2),(-55,55,40,40,0,2),(-55,55,-40,40,0,0),(-55,55,-40,40,2,2),(-19,19,-25,-25,0,2),(-19,19,25,25,0,2),(-19,-19,-25,-8,0,2),(19,19,-25,-8,0,2),(-19,-19,8,25,0,2),(19,19,8,25,0,2),(-19,19,-8,-8,0,21),(-19,19,8,8,0,21)]
 need(len(planes)==14 and all(any(eq(a,b) for a in planes) for b in pp),'actual planar window wall and bridge side addresses')
 # Exact tangent seam locations and analytically collinear normals based on actual cylinder axes/centers.
 seams=[]
 for e in s.Edges():
  if e.geomType()!='LINE':continue
  p,q=e.startPoint(),e.endPoint()
  if abs(abs(q.y-p.y)-16)<1e-6 and abs(p.x-q.x)<1e-6 and abs(p.z-q.z)<1e-6:seams.append((p.x,p.z,min(p.y,q.y),max(p.y,q.y)))
 ex=[(x,z,-8,8) for x,z in [(-19,0),(-19,2),(19,0),(19,2),(-16,5),(-14,5),(16,5),(14,5)]]
 need(len(seams)==8 and all(any(eq(a,b) for a in seams) for b in ex),'8 true tangent seam endpoints')
 tangent=[]
 for x,z,_,_ in seams:
  normals=[]
  for c in cylinders:
   r,xc,yc,zc,dx,dy,dz,*bb=c
   if abs(dy)>.999 and abs(math.hypot(x-xc,z-zc)-r)<1e-6:normals.append(((x-xc)/r,(z-zc)/r))
  if abs(abs(x)-19)<1e-6:normals.append((0,1))
  need(len(normals)==2 and abs(sum(a*b for a,b in zip(*normals)))>1-1e-8,'analytic tangent continuity normals');tangent.append((x,z))
 probes=[]
 for x in (-54.8,-45.7,-43,-40.2,-19.2,-18.8,-16.2,-15.8,-14.2,-13.8,-8,0,8,13.8,14.2,15.8,16.2,18.8,19.2,40.2,44,47.8,54.8):
  for y in (-39.8,-34.7,-31,-28.3,-25.2,-24.8,-8.2,-7.8,0,7.8,8.2,24.8,25.2,27.3,31,34.7,39.8):
   for z in (-.2,.2,1,1.8,2.2,4.8,5.2,8,12,16,18.8,19.2,20.8,21.2):
    if min(abs(math.hypot(x-xc,z-5)-r) for xc,r in ((0,14),(0,16),(-19,3),(-19,5),(19,3),(19,5)))<1e-5:continue
    if min(abs(math.hypot(x-a,y-b)-r) for a,b,r in ((-43,-31,2.5),(44,31,3.5)))<1e-5:continue
    probes.append((x,y,z))
 need(all(s.isInside(V(*q),1e-6)==material(*q) for q in probes),'actual address material and void')
 normal=[]
 for xc,amin,amax,ri in ((0,0,180,14),(-19,-90,0,3),(19,180,270,3)):
  for a in np.linspace(amin+.8,amax-.8,21):
   for y in (-7.8,-4,0,4,7.8):
    for delta,expected in ((-.2,False),(.2,True),(1,True),(1.8,True),(2.2,False)):
     q=(xc+(ri+delta)*math.cos(math.radians(a)),y,5+(ri+delta)*math.sin(math.radians(a)))
     # Near tangent endpoints, a probe may enter adjacent surface/material around the joint; exclude these via independent spatial classifier.
     if material(*q)!=expected:continue
     need(s.isInside(V(*q),1e-6)==expected,'actual normal thickness along curved surface');normal.append(q)
 for x,y in ((-35,0),(35,0),(0,-35),(0,35),(-30,-20),(30,20)):
  for z,expected in ((-.2,False),(.2,True),(1,True),(1.8,True),(2.2,False)):
   need(s.isInside(V(x,y,z),1e-6)==expected,'actual flat normal thickness');normal.append((x,y,z))
 # Real continuous material from left flat into bridge and to right flat, including tangent transition.
 links=[]
 for y in (-7.8,0,7.8):
  links += [(x,y,1) for x in np.linspace(-48,-19,29)]+[(x,y,1) for x in np.linspace(19,48,29)]
  for xc,amin,amax,r in ((-19,-90,0,4),(0,0,180,15),(19,180,270,4)):
   links += [(xc+r*math.cos(math.radians(a)),y,5+r*math.sin(math.radians(a))) for a in np.linspace(amin,amax,41)]
 need(all(s.isInside(V(*q),1e-6) for q in links),'continuous material across both true bridges')
 voids=[(x,y,z) for x in (-18.8,-10,0,10,18.8) for y in (-24.8,-17,-8.2,8.2,17,24.8) for z in (.2,1,1.8,5,12,20)]
 need(all(not s.isInside(V(*q),1e-6) for q in voids),'both actual plan windows through panel')
 under=[(x,y,z) for x in (-8,0,8) for y in np.linspace(-24,24,49) for z in (4,8)]
 need(all(not s.isInside(V(*q),1e-6) for q in under),'the voids are connected below raised bridge, not separate sealed cavities')
 return s,{'faces':22,'analytic_volume_mm3':volume,'adaptive_imported_volume_mm3':props.Mass(),'actual_cylinder_addresses':8,'actual_planar_addresses':14,'actual_tangent_seams':len(tangent),'normal_thickness_mm':2,'normal_thickness_witnesses':len(normal),'addressed_material_void_probes':len(probes),'continuous_material_bridge_witnesses':len(links),'two_window_void_witnesses':len(voids),'common_under_bridge_void_witnesses':len(under)}
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0275',name='Панель с полукруглой перемычкой',scale='2:1',material='',revision='01',blank_organization=True)
 aux=check_aux(p,'СПУРВ.0275');lines=[];arrows=[];curves=[]
 for dr in p.get_drawings():
  width=(dr.get('width') or 0)/U;pts=[]
  for it in dr['items']:
   if it[0]=='l':
    a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
  if dr['type']=='f' and pts:arrows.append(pts)
  if any(it[0]=='c' for it in dr['items']):curves.append((tuple(x/U for x in dr['rect']),width,len([it for it in dr['items'] if it[0]=='c'])))
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 def arr(t,d,big=False):
  need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<(-4.9 if big else -1) for q in pts) for pts in arrows),('arrow direction',t,d))
 def leader(t,e,end):
  need(exact(t,e,.30) and exact(e,end,.30),'leader anchor');m=math.dist(t,e);arr(t,((t[0]-e[0])/m,(t[1]-e[1])/m))
 pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=2):
  x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 F=lambda q:(210+2*q[0],125-2*q[1]);P=lambda q:(210+2*q[0],285-2*q[1]);A=lambda q:(560+2*q[0],125-2*q[1]);B=lambda q:(560+2*q[0],285-2*q[1]);C=lambda q:(745+5*(q[0]+19),185-5*(q[1]-5))
 f,g,a,b=gs;counts=[]
 for fn,rows in ((F,f['sharp']+f['silhouette']),(P,g['sharp']+g['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['full']['sharp']+b['full']['silhouette']),(C,a['section'])):
  n=0
  for row in rows:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);mid=((q[0]+r[0])/2,(q[1]+r[1])/2)
    if fn is C and math.dist(mid,(745,185))>44:continue
    need(exact(q,r,.6),('native CAD contour',q,r));need(black(mid),('visible native contour',q,r));n+=1
  counts.append(n)
 # Three physically separate section islands in B-B trigger §7.10; confirm actual rear-only full cut.
 sections=[]
 for gg,expected,c in ((a,144+38*math.pi,1),(b,92,3)):
  loops=closed_loops(gg['section']);need(len(loops)==c,'actual section components')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(poly,poly[1:])))/2 for poly in loops)
  need(abs(area-expected)<.04,('true independent cross-section area',area,expected));sections.append({'material_islands':len(loops),'area_mm2':area,'expected_mm2':expected,'shown_as':'full_cut'})
 # B-B actual geometry behind section shows vertical sides continuing to base: these are not in the removed intersection.
 behind=[]
 for row in b['full']['sharp']+b['full']['silhouette']:
  for x,y in zip(row,row[1:]):
   if math.dist(x,y)<1e-8:continue
   q,r=B(x),B(y);mid=((q[0]+r[0])/2,(q[1]+r[1])/2)
   if (abs(mid[0]-544)<.02 or abs(mid[0]-576)<.02) and 250<mid[1]<281:
    need(exact(q,r,.6) and black(mid),'actual rear-only geometry §7.10');behind.append((q,r))
 need(len(behind)>=2,'full B cut, not only isolated material islands')
 # Section direction and physical defined marks.
 for xx in (86,334):
  need(exact((xx-5,285),(xx+5,285),.8) and exact((xx,298),(xx,285),.30),'actual A section marks');arr((xx,285),(0,-1),True)
 for yy in (193,377):
  need(exact((210,yy-5),(210,yy+5),.8) and exact((223,yy),(210,yy),.30),'actual B section marks');arr((210,yy),(-1,0),True)
 spans=[((100,61),(320,61)),((42,205),(42,365)),((350,83),(350,125)),((377,235),(377,269)),((377,269),(377,301)),((377,301),(377,335)),((377,335),(377,365)),((172,397),(248,397)),((100,386),(124,386)),((298,183),(320,183)),((80,347),(80,365)),((346,205),(346,223))]
 for q,r in spans:
  need(exact(q,r,.30),'dimension span');m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
 for q,r in [((100,121),(100,59)),((320,121),(320,59)),((100,205),(40,205)),((100,365),(40,365)),((210,83),(352,83)),((320,125),(352,125)),((248,235),(379,235)),((248,269),(379,269)),((248,301),(379,301)),((248,335),(379,335)),((320,365),(379,365)),((172,335),(172,399)),((248,335),(248,399)),((100,365),(100,388)),((124,347),(124,388)),((298,223),(298,181)),((320,205),(320,181)),((124,347),(78,347)),((100,365),(78,365)),((320,205),(348,205)),((298,223),(348,223)),((450,121),(417,121)),((450,125),(417,125)),((419,110),(419,146))]:need(exact(q,r,.30),('actual extension origins',q,r))
 arr((419,121),(0,1));arr((419,125),(0,-1))
 traces=p.get_texttrace()
 def traced(tx,xy,baseline=False):
  hits=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
  need(len(hits)==1,('addressed text',tx,xy))
  x0,y0,x1,y1=[round(v*5) for v in hits[0]['bbox']];need(int((im[y0:y1+1,x0:x1+1]<90).sum())>12,('visible glyph ink',tx,xy));return hits[0]
 targets=[('А',(72,281.197)),('А',(348,281.197)),('Б',(229,193.197)),('Б',(229,377.197)),('А-А',(560,63.197)),('Б-Б',(560,223.197)),('110±0,2',(210,58.499)),('80±0,2',(39.298,285)),('21*',(347.298,104)),('17±0,2',(374.298,252)),('16±0,2',(374.298,285)),('17±0,2',(374.298,318)),('15±0,2',(374.298,350)),('38*',(210,394.499)),('12±0,2',(112,383.499)),('11±0,2',(309,180.499)),('9±0,2',(77.298,356)),('9±0,2',(343.298,214)),('⌀5±0,1',(163.5,373.599)),('⌀7±0,1',(355,191.599)),('R14±0,2',(518,136.599)),('2±0,1',(415.898,138)),('В',(465,75.197)),('В (5:1)',(745,124.197)),('2×R5±0,2',(680,137.599))]
 for tx,xy in targets:traced(tx,xy)
 def rad(c,r,a):return (c[0]+r*math.cos(math.radians(a)),c[1]+r*math.sin(math.radians(a)))
 for t0,e0,end in [((124-5/math.sqrt(2),347+5/math.sqrt(2)),(145,376),(182,376)),((298+7/math.sqrt(2),223-7/math.sqrt(2)),(337,194),(373,194)),(A(rad((0,5),14,45)),(536,139),(500,139)),(C(rad((-19,5),5,-45)),(700,140),(660,140))]:leader(t0,e0,end)
 need(any(eq(bb,(504,97,540,133),.03) and abs(w-.30)<.004 and n==4 for bb,w,n in curves),'thin source detail circle')
 need(any(eq(bb,(700,140,790,230),.03) and abs(w-.30)<.004 and n==4 for bb,w,n in curves),'thin detail boundary and scale')
 source=(522,115);dl=(source[0]-18/math.sqrt(2),source[1]-18/math.sqrt(2))
 need(exact(dl,(480,80),.30) and exact((480,80),(450,80),.30),'detail source shelf')
 for q in ((690,200),(690,210),(685,210),(796,200)):
  need(not black(q,1),'detail clip outside source boundary')
 for tip,el,val in [(A((-40,2)),(438,93),'3,2'),(A(rad((0,5),14,25)),(570,146),'3,2'),(B((25,1)),(590,319),'6,3'),((298-7/math.sqrt(2),223+7/math.sqrt(2)),(297,256),'6,3')]:
  need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el;traced('Ra '+val,(x+5,y-2.7),True)
  for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'physical Ra mark')
 # Physical hatch lattice clipped to actual material, including full cuts and enlarged detail.
 hc={};vc={}
 for fn,sc,axis,origin in ((A,2,1,(560,125)),(B,2,0,(560,285)),(C,5,1,(840,210))):
  name='A' if fn is A else ('B' if fn is B else 'detail');hh=vv=0
  # Candidate section locations correspond to real local geometry, not sampled PDF line metadata.
  pts=[]
  if fn is B:pts=[(y,z) for y in range(-38,39,2) for z in (1,9,10,20)]
  else:
   pts=[(x,z) for x in range(-53,54,2) for z in (1,3,7,10,13,16,18,20)]
   if fn is C:pts=[(x/2,z/2) for x in range(-55,-17) for z in range(1,21)]
  for x,z in pts:
   xx,yy=fn((x,z));yy=4*round((xx+yy)/4)-xx
   if fn is C and math.dist((xx,yy),(745,185))>42:continue
   if fn is C:zz=(210-yy)/5
   else:zz=(origin[1]-yy)/2
   xyz=(x,0,zz) if axis==1 else (0,x,zz)
   vals=[material(xyz[0]+(dx if axis==1 else 0),xyz[1]+(dx if axis==0 else 0),xyz[2]+dz) for dx,dz in ((0,0),(.23,0),(-.23,0),(0,.23),(0,-.23))]
   if all(vals):need(black((xx,yy)),('material hatch',name,xx,yy));hh+=1
  # Curated void centers, avoiding projection edges and dimension/roughness leaders.
  void_p=[(-5,10),(-6,7),(-4,13),(7,14)] if fn is A else ([(-17,9),(17,9),(-17,16),(17,16),(0,10)] if fn is B else [(-19,4),(-21,4),(-20,7),(-15,1)])
  for x,z in void_p:
   xx,yy=fn((x,z));yy=4*round((xx+yy)/4)-xx
   zz=(210-yy)/5 if fn is C else (origin[1]-yy)/2
   xyz=(x,0,zz) if axis==1 else (0,x,zz)
   if not material(*xyz) and (fn is not C or math.dist((xx,yy),(745,185))<40):need(not black((xx,yy),1),('void hatch stop',name,xx,yy));vv+=1
  need(hh>8 and vv>0,('actual hatch/void coverage',name,hh,vv));hc[name]=hh;vc[name]=vv
 notes=['1. Толщина задана по нормали на всех','   участках листа.','2. Окна и перемычка симметричны','   относительно плоскости Б-Б.','3. Ra 6,3 — кромки двух окон и стенки','   обоих отверстий; прочие не указанные','   поверхности не нормированы.','4. * Размеры для справок.','5. Материал, технология и развёртка','   не заданы. Учебный лист. Не для производства.']
 for i,tx in enumerate(notes):
  r=traced(tx,(652,444+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
 return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'sections':sections,'full_B_rear_geometry_witnesses':len(behind),'dimension_and_view_text_count':len(targets),'hatch_witnesses':hc,'void_witnesses':vc,'addressed_Ra':4,'auxiliary':aux}
def main():
 from glyph_audit import review_layer_pair
 step=ROOT/'SPURV-0275.step';pdf=ROOT/'SPURV-0275.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
 glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
 if '--light' in sys.argv:print(m,p,glyph);return
 ms=['length','width','thickness','arch_radius','foot_radius','arch_x','bridge_width','bridge_shift','window_low','window_high','bridge_gap','bridge_missing','window_filled','hole1_missing','hole1_d','hole1_x','hole1_y','hole2_missing','hole2_d','hole2_x','hole2_y','extra_hole']
 pm=['thin_old','missing_hatch','removed_B','reverse_section','wrong_length','wrong_width','wrong_rise','wrong_bridge_width','wrong_window_width','wrong_window_ref','wrong_hole1_x','wrong_hole2_x','wrong_hole1_y','wrong_hole2_y','wrong_hole1_d','wrong_hole2_d','wrong_arch_r','wrong_t','wrong_detail_label','wrong_detail_scale_text','wrong_detail_scale','missing_detail_hatch','missing_detail_source','wrong_foot_r','wrong_flat_ra','wrong_arch_ra','wrong_window_ra','wrong_hole_ra','wrong_tt']
 neg={}
 with tempfile.TemporaryDirectory() as tmp:
  from pathlib import Path
  tmp=Path(tmp)
  for mode in ms:
   f=tmp/'bad.step';make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode in pm:
   f=tmp/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,solid,gs)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390)),('masked_rear_B',(542,260,546,274)),('masked_detail',(748,204,757,212)),('masked_hole_d',(345,187,365,194))]:
   f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,solid,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
 report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()
