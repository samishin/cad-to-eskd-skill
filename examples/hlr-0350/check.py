"""Independent actual sphere/torus and orthogonal open feature addresses; source-only until actual run."""
from pathlib import Path
import math,json,tempfile,io
import cadquery as cq,fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,sha,model,views
from drawing import render,U,F,T,E,A,B
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
REQHASH='6e6f05c316b016f14fa02b961e833b2fc674769e0447e3f4b3c97973c9b6fc9f'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def primitive(R0,x):return x*np.sqrt(R0*R0-x*x)+R0*R0*np.arcsin(x/R0)
def gauss(fn,a,b):
 x,w=np.polynomial.legendre.leggauss(64);t=(a+b)/2+(b-a)*x/2;return float(np.sum(w*fn(t))*(b-a)/2)
def analytic():
 # Independent meridian/planar integrals from analytic parameters, not the CAD generator.
 tor=math.pi*gauss(lambda t:(20-4*np.sin(t))**2*4*np.sin(t),0,math.pi/2)
 cap=math.pi*8**2*(20-8/3);flat=2*(28**2*math.acos(25/28)-25*math.sqrt(159));notch_area=float(primitive(28,5)-10*19);notch=8*notch_area
 # 2*primitive gives disk-chord material length integrated across symmetric slot half-width.
 win_area=float(2*primitive(16,4));win=6*win_area+2*gauss(lambda t:2*primitive(16,4*np.cos(t))*4*np.cos(t),0,math.pi/2)
 vol=math.pi*28**2*16+tor+math.pi*16**2*36+cap-flat-notch-win
 return {'torus_volume_mm3':tor,'sphere_cap_volume_mm3':cap,'phase_flat_removed_mm3':flat,'rectangular_notch_removed_mm3':notch,'capsule_window_removed_mm3':win,'notch_section_area_mm2':math.pi*28**2-notch_area,'window_section_area_mm2':math.pi*16**2-win_area,'analytic_volume_mm3':vol}
def volume(s):
 p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);need(err<1e-8,'adaptive OCC volume convergence');return p.Mass()
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 a=analytic();v=volume(s);need(abs(v-a['analytic_volume_mm3'])<.001,'independent sphere/torus/notch/capsule exact volume')
 box=s.BoundingBox();need(eq((box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax),(0,64,-28,28,-28,28),.0001),'actual axial envelope')
 sp=[];tor=[];cy=[];planes=[]
 for f in s.Faces():
  kind=f.geomType();q=BRepAdaptor_Surface(f.wrapped)
  need(kind in ('SPHERE','TORUS','CYLINDER','PLANE'),'true sphere/torus/cylinders/planes, no tessellated surrogate')
  if kind=='SPHERE':
   z=q.Sphere();sp.append((z.Radius(),z.Location().Coord(),f.Area()))
  elif kind=='TORUS':
   z=q.Torus();tor.append((z.MajorRadius(),z.MinorRadius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area()))
  elif kind=='CYLINDER':
   z=q.Cylinder();b=f.BoundingBox();cy.append((z.Radius(),z.Location().Coord(),z.Axis().Direction().Coord(),b.xmin,b.xmax))
  else:planes.append(f)
 need(len(sp)==1 and abs(sp[0][0]-20)<.0001 and eq(sp[0][1],(44,0,0),.0001) and abs(sp[0][2]-320*math.pi)<.001,'actual spherical face centre/radius/cap area')
 need(len(tor)==1 and eq(tor[0][:2],(20,4),.0001) and eq(tor[0][2],(20,0,0),.0001) and abs(tor[0][3][0])>.999999 and abs(tor[0][4]-8*math.pi*(20*math.pi/2-4))<.001,'actual toroidal surface major/minor radius/axis/area')
 for radius,x0,x1 in ((28,0,16),(16,20,56)):
  need(any(abs(z[0]-radius)<.0001 and abs(z[2][0])>.999999 and math.hypot(*z[1][1:])<.0001 and eq(z[3:],(x0,x1),.0001) for z in cy),'actual turned cylinders by radius and extent')
 for cx in (33,39):
  need(any(abs(z[0]-4)<.0001 and eq(z[1][:2],(cx,0),.0001) and abs(z[2][2])>.999999 for z in cy),'actual window semicircular end with independent Z axis')
 def plane(n,coord,x0,x1,area):
  hits=[]
  for f in planes:
   m=f.normalAt().toTuple();c=f.Center().toTuple();b=f.BoundingBox()
   if eq(m,n,.0001) and abs(sum(x*y for x,y in zip(n,c))-coord)<.0001 and eq((b.xmin,b.xmax),(x0,x1),.0001):hits.append(f)
  need(len(hits)==1 and abs(hits[0].Area()-area)<.001,'actual independent planar feature address and area')
 plane((0,1,0),25,0,2,4*math.sqrt(159));plane((0,1,0),19,3,11,80)
 for sign in (-1,1):plane((0,-sign,0),-4,33,39,12*math.sqrt(240))
 counts=[0,0,0,0,0]
 for x in (56.1,58,60,62,63.8):
  r=math.sqrt(400-(x-44)**2)
  for a0 in np.linspace(0,2*math.pi,16,endpoint=False):
   for off,inside in ((-.04,True),(.04,False)):need(s.isInside(V(x,(r+off)*math.cos(a0),(r+off)*math.sin(a0)),1e-7)==inside,'actual sphere radial material boundary');counts[0]+=1
 for x in (16.15,16.9,17.8,19,19.85):
  r=20-math.sqrt(16-(x-20)**2)
  for a0 in np.linspace(0,2*math.pi,16,endpoint=False):
   for off,inside in ((-.04,True),(.04,False)):need(s.isInside(V(x,(r+off)*math.cos(a0),(r+off)*math.sin(a0)),1e-7)==inside,'actual concave torus radial boundary');counts[1]+=1
 for x in (.1,.8,1.9):
  for z in (-10,-5,0,5,10):need(s.isInside(V(x,24.95,z),1e-7) and not s.isInside(V(x,25.05,z),1e-7),'actual phase-defining flat');counts[2]+=1
 need(s.isInside(V(2.05,25.1,0),1e-7),'actual separate axial flat extent')
 for x in (3.05,5,7,9,10.95):
  for z in (-4.8,-2,0,2,4.8):need(s.isInside(V(x,18.95,z),1e-7) and not s.isInside(V(x,19.05,z),1e-7),'actual blind notch floor');counts[3]+=1
  for z in (-5,5):
   d=math.copysign(.05,z)
   for y in (20,24,26):need(not s.isInside(V(x,y,z-d),1e-7) and s.isInside(V(x,y,z+d),1e-7),'actual notch side width');counts[3]+=1
 for x0,x1 in ((2.95,3.05),(11.05,10.95)):need(s.isInside(V(x0,22,0),1e-7) and not s.isInside(V(x1,22,0),1e-7),'actual notch axial bounds');counts[3]+=1
 for z in (-12,-6,0,6,12):
  for x in (33.1,35,36,38.9):
   for y in (-4,4):
    d=math.copysign(.05,y);need(not s.isInside(V(x,y-d,z),1e-7) and s.isInside(V(x,y+d,z),1e-7),'actual open window straight-side boundary through Z');counts[4]+=1
  for cx,angles in ((33,np.linspace(math.pi/2+.1,3*math.pi/2-.1,9)),(39,np.linspace(-math.pi/2+.1,math.pi/2-.1,9))):
   for th in angles:
    for r,inside in ((3.95,False),(4.05,True)):need(s.isInside(V(cx+r*math.cos(th),r*math.sin(th),z),1e-7)==inside,'actual rounded end and independent through axis');counts[4]+=1
 f,t,e,cut_a,cut_b=views(s);sections=[]
 for q,count,ex in ((cut_a,1,a['notch_section_area_mm2']),(cut_b,2,a['window_section_area_mm2'])):
  loops=closed_loops(q['section']);need(len(loops)==count,'actual section components, disjoint case requires full cut')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(area-ex)<.15,'actual independent section area');sections.append({'material_components':count,'actual_mm2':area,'analytic_mm2':ex})
 return s,(f,t,e,cut_a,cut_b),{**a,'actual_volume_mm3':v,'one_valid_solid':True,'actual_faces':len(s.Faces()),'actual_sphere_faces':len(sp),'actual_torus_faces':len(tor),'actual_cylinder_faces':len(cy),'actual_planar_faces':len(planes),'actual_boundary_probes':counts,'sections':sections}

def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='4:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
  lines=[];arrows=[];bins={};tr=p.get_texttrace()
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]]
     if dr['type']=='s':lines.append((a,b,w))
     pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  for a,b,w in lines:
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10);return any(abs(v-w)<.006 and eq(a,l,.035) and eq(b,r,.035) for dx in (-1,0,1) for dy in (-1,0,1) for l,r,v in bins.get((x+dx,y+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=0):
   x,y=[round(v*U*4) for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<150
  def raster_line(a,b):
   ct=max(1,math.ceil(math.dist(a,b)/.5));need(all(black(plus(a,minus(b,a),(i+.5)/ct)) for i in range(ct)),'actual dense contour raster');return ct
  reader=PdfReader(str(path));writer=PdfWriter(clone_from=reader);wp=writer.pages[0];stream=ContentStream(wp.get_contents(),writer)
  need(all(op in ALLOWED|{b'rg',b'RG',b'f',b'B',b'B*'} for _,op in stream.operations),'unsupported physical text-layer operation')
  stream.operations=[([],b'n') if op in (b'S',b'f*',b'f',b'B',b'B*') else (args,op) for args,op in stream.operations];wp.replace_contents(stream);mem=io.BytesIO();writer.write(mem);td=fitz.open(stream=mem.getvalue(),filetype='pdf');tp=td[0]
  def signature(r):return [(z['font'],z['dir'],z['chars']) for z in r]
  need(tp.rect==p.rect and signature(tp.get_texttrace())==signature(tr),'actual embedded text layer identity')
  def ink(q,value):
   for char in q['chars']:
    if chr(char[0]).isspace():continue
    box=fitz.Rect(char[3]);q0=tp.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);t0=np.frombuffer(q0.samples,dtype=np.uint8).reshape((q0.height,q0.width));f0=im[q0.y:q0.y+q0.height,q0.x:q0.x+q0.width];expected=t0<128;need(expected.sum()>3 and f0.shape==t0.shape and not ((expected)&(f0>=128)).any(),('actual embedded glyph ink missing',value))
  def text(value,x,y,vert=False):
   hits=[]
   for q in tr:
    if ''.join(chr(c[0]) for c in q['chars'])!=value:continue
    loc=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vert else ((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
    if eq(loc,(x,y),.16):hits.append(q)
   need(len(hits)==1,('addressed text',value,x,y));ink(hits[0],value)
  def arrow(t,d,big=False):
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=.85 if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]));raster_line(a,b)
  for a,b,label,x,y,vert in [((90,25),(346,25),'64',218,23.4,False),((90,37),(154,37),'16',122,35.4,False),((46,48),(46,272),'⌀56',44.2,160,True),((365,96),(365,224),'⌀32',363.2,160,True),((90,285),(314,285),'56',202,283.4,False),((206,245),(262,245),'14',234,243.4,False),((90,270),(206,270),'29',148,268.4,False),((278,144),(278,176),'8',276.2,160,True),((90,546),(102,546),'3',96,544.4,False),((102,546),(134,546),'8',118,544.4,False),((147,395),(147,435),'10',145.2,415,True),((520,284),(596,284),'19',558,282.4,False),((740,230),(790,230),'25',765,228.4,False)]:span(a,b);text(label,x,y,vert)
  need(exact((90,60),(90,82),.3) and exact((98,60),(98,82),.3) and exact((78,80),(110,80),.3),'actual short phase-flat dimension extensions');arrow((90,80),(1,0));arrow((98,80),(-1,0));text('2',106,78.4)
  theta=math.radians(35);tip=F((44+20*math.cos(theta),20*math.sin(theta)));el=plus(tip,(-math.cos(theta),math.sin(theta)),35);end=(el[0]-34,el[1]);rad=[(tip,el,end,'Сфера R20')]
  tip=F((20-4/math.sqrt(2),20-4/math.sqrt(2)));el=plus(tip,(math.sqrt(.5),-math.sqrt(.5)),28);end=(el[0]+23,el[1]);rad.append((tip,el,end,'R4'))
  theta=3*math.pi/4;tip=F((33+4*math.cos(theta),4*math.sin(theta)));el=plus(tip,(-math.sqrt(.5),-math.sqrt(.5)),22);end=(el[0]-25,el[1]);rad.append((tip,el,end,'R4*'))
  for tip,el,end,label in rad:need(exact(tip,el,.3) and exact(el,end,.3),'actual distinct meridian/rounded-end radius leader');arrow(tip,minus(tip,el));text(label,(el[0]+end[0])/2,el[1]-1.5)
  for y in (42,278):
   t=(118,y);need(exact((118,y-4),(118,y+4),.8) and exact((131,y),t,.3),'actual section A direction');arrow(t,(-1,0),True);text('А',139,y+2.5)
  for y in (88,232):
   t=(234,y);need(exact((234,y-4),(234,y+4),.8) and exact((221,y),t,.3),'actual full cut B direction');arrow(t,(1,0),True);text('Б',213,y+2.5)
  need(exact((67,160),(82,160),.3),'actual additional rear view arrow line');t=(82,160);pts=[t,(75,161.05),(75,158.95)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),'actual rear view arrow direction');text('В',66,151)
  text('А-А',520,30);text('Б-Б',520,317);hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('В','(2:1)') and abs(q['chars'][0][2][1]/U-84)<.16 and abs((q['bbox'][0]+q['bbox'][2])/2/U-740)<30];need(len(hits)==2,'actual rear view title and scale');[ink(q,''.join(chr(c[0]) for c in q['chars'])) for q in hits]
  texts=[''.join(chr(c[0]) for c in q['chars']) for q in tr];need('   Открытая выборка направлена к +Y.' in texts and '2. Сквозное окно ориентировано по Z;' in texts,'explicit orthogonal physical feature phase')
  f,t,e,a,b=gs;cols=[(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(E,e['sharp']+e['silhouette']),(A,a['section']),(B,b['full']['sharp']+b['full']['silhouette'])];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/section contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  # Physical scale measured from actual thick-contour extents and actual BRep projection.
  scale_measurements=[]
  for name,box,view,ratio in [('main',(88,46,348,274),f['sharp']+f['silhouette'],4),('top',(88,301,348,529),t['sharp']+t['silhouette'],4),('rear',(682,97,798,213),e['sharp']+e['silhouette'],2),('notch_section',(406,41,634,269),a['section'],4),('window_full_cut',(454,339,586,471),b['full']['sharp']+b['full']['silhouette'],4)]:
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
  hatch=[];rear=[]
  for i,q in enumerate((a,b)):
   fn=(A,B)[i];segments=[(a,b) for ln in q['section'] for a,b in zip(ln,ln[1:])];sa=np.array([a for a,b in segments]);sv=np.array([b for a,b in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   if i:
    for ln in q['full']['sharp']+q['full']['silhouette']:
     for a0,b0 in zip(ln,ln[1:]):
      for k in (.25,.5,.75):
       xy=plus(a0,minus(b0,a0),k)
       if nearest(xy)>.4:rear.append(fn(xy))
    need(len(rear)>4 and all(black(x,1) for x in rear),'actual rear-only geometry in disjoint material full cut')
   nn=[0,0];ink0=[0,0];cy=(155,405)[i];rr=(28,16)[i]
   for x0 in np.arange(-rr+.5,rr,1.5):
    for y0 in np.arange(-rr+.5,rr,1.5):
     X,Y=fn((x0,y0));Y=round((X+Y)/4)*4-X;y0=(cy-Y)/4
     if nearest((x0,y0))<.4 or math.hypot(x0,y0)>rr-.4:continue
     j=int(s.isInside(V((7,36)[i],x0,(-1 if i else 1)*y0),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,'physical hatch material/void');hatch.append({'counts':nn,'ratios':ratio})
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':len(rear),'hatch':hatch,'scope':'selected dimensions, true sphere/torus projection and true section/full cut','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def main():
 step=ROOT/'SPURV-0350.step';pdf=ROOT/'SPURV-0350.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  # Candidate opaque masks to be confirmed after actual drawing generation.
  for m,box in [('mask_flange_contour',(99,47.4,101,48.6)),('mask_sphere_text_partial',(278,128,290,135)),('mask_open_window_side',(228,143.5,230,144.5))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['flange_d','torus_radius','sphere_radius','sphere_center','torus_chord','sphere_cone','phase_flat_depth','phase_flat_length','missing_phase_flat','notch_station','notch_length','notch_width','notch_floor','notch_mirror','notch_quarter_turn','missing_notch','window_radius','window_station','window_blind','window_square_ends','window_quarter_turn','window_axis_45','missing_window']:
   f=t/(m+'.step');model(f,m)
   if m in ('notch_mirror','notch_quarter_turn','window_quarter_turn','window_axis_45'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume address mutant must preserve actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['swap_sections','removed_B','missing_hatch','wrong_caption','wrong_view_scale','reverse_A','reverse_B','wrong_length','wrong_flange_length','wrong_flange_d','wrong_stem_d','wrong_sphere_station','wrong_sphere_radius','wrong_torus_radius','wrong_window_length','wrong_window_station','wrong_window_width','wrong_window_radius','wrong_notch_station','wrong_notch_length','wrong_notch_width','wrong_notch_floor','wrong_phase_floor','wrong_phase_length','wrong_axis_note','thin_old','wrong_rear_geometry_scale']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  f=t/'old_axis_overlap.pdf';render(step,f,'old_axis_overlap');negative.append(reject(lambda:check_pdf(f,s,g,True),'old_axis_overlap'))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'equal_volume_address_negatives':equal,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
