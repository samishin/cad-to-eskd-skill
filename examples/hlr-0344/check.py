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
from drawing import render,U,F,T,A,B,V0,G,D
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
REQHASH='7dabbae5cb9ab7cad5f42c8a792cf4f18a418acd6c2c0f5130ddaba29ad3ab4a'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def volume(s):
 p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);need(err<1e-8,'adaptive OCC volume convergence');return p.Mass()
def check_model(path):
 from analytic import S,N,area,curve,interval_on_x
 from OCP.BRepExtrema import BRepExtrema_DistShapeShape
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 need(R['material'] is None and R['surface_requirements'] is None and R['general_tolerance'] is None and all(v is None for k,v in R['process_authority'].items() if k!='comparative_context'),'no invented process/material/tolerance')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 openarea=3.2*19+math.pi*1.6**2/2;areas=[area(x) for x in S]+[openarea];expected=(120*70-sum(areas))*10;v=volume(s);need(abs(v-expected)<.001,'independent exact material volume')
 b=s.BoundingBox();need(eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,120,0,70,0,10),.0001),'actual envelope')
 cy=[];planes=[]
 for f in s.Faces():
  q=BRepAdaptor_Surface(f.wrapped);kind=f.geomType();need(kind in ('CYLINDER','PLANE'),'true analytic cylindrical/plannar boundary only')
  if kind=='CYLINDER':z=q.Cylinder();b=f.BoundingBox();cy.append((z.Radius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area(),b.zmin,b.zmax))
  else:planes.append(f)
 need(len(cy)==5,'five true cylindrical slot walls')
 cylinder_info=[];probes=[];tangent_info=[]
 def pair(a,b):probes.append((a,True));probes.append((b,False))
 for q in S:
  cv=curve(q);arcs=[cv['left_arc'],cv['right_arc']]
  for center,r,a0,b0 in arcs:
   ex=r*(b0-a0)*10;hits=[z for z in cy if abs(z[0]-r)<.0001 and eq(z[1][:2],center,.0001) and abs(z[2][2])>.999999 and abs(z[3]-ex)<.002 and eq(z[4:],(0,10),.0001)];need(len(hits)==1,'actual arc radius/center/sweep/height');cylinder_info.append({'slot':q['id'],'center_xy':center,'radius_mm':r,'sweep_deg':math.degrees(hits[0][3]/(r*10)),'analytic_sweep_deg':math.degrees(b0-a0)})
   for th in np.linspace(a0+.04,b0-.04,20):
    for z in (.1,5,9.9):pair((center[0]+(r+.04)*math.cos(th),center[1]+(r+.04)*math.sin(th),z),(center[0]+(r-.04)*math.cos(th),center[1]+(r-.04)*math.sin(th),z))
  ld,rd,ru,lu=cv['points']
  for a,b,n in ((ld,rd,cv['normal_lower']),(lu,ru,cv['normal_upper'])):
   nn=(-n[0],-n[1],0);dist=sum(x*y for x,y in zip(nn,(*a,0)));area0=math.dist(a,b)*10;hits=[]
   for f in planes:
    m=f.normalAt().toTuple();p0=f.Center().toTuple();bb=f.BoundingBox()
    if eq(m,nn,.0001) and abs(sum(x*y for x,y in zip(nn,p0))-dist)<.0001 and abs(f.Area()-area0)<.002 and eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1]),0,10),.0002):hits.append(f)
   need(len(hits)==1,'actual external tangent plane normal, endpoints, area');tangent_info.append({'slot':q['id'],'tangent_endpoints':[a,b],'normal':nn,'actual_area_mm2':hits[0].Area()})
   for f0 in (.02,.1,.3,.5,.7,.9,.98):
    x,y=plus(a,minus(b,a),f0)
    for z in (.1,5,9.9):pair((x+.04*n[0],y+.04*n[1],z),(x-.04*n[0],y-.04*n[1],z))
 center=(104,51);r=1.6;hits=[z for z in cy if abs(z[0]-r)<.0001 and eq(z[1][:2],center,.0001) and abs(z[2][2])>.999999 and abs(z[3]-math.pi*r*10)<.002 and eq(z[4:],(0,10),.0001)];need(len(hits)==1,'actual open cut terminal cylinder');cylinder_info.append({'slot':'S3','center_xy':center,'radius_mm':r,'sweep_deg':math.degrees(hits[0][3]/(r*10))})
 for th in np.linspace(math.pi+.05,2*math.pi-.05,24):
  for z in (.1,5,9.9):pair((104+(r+.04)*math.cos(th),51+(r+.04)*math.sin(th),z),(104+(r-.04)*math.cos(th),51+(r-.04)*math.sin(th),z))
 for x,n in ((102.4,-1),(105.6,1)):
  need(sum(eq(f.normalAt().toTuple(),(-n,0,0),.0001) and abs(f.Center().x-x)<.0001 and abs(f.Area()-19*10)<.002 for f in planes)==1,'actual open notch parallel line wall')
  for y in (51.05,55,60,65,69.95):
   for z in (.05,5,9.95):pair((x+.04*n,y,z),(x-.04*n,y,z))
 for z in (.05,5,9.95):
  for y in (21.05,21.5,21.95,22.4,22.85):need(s.isInside(V(70,y,z),1e-7),'actual nominal residual material bridge')
  need(not s.isInside(V(70,20.95,z),1e-7) and not s.isInside(V(70,22.95,z),1e-7),'actual neighboring void boundaries')
  need(not s.isInside(V(104,69.95,z),1e-7),'actual open mouth at outer edge through thickness')
 for p,w in probes:need(s.isInside(V(*p),1e-7)==w,('actual independently addressed boundary',p,w))
 top_info=[]
 for z0,n0 in ((0,-1),(10,1)):
  hits=[f for f in planes if eq(f.normalAt().toTuple(),(0,0,n0),.0001) and abs(f.Center().z-z0)<.0001];need(len(hits)==1,'actual through planar top/bottom')
  f=hits[0];wires=f.Wires();outer=f.outerWire();need(len(wires)==3 and len(outer.Edges())==8 and sum(e.geomType()=='CIRCLE' for e in outer.Edges())==1,'actual two closed inner wires and outer edge-open notch')
  need(abs(f.Area()-(120*70-sum(areas)))<.002,'actual planar area');top_info.append({'z_mm':z0,'inner_wires':2,'outer_wire_edges':len(outer.Edges()),'outer_circular_edges':1,'area_mm2':f.Area()})
 comp=cq.Solid.makeBox(120,70,10).cut(s).clean();sol=comp.Solids();need(len(sol)==3 and all(q.isValid() for q in sol),'actual separate through cut void groups')
 cs=[]
 for probe,expectedarea in zip(((18,20,5),(35,24.9,5),(104,60,5)),areas):
  h=[q for q in sol if q.isInside(V(*probe),1e-7)];need(len(h)==1 and abs(volume(h[0])-expectedarea*10)<.001,'actual addressed distinct void volumes');cs.append(h[0])
 e=BRepExtrema_DistShapeShape(cs[0].wrapped,cs[1].wrapped);e.Perform();need(e.IsDone() and abs(e.Value()-1.9)<1e-6,'actual nominal minimum web distance')
 witnesses=[(e.PointOnShape1(i).Coord(),e.PointOnShape2(i).Coord()) for i in range(1,e.NbSolution()+1)];need(any(eq(a[:2],(70,21),.0001) and eq(b[:2],(70,22.9),.0001) for a,b in witnesses),'actual minimum web x70 witness, not only scalar')
 f,t,a,b=views(s);sections=[]
 for q,ex,count in zip((a,b),(640,494),(3,1)):
  loops=closed_loops(q['section']);need(len(loops)==count,'actual section material connected-components, full cut where three pieces')
  ar=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(ar-ex)<.02,('actual independently expected section area',ar,ex));sections.append({'material_components':count,'actual_mm2':ar,'analytic_mm2':ex})
 return s,(f,t,a,b),{'actual_volume_mm3':v,'analytic_volume_mm3':expected,'actual_plane_faces':len(planes),'actual_cylinders':len(cy),'actual_arc_addresses':cylinder_info,'actual_tangent_addresses':tangent_info,'actual_top_bottom_topology':top_info,'actual_void_components':3,'actual_void_volumes_mm3':[volume(x) for x in cs],'actual_minimum_web_mm':e.Value(),'actual_web_witness_pairs':witnesses,'actual_boundary_probes':len(probes),'sections':sections}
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
  glyph1200=[]
  def ink(q,value):
   count=0
   for char in q['chars']:
    if chr(char[0]).isspace():continue
    box=fitz.Rect(char[3]);q0=tp.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);t0=np.frombuffer(q0.samples,dtype=np.uint8).reshape((q0.height,q0.width));f0=im[q0.y:q0.y+q0.height,q0.x:q0.x+q0.width];expected=t0<128;need(expected.sum()>3 and f0.shape==t0.shape and not ((expected)&(f0>=128)).any(),('actual embedded glyph ink missing',value))
    g0=tp.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);g1=p.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);ea=np.frombuffer(g0.samples_mv,dtype=np.uint8);aa=np.frombuffer(g1.samples_mv,dtype=np.uint8);dark=ea<128;need((g0.x,g0.y,g0.width,g0.height)==(g1.x,g1.y,g1.width,g1.height) and dark.sum()>3 and not (dark&(aa>=128)).any(),('actual 1200dpi embedded glyph ink missing',value));count+=int(dark.sum())
   glyph1200.append({'text':value,'dark_pixels':count,'actual_missing_pixels':0})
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
  rows=[((90,25),(330,25),'120',210,23.4,False),((67,55),(67,75),'10',65.2,65,True),((36,160),(36,300),'70',34.2,230,True),((90,320),(126,320),'18',108,318.4,False),((126,320),(246,320),'60',186,318.4,False),((90,342),(160,342),'35',125,340.4,False),((160,342),(230,342),'35',195,340.4,False),((56,260),(56,300),'20',54.2,280,True),((46,250.2),(46,300),'24,9',44.2,275.1,True),((90,140),(298,140),'104',194,138.4,False),((350,198),(350,300),'51',348.2,249,True),((403,428),(403,437.5),'1,9*',401.2,432.75,True)]
  for a,b,label,x,y,vert in rows:span(a,b);text(label,x,y,vert)
  for aa,bb in [((90,55),(90,23)),((330,55),(330,23)),((90,55),(65,55)),((90,75),(65,75)),((90,160),(34,160)),((90,300),(34,300)),((126,260),(126,322)),((246,260),(246,322)),((160,250.2),(160,344)),((230,250.2),(230,344)),((126,260),(54,260)),((160,250.2),(44,250.2)),((298,198),(298,138)),((298,198),(352,198)),((410,428),(401,428)),((410,437.5),(401,437.5))]:need(exact(aa,bb,.30),('actual dimensional extension',aa,bb))
  # True radius arrows from selected analytical arc positions, no duplicated dependent widths.
  for fn,center,r,deg,dist,shelf,label in [(V0,(18,20),1,180,22,-34,'R1 (2 места)'),(V0,(35,24.9),1.3,135,23,-25,'R1,3'),(G,(70,24.9),2,45,24,25,'R2'),(D,(104,51),1.6,-45,24,24,'R1,6')]:
   th=math.radians(deg);tip=fn((center[0]+r*math.cos(th),center[1]+r*math.sin(th)));el=plus(tip,(math.cos(th),-math.sin(th)),dist);end=(el[0]+shelf,el[1]);need(exact(tip,el,.30) and exact(el,end,.30),'actual radius leader');arrow(tip,minus(tip,el));raster_line(tip,el);text(label,(el[0]+end[0])/2,el[1]-1.5)
  from cut_arrow_gate import inspect
  marks=[((230,45.5),(-1,0),-1,'А',(246,48)),((230,85.5),(-1,0),1,'А',(246,88)),((298,45.5),(1,0),1,'Б',(282,48)),((298,85.5),(1,0),-1,'Б',(282,88))];cut_gate=[]
  for i,(t0,d,near0,label,loc) in enumerate(marks):
   a0,keys=inspect(p,{'id':str(i),'role':'cut','tip_mm':list(t0),'direction':list(d),'near_tick_end_sign':near0,'tick_width_mm':.8,'shaft_width_mm':.3});need(not a0['issues'],('actual addressed role cut arrow',a0['issues']));need(abs(a0['angle_deg']-17.5)<.05,'explicit cut 17.5 project convention');text(label,*loc);cut_gate.append(a0)
  text('А-А',500,67);text('Б-Б',750,67)
  # Actual detail source circles and shelves. Cubic PDF circle, physical radius 2*model selection.
  source_specs=[((26.5,22.5),16,'В',135,(118,213),(94,213)),((74,22.5),12,'Г',45,(268,218),(285,218)),((104,51),5,'Д',155,(276,184),(260,184))];detail_source=[]
  for center,r,label,theta,el,end in source_specs:
   cc=T(center);rr=2*r;hits=[]
   for dr in p.get_drawings():
    if dr['type']=='s' and len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']) and abs((dr['width'] or 0)/U-.30)<.006 and eq(tuple(x/U for x in dr['rect']),(cc[0]-rr,cc[1]-rr,cc[0]+rr,cc[1]+rr),.035):hits.append(dr)
   need(len(hits)==1,'actual addressed source detail circle');th=math.radians(theta);tip=(cc[0]+rr*math.cos(th),cc[1]-rr*math.sin(th));need(exact(tip,el,.30) and exact(el,end,.30),'actual source detail label shelf');raster_line(tip,el);raster_line(el,end);text(label,(el[0]+end[0])/2,el[1]-1.5)
   need(all(black((cc[0]+rr*math.cos(a0),cc[1]+rr*math.sin(a0)),2) for a0 in np.linspace(0,2*math.pi,196,endpoint=False)),'actual source circle raster ink');detail_source.append({'label':label,'actual_center_mm':cc,'radius_paper_mm':rr,'model_selection_radius_mm':r})
  for label,x,y in [('В',180,375),('Г',430,375),('Д',600,390)]:
   hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in (label,'(5:1)') and abs(q['chars'][0][2][1]/U-y)<.16 and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<30];need(len(hits)==2 and len({''.join(chr(c[0]) for c in q['chars']) for q in hits})==2,'actual detail caption and 5:1 scale');[ink(q,''.join(chr(c[0]) for c in q['chars'])) for q in hits]
  # Independent line-circle clipping (orthogonal projection to supporting line, no reuse of renderer's quadratic clipping).
  def independent(view,c,r):
   out=[]
   for ln in view:
    for a,b in zip(ln,ln[1:]):
     L=math.dist(a,b)
     if L<1e-8:continue
     u=norm(minus(b,a));w=minus(c,a);mid=sum(x*y for x,y in zip(w,u));d=math.dist(c,plus(a,u,mid))
     if d>=r:continue
     half=math.sqrt(r*r-d*d);lo=max(0,mid-half);hi=min(L,mid+half)
     if hi-lo>1e-6:out.append([plus(a,u,lo),plus(a,u,hi)])
   return out
  f,t,a,b=gs;top=t['sharp']+t['silhouette'];detail_sets=[(V0,independent(top,(26.5,22.5),16)),(G,independent(top,(74,22.5),12)),(D,independent(top,(104,51),5))];cols=[(F,f['sharp']+f['silhouette']),(T,top),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['full']['sharp']+b['full']['silhouette'])]+detail_sets;dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/full-cut/detail contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  scale_measurements=[]
  for j,(name,box,view,ratio) in enumerate([('main',(88,53,332,77),cols[0][1],2),('top',(88,158,332,302),cols[1][1],2),('A',(428,78,572,102),cols[2][1],2),('B',(678,78,822,102),cols[3][1],2),('V',(98,348,262,512),cols[4][1],5),('G',(368,368,492,492),cols[5][1],5),('D',(573,403,627,457),cols[6][1],5)]):
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));need(len(pp)==2*counts[j],'actual contour exact inventory, no extra strokes');scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
  hatch=[];rear_points=[]
  for i,q in enumerate((a,b)):
   fn=(A,B)[i];segments=[(u,v) for ln in q['section'] for u,v in zip(ln,ln[1:])];sa=np.array([u for u,v in segments]);sv=np.array([v for u,v in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   rr=[]
   for ln in q['full']['sharp']+q['full']['silhouette']:
    for aa,bb in zip(ln,ln[1:]):
     for k in (.25,.5,.75):
      xy=plus(aa,minus(bb,aa),k)
      if nearest(xy)>.3:rr.append(fn(xy))
   need(len(rr)>2 and all(black(x,1) for x in rr),'actual rear-only geometry full-cut');rear_points.append(len(rr))
   nn=[0,0];ink0=[0,0];xlo,xhi=((0,70),(-70,0))[i]
   for x0 in np.arange(xlo+.3,xhi,.65):
    for y0 in np.arange(.3,10,.65):
     X,Y=fn((x0,y0));Y=round((X+Y)/4)*4-X;y0=(100-Y)/2
     if nearest((x0,y0))<.25 or not (.25<y0<9.75):continue
     xyz=((70,x0,y0),(104,-x0,y0))[i];j=int(s.isInside(V(*xyz),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,('physical hatch material/void',i,nn,ratio));hatch.append({'counts':nn,'ratios':ratio})
  notes=['1. Прямые участки окон — общие внешние','   касательные к торцевым дугам.','2. * Размер для справок.','3. Материал, допуски, шероховатость,','   контроль и технология не заданы.','4. Учебная геометрия; не для производства.'];
  for i,label in enumerate(notes):
   h0=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),(652,478+8*i),.08)];need(len(h0)==1,('precise nominal/reference/unknown status',label));ink(h0[0],label)
  need(not any('±' in ''.join(chr(c[0]) for c in q['chars']) for q in tr),'no deviations authorized; no stacked tolerance glyphs')
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear_points,'hatch':hatch,'scope':'selected dimensions/extensions, exact full cuts, three true clipped enlarged details, cut-arrow role and selected 1200dpi glyph ink','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements,'cut_arrow_roles':cut_gate,'actual_detail_sources':detail_source,'actual_1200dpi_glyph_ink':glyph1200,'deviation_stack_status':'not_applicable_no_source_deviations'}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def validate_authority(q):need(q==R and q['manufacturing_release_allowed'] is False,'immutable source authority; no process/material/functional minimum inference')
def main():
 from mutations import variants
 step=ROOT/'SPURV-0344.step';pdf=ROOT/'SPURV-0344.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m,box in [('mask_outer_contour',(100,54.5,102,55.5)),('mask_web_glyph',(398,430,401,433)),('mask_S2_R2_glyph',(448,389,450,392)),('mask_cut_head',(232.8,44.7,235,46.3)),('mask_detail_S1_contour',(200,437,202,438))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in [q['id'] for q in variants()[:14]]:
   f=t/(m+'.step');model(f,m)
   if m in ('S2_equal_volume_reverse_ends_same_web','S1_equal_volume_shift','S2_equal_volume_y_shift','both_equal_volume_same_web_shift','S3_shift_equal_volume'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume address mutant must preserve actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['swap_cut','removed_A','removed_B','missing_hatch','wrong_detail_scale_geometry','wrong_detail_scale_label','wrong_caption','reverse_cut','old_cut_arrow','wrong_L','wrong_H','wrong_W','wrong_S1_X','wrong_S1_spacing','wrong_S2_X','wrong_S2_spacing','wrong_S1_Y','wrong_S2_Y','wrong_S3_X','wrong_S3_Y','missing_source_circle','missing_detail','wrong_detail_label','wrong_S1_R','swap_S2_radii','wrong_S3_R','wrong_web','invent_process']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  for q in variants()[14:]:negative.append(reject(lambda:validate_authority(q['requirements']),q['id']))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'equal_volume_address_negatives':equal,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
