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
from drawing import render,U,F,T,A,B,C
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
REQHASH='f666ea65f24701fb58e891bc259b28ee2769ad03f032b20705acf0eed4763a7b'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def volume(s):
 p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);need(err<1e-8,'adaptive OCC volume convergence');return p.Mass()
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 v=volume(s);expected=568520-11830*math.pi/3;need(abs(v-expected)<.001,'independent exact material volume')
 b=s.BoundingBox();need(eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,146,0,96,0,42),.0001),'actual envelope')
 cyl=[];planes=[]
 for f in s.Faces():
  q=BRepAdaptor_Surface(f.wrapped);kind=f.geomType();need(kind in ('CYLINDER','PLANE'),'true analytic cylindrical and plane faces only')
  if kind=='CYLINDER':z=q.Cylinder();cyl.append((z.Radius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area()))
  else:planes.append(f)
 need(len(cyl)==3,'two sector cylinders and actual semicircle cylinder')
 for r,xy,area in ((12,(31,35),12*math.radians(120)*13),(25,(31,35),25*math.radians(120)*13),(13,(109,68),math.pi*13*22)):
  # D circular wall area is integrated mean depth by symmetry.
  need(sum(abs(q[0]-r)<.0001 and eq(q[1][:2],xy,.0001) and abs(q[2][2])>.999999 and abs(q[3]-area)<.002 for q in cyl)==1,'actual cylinder radius/center/area and axis')
 area1=481*math.pi/3;area2=(780+169*math.pi/2)/math.cos(math.radians(15));slope=math.tan(math.radians(15));sn=math.sin(math.radians(15));cs=math.cos(math.radians(15))
 def plane(n,c,area,bb):
  hit=[]
  for f in planes:
   m=f.normalAt().toTuple();p=f.Center().toTuple();b=f.BoundingBox()
   if eq(m,n,.0001) and abs(sum(x*y for x,y in zip(n,p))-c)<.0001 and abs(f.Area()-area)<.002 and eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bb,.0002):hit.append(f)
  need(len(hit)==1,'actual separately bounded floor plane normal/area/address');return {'normal':n,'area_mm2':hit[0].Area(),'bounds':bb}
 floors=[plane((0,0,1),29,area1,(18.5,56,35,60,29,29)),plane((0,-sn,cs),-sn*68+cs*20,area2,(79,122,55,81,20-13*slope,20+13*slope)),plane((0,0,1),31,272,(92,108,0,17,31,31))]
 # Complement actual BRep, not design tool list; three separate cut cavities and exact disjoint volume/positions.
 void=cq.Solid.makeBox(146,96,42).cut(s).clean();sol=void.Solids();need(len(sol)==3 and all(q.isValid() for q in sol),'actual separate cavity connectivity')
 vv=sorted([(q.Center().x,volume(q)) for q in sol]);vols=[area1*13,(780+169*math.pi/2)*22,16*17*11];need(all(abs(a-b)<.001 for a,b in zip([q[1] for q in vv],vols)),'actual independent removed volumes')
 probes=[]
 def pair(a,b):probes.append((a,True));probes.append((b,False))
 for th in (2,15,35,60,90,110,118):
  rad=math.radians(th);p=lambda r,z:(31+r*math.cos(rad),35+r*math.sin(rad),z)
  for rr in (12.2,15,19,24.8):pair(p(rr,28.96),p(rr,29.04))
  pair(p(11.95,35),p(12.05,35));pair(p(25.05,35),p(24.95,35))
 for th in (0,120):
  for rr in (12.5,18,24.5):
   def q(a):a=math.radians(a);return (31+rr*math.cos(a),35+rr*math.sin(a),35)
   pair(q(th-.2 if th==0 else th+.2),q(th+.2 if th==0 else th-.2))
 for y in (55.2,57,61,65,68,71,75,79,80.8):
  z=20+(y-68)*slope
  for x in (79.2,85,95,108.8,109+math.sqrt(169-(y-68)**2)*.75):pair((x,y,z-.04),(x,y,z+.04))
 for a0 in np.linspace(-math.pi/2+.1,math.pi/2-.1,15):
  for z in (30,38):pair((109+13.05*math.cos(a0),68+13.05*math.sin(a0),z),(109+12.95*math.cos(a0),68+12.95*math.sin(a0),z))
 for x in (92.2,95,100,105,107.8):
  for y in (.2,4,8,12,16.8):pair((x,y,30.96),(x,y,31.04))
 for y in (.1,8,16.9):pair((91.95,y,35),(92.05,y,35));pair((108.05,y,35),(107.95,y,35))
 for x in (92.2,100,107.8):pair((x,17.05,35),(x,16.95,35))
 for p,w in probes:need(s.isInside(V(*p),1e-7)==w,('actual independently addressed boundary',p,w))
 f,t,a,b,c=views(s);sections=[]
 for q,ex in zip((a,b,c),(96*42-13*13,96*42-17*11-26*22,146*42-43*22)):
  loops=closed_loops(q['section']);need(len(loops)==1,'each section material connected')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(area-ex)<.02,('actual independently expected section area',area,ex));sections.append({'material_components':1,'actual_mm2':area,'analytic_mm2':ex})
 return s,(f,t,a,b,c),{'actual_volume_mm3':v,'analytic_volume_mm3':expected,'actual_faces':len(s.Faces()),'actual_cylinders':len(cyl),'actual_plane_faces':len(planes),'actual_floor_addresses':floors,'actual_disjoint_voids':len(sol),'actual_void_volumes_by_x':vv,'actual_boundary_probes':len(probes),'sections':sections}
def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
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
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=5.5*math.tan(math.radians(9)) if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]));raster_line(a,b)
  rows=[((90,24),(382,24),'146',236,22.4,False),((67,60),(67,144),'42',65.2,102,True),((39,190),(39,382),'96',37.2,286,True),((90,408),(152,408),'31±0,1',121,406.4,False),((58,312),(58,382),'35±0,1',56.2,347,True),((90,430),(248,430),'79±0,1',169,428.4,False),((90,448),(308,448),'109±0,1',199,446.4,False),((412,246),(412,382),'68±0,1',410.2,314,True),((90,466),(274,466),'92±0,1',182,464.4,False),((274,466),(306,466),'16',290,464.4,False),((330,348),(330,382),'17',328.2,365,True),((643,87),(643,145),'29±0,1',641.2,116,True),((749,425),(749,465),'20±0,1',747.2,445,True),((827,216),(827,340),'31±0,1',825.2,278,True)]
  for a,b,label,x,y,vert in rows:span(a,b);text(label,x,y,vert)
  # Physical dimension extension/address pairs (not just strings or arrow endpoints).
  for aa,bb in [((90,60),(90,22)),((382,60),(382,22)),((90,60),(65,60)),((90,144),(65,144)),((90,190),(37,190)),((90,382),(37,382)),((152,312),(152,410)),((152,312),(56,312)),((248,246),(248,432)),((308,246),(308,450)),((308,246),(414,246)),((274,382),(274,468)),((306,382),(306,468)),((306,348),(332,348)),((542,87),(645,87)),((635,425),(751,425)),((603,216),(829,216))]:need(exact(aa,bb,.30),('actual dimensional extension',aa,bb))
  def radial(theta,r,c,dist,shelf,label):
   t=math.radians(theta);tip=T((c[0]+r*math.cos(t),c[1]+r*math.sin(t)));d=(math.cos(t),-math.sin(t));el=plus(tip,d,dist);end=(el[0]+shelf,el[1]);need(exact(tip,el,.30) and exact(el,end,.30),'actual radius arrow leader');arrow(tip,minus(tip,el));raster_line(tip,el);raster_line(el,end);text(label,(el[0]+end[0])/2,el[1]-1.5)
  radial(30,12,(31,35),-48,-27,'R12±0,1');radial(105,25,(31,35),23,-26,'R25±0,1');radial(40,13,(109,68),29,25,'R13±0,1')
  def angle(center,r,start,stop,label,tx,ty):
   pt=lambda a:(center[0]+r*math.cos(math.radians(a)),center[1]-r*math.sin(math.radians(a)));pts=[pt(start+(stop-start)*i/80) for i in range(81)]
   for a,b in zip(pts,pts[1:]):need(exact(a,b,.30),'actual circular angular dimension');raster_line(a,b)
   for a,d in ((start,-1),(stop,1)):
    th=math.radians(a);arrow(pt(a),(d*(-math.sin(th)),d*(-math.cos(th))))
   text(label,tx,ty)
  angle((152,312),65,0,120,"120°±30'",189,249);high=(496,340-4*(20+13*math.tan(math.radians(15))));angle(high,65,-15,0,"15°±30'",555,high[1]-3)
  # Actual specific cut arrow geometry convention; independent declarations, not renderer events.
  from cut_arrow_gate import inspect
  marks=[((152,184.5),(-1,0),-1,'А',(168,187)),((152,389.5),(-1,0),1,'А',(168,392)),((284,184.5),(1,0),1,'Б',(268,187)),((284,389.5),(1,0),-1,'Б',(268,392)),((79.5,246),(0,-1),1,'В',(70.5,263)),((392.5,246),(0,-1),-1,'В',(401.5,263))];cut_gate=[]
  for i,(t0,d,near0,label,loc) in enumerate(marks):
   a0,keys=inspect(p,{'id':str(i),'role':'cut','tip_mm':list(t0),'direction':list(d),'near_tick_end_sign':near0,'tick_width_mm':.8,'shaft_width_mm':.3});need(not a0['issues'],('actual addressed role cut arrow',a0['issues']));text(label,*loc);cut_gate.append(a0)
  text('А-А',531,24);text('В-В',581,365)
  hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('Б-Б','(4:1)') and abs(q['chars'][0][2][1]/U-156)<.16 and abs((q['bbox'][0]+q['bbox'][2])/2/U-628)<30];need(len(hits)==2,'actual B enlarged full-cut title and scale');[ink(q,''.join(chr(c[0]) for c in q['chars'])) for q in hits]
  # Physical two basic method roughness signs, independent surface coordinates and shelf geometry.
  rough_specs=[((542,87),(542,37),577,(546,37),575,'Ra 3,2'),((520,340-4*(20+7*math.tan(math.radians(15)))),(520,158),555,(524,158),553,'Ra 1,6')];rough_out=[]
  for t0,b0,right,c0,end,label in rough_specs:
   short=(c0[0]-3.5/math.sqrt(3),c0[1]-3.5);long=(c0[0]+8.75/math.sqrt(3),c0[1]-8.75);strokes=[(b0,(right,b0[1])),(b0,t0),(short,c0),(c0,long),(long,(end,long[1]))]
   for u,v in strokes:need(exact(u,v,.30),'actual distinct lower/upper roughness shelves and V');raster_line(u,v)
   arrow(t0,minus(t0,b0));origin=(long[0]+1,long[1]+4.2);hh=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),origin,.065)];need(len(hh)==1 and hh[0]['bbox'][2]/U<end-.1,'actual addressed Ra and free shelf');ink(hh[0],label)
   rough_out.append({'surface_contact_mm':t0,'text':label,'lower_shelf_y':b0[1],'upper_shelf_y':long[1],'method':'basic_noninferred','physical_raster_and_vector':True})
  txt=[''.join(chr(c[0]) for c in q['chars']) for q in tr];need('1. Неуказанные линейные отклонения ±0,2.' in txt and '   длинной стороне плиты, вправо.' in txt,'explicit authorial remaining linear and sector direction values')
  f,t,a,b,c=gs;cols=[(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['full']['sharp']+b['full']['silhouette']),(C,c['full']['sharp']+c['full']['silhouette'])];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/full-cut contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  scale_measurements=[]
  for name,box,view,ratio in [('main',(88,58,384,146),cols[0][1],2),('top',(88,188,384,384),cols[1][1],2),('A',(433,59,629,147),cols[2][1],2),('B',(434,170,822,342),cols[3][1],4),('C',(433,379,729,467),cols[4][1],2)]:
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
  hatch=[];rear_points=[]
  for i,q in enumerate((a,b,c)):
   fn=(A,B,C)[i];segments=[(u,v) for ln in q['section'] for u,v in zip(ln,ln[1:])];sa=np.array([u for u,v in segments]);sv=np.array([v for u,v in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   rr=[]
   for ln in q['full']['sharp']+q['full']['silhouette']:
    for aa,bb in zip(ln,ln[1:]):
     for k in (.25,.5,.75):
      xy=plus(aa,minus(bb,aa),k)
      if nearest(xy)>.4:rr.append(fn(xy))
   need(all(black(x,1) for x in rr),'actual rear-only geometry full-cut');rear_points.append(len(rr))
   nn=[0,0];ink0=[0,0];xlo,xhi=((0,96),(-96,0),(0,146))[i];cy=(145,340,465)[i];sc=(2,4,2)[i]
   for x0 in np.arange(xlo+.5,xhi,1.5):
    for y0 in np.arange(.5,42,1.5):
     X,Y=fn((x0,y0));Y=round((X+Y)/4)*4-X;y0=(cy-Y)/sc
     if nearest((x0,y0))<.4 or not (.4<y0<41.6):continue
     xyz=((31,x0,y0),(97,-x0,y0),(x0,68,y0))[i];j=int(s.isInside(V(*xyz),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,('physical hatch material/void',i,nn,ratio));hatch.append({'counts':nn,'ratios':ratio})
  need(sum(rear_points)>4,'full cut real rear geometry');td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear_points,'hatch':hatch,'scope':'selected dimensions/extensions, full cuts, roughness and selected cut-arrow style','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements,'cut_arrow_roles':cut_gate,'roughness_addresses':rough_out}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def main():
 step=ROOT/'SPURV-0352.step';pdf=ROOT/'SPURV-0352.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m,box in [('mask_outer_contour',(100,59.5,102,60.5)),('mask_ra_glyph',(556,31,559,36)),('mask_cut_shaft',(159,184,161,185)),('mask_B_floor',(540,257,542,261))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['sector_rotate','sector_shift','sector_inner','sector_sweep','sector_edge','sector_through','D_reverse','D_flat','D_slope_X','D_radius','D_shift','D_height','notch_shift','notch_closed','notch_connect','notch_through']:
   f=t/(m+'.step');model(f,m)
   if m in ('sector_rotate','sector_shift','D_reverse','notch_shift'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume address mutant must preserve actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['swap_cut','removed_A','missing_hatch','wrong_B_scale_geometry','wrong_B_scale','wrong_caption','reverse_cut','old_cut_arrow','wrong_length','wrong_height','wrong_width','wrong_P1_x','wrong_P1_y','wrong_D_left','wrong_D_center','wrong_D_y','wrong_notch_x','wrong_notch_width','wrong_notch_depth','swap_radii','wrong_D_radius','wrong_sector_angle','wrong_P1_floor','wrong_P2_floor','wrong_P3_floor','wrong_slope_angle','swap_ra','wrong_ra_address','merged_ra']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'equal_volume_address_negatives':equal,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
