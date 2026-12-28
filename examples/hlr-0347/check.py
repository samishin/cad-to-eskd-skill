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
REQHASH='c48b96eaa3aab14463ebd653e896546dcc83723e0077d4dca3ad8fa796739efc'
SOURCE_REQHASH='f406a1925b1809f7eac031a61b03cac454e25039ffb3338cb9489f80d5f6a320'
def validate_revision(q):
 need(q.get('revision')=='01','actual document revision must be 01')
 source=ROOT/'source-requirements.json';need(sha(source)==SOURCE_REQHASH,'immutable historical source')
 original=json.loads(source.read_text());need(original.get('revision')=='SOURCE-PLAN-01','historical source revision')
 original['revision']='01';need(q==original,'revision-only promotion; original authorial fields unchanged')
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def volume(s):
 p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);need(err<1e-8,'adaptive OCC volume convergence');return p.Mass()
def check_normal(s):
 from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
 from OCP.gp import gp_Lin,gp_Pnt,gp_Dir
 inter=IntCurvesFace_ShapeIntersector();inter.Load(s.wrapped,1e-8);groups={}
 def station(g,p,n):
  need(abs(math.sqrt(sum(x*x for x in n))-1)<1e-8,'unit normal oracle');inter.Perform(gp_Lin(gp_Pnt(*p),gp_Dir(*n)),-1.3,1.3);need(inter.IsDone(),'actual normal intersection')
  hits=sorted(inter.WParameter(i) for i in range(1,inter.NbPnt()+1));unique=[]
  for h in hits:
   if not unique or abs(h-unique[-1])>1e-5:unique.append(h)
  need(len(unique)==2 and eq(unique,(-1,1),2e-6),'actual local normal intersection pair ±1')
  for d,w in ((-.95,True),(0,True),(.95,True),(-1.05,False),(1.05,False)):need(s.isInside(V(*plus(p,n,d)),1e-7)==w,'actual normal inside/outside')
  groups.setdefault(g,[]).append({'thickness':unique[-1]-unique[0],'max_deviation':max(abs(unique[0]+1),abs(unique[-1]-1))})
 for x in (8,28,75,122,142):
  for y in (5,20,65,84):station('base_flat',(x,y,0),(0,0,1))
  for side,r,cy,ll in ((-1,4,0,12),(1,6,90,20)):
   for deg in (8,20,40,60,82):
    th=math.radians(deg);n=(0,side*math.sin(th),math.cos(th));station('flange_left_arc' if side<0 else 'flange_right_arc',(x,cy+side*r*math.sin(th),-r+r*math.cos(th)),n)
   for q in (.05,.25,.5,.75,.95):station('flange_left_straight' if side<0 else 'flange_right_straight',(x,cy+side*r,-r-q*ll),(0,side,0))
 def rib(g,xc,yc,rad):
  for deg in (5,18,35,55,72,85):
   t=math.radians(deg);d=5+3*math.cos(t);z=3+3*math.sin(t);nr,nz=math.cos(t),math.sin(t);station(g+'_convex',(xc+d*rad[0],yc+d*rad[1],z),(nr*rad[0],nr*rad[1],nz))
   t=math.radians(180+deg);d=11+3*math.cos(t);z=3+3*math.sin(t);nr,nz=-math.cos(t),-math.sin(t);station(g+'_concave',(xc+d*rad[0],yc+d*rad[1],z),(nr*rad[0],nr*rad[1],nz))
  for d in (1,3,4.7):station(g+'_crown',(xc+d*rad[0],yc+d*rad[1],6),(0,0,1))
  station(g+'_base',(xc+11.5*rad[0],yc+11.5*rad[1],0),(0,0,1))
 for x in (41,52,75,98,109):
  for side in (-1,1):rib('barrel',x,45,(0,side))
 for xc,angles,name in ((40,(94,120,150,180,210,240,266),'left_cap'),(110,(-86,-60,-30,0,30,60,86),'right_cap')):
  for deg in angles:
   th=math.radians(deg);rib(name,xc,45,(math.cos(th),math.sin(th)))
 out={g:{'stations':len(v),'min_thickness_mm':min(x['thickness'] for x in v),'max_thickness_mm':max(x['thickness'] for x in v),'max_boundary_deviation_mm':max(x['max_deviation'] for x in v)} for g,v in groups.items()}
 return {'normal_station_groups':out,'normal_station_count':sum(len(v) for v in groups.values()),'actual_max_normal_boundary_deviation_mm':max(z['max_boundary_deviation_mm'] for z in out.values())}
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable source authority');validate_revision(R)
 need(all(v is None for v in R['unverified_material_process_fields'].values()),'no process/material/tolerance inference')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 footprint=2*70*11+math.pi*121;crown=2*70*5+math.pi*25;midarea=150*90-footprint+crown+2*70*math.pi*3+2*math.pi*math.pi*3*(5+3)+150*(math.pi*(4+6)/2+12+20);expected=2*midarea;v=volume(s);need(abs(v-expected)<.001,'independent exact normal-offset volume')
 b=s.BoundingBox();need(eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,150,-5,97,-26,7),.0001),'actual envelope')
 cy=[];tor=[];planes=[];faces=s.Faces()
 for f in faces:
  q=BRepAdaptor_Surface(f.wrapped);kind=f.geomType();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax);need(kind in ('CYLINDER','TORUS','PLANE'),'true analytic cylindrical, toroidal, planar surfaces only')
  if kind=='CYLINDER':z=q.Cylinder();cy.append((z.Radius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area(),bb))
  elif kind=='TORUS':z=q.Torus();tor.append((z.MajorRadius(),z.MinorRadius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area(),bb))
  else:planes.append(f)
 need(len(cy)==12 and len(tor)==8 and len(planes)==12,'actual analytic topology inventory')
 cylinder_info=[];torus_info=[]
 for y,z0,rs,L,x0,x1,tag in [(0,-4,(3,5),150,0,150,'left_flange'),(90,-6,(5,7),150,0,150,'right_flange')]+[(yy,3,(2,4),70,40,110,'rib_barrel') for yy in (34,40,50,56)]:
  for r in rs:
   hits=[q for q in cy if abs(q[0]-r)<.0001 and eq(q[1][1:],(y,z0),.0001) and abs(q[2][0])>.999999 and abs(q[3]-math.pi/2*r*L)<.002 and eq(q[4][:2],(x0,x1),.0001)];need(len(hits)==1,'actual cylinder radius/axis/area and finite extent');cylinder_info.append({'region':tag,'radius_mm':r,'axis_yz':[y,z0],'x_extent':[x0,x1],'area_mm2':hits[0][3]})
 for x in (40,110):
  for M in (5,11):
   for r in (2,4):
    area=math.pi*r*(M*math.pi/2+(r if M==5 else -r));hits=[q for q in tor if eq(q[:2],(M,r),.0001) and eq(q[2],(x,45,3),.0001) and abs(q[3][2])>.999999 and abs(q[4]-area)<.002];need(len(hits)==1,'actual finite toroidal cap radii/centres/axis and half-sweep area');q=hits[0];need((abs(q[5][1]-40)<.0001 and q[5][0]<40) if x==40 else (abs(q[5][0]-110)<.0001 and q[5][1]>110),'actual outward endcap half not truncated');torus_info.append({'endpoint_x':x,'major_radius_mm':M,'minor_radius_mm':r,'physical_area_mm2':q[4],'expected_area_mm2':area})
 def plane(n,c,area,bb,wires):
  hit=[]
  for f in planes:
   m=f.normalAt().toTuple();p=f.Center().toTuple();b=f.BoundingBox()
   if eq(m,n,.0001) and abs(sum(x*y for x,y in zip(n,p))-c)<.0001 and abs(f.Area()-area)<.002 and eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bb,.0002) and len(f.Wires())==wires:hit.append(f)
  need(len(hit)==1,'actual separately bounded planar face and area');return hit[0]
 for sg in (-1,1):plane((0,0,sg),1,150*90-footprint,(0,150,0,90,sg,sg),2);plane((0,0,sg),sg*(6+sg),crown,(35,115,40,50,6+sg,6+sg),1)
 for y,n,r,lo,hi in ((-5,-1,4,-16,-4),(-3,1,4,-16,-4),(95,-1,6,-26,-6),(97,1,6,-26,-6)):plane((0,n,0),n*y,150*(hi-lo),(0,150,y,y,lo,hi),1)
 plane((0,0,-1),16,300,(0,150,-5,-3,-16,-16),1);plane((0,0,-1),26,300,(0,150,95,97,-26,-26),1)
 endarea=2*(90+math.pi*5+12+20)
 for x,n in ((0,-1),(150,1)):plane((n,0,0),n*x,endarea,(x,x,-5,97,-26,1),1)
 # Actual tangent continuity along shared curve edges; only end closure faces have orthogonal normals.
 smooth=[];seen=[]
 for i,f in enumerate(faces):
  if f.geomType()=='PLANE':continue
  for edge in f.Edges():
   if any(edge.isSame(z) for z in seen):continue
   seen.append(edge);nb=[g for j,g in enumerate(faces) if j!=i and any(edge.isSame(e) for e in g.Edges())];need(len(nb)==1,'manifold shared edge');g=nb[0]
   if g.geomType()=='PLANE' and abs(g.normalAt().x)>.999999:continue
   p=edge.positionAt(.5);n0=f.normalAt(p);n1=g.normalAt(p);dot=n0.dot(n1);need(dot>.99999,'actual tangent continuity of rib or flange surfaces');smooth.append(dot)
 need(len(smooth)>20,'actual smooth shared edges verified')
 normal=check_normal(s)
 f,t,a,b,c=views(s);sections=[]
 exA=endarea;exB=2*(90-22+10+2*math.pi*3+math.pi*5+12+20);exC=2*(150-92+80+2*math.pi*3)
 for q,ex in zip((a,b,c),(exA,exB,exC)):
  loops=closed_loops(q['section']);need(len(loops)==1,'actual connected thin-wall material section')
  ar=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(ar-ex)<.15,('actual independently expected section area',ar,ex));sections.append({'material_components':1,'actual_mm2':ar,'analytic_mm2':ex})
 return s,(f,t,a,b,c),{'actual_volume_mm3':v,'analytic_volume_mm3':expected,'analytic_midsurface_area_mm2':midarea,'actual_plane_faces':len(planes),'actual_cylinders':len(cy),'actual_tori':len(tor),'actual_cylinder_addresses':cylinder_info,'actual_torus_addresses':torus_info,'actual_verified_tangent_shared_edges':len(smooth),'minimum_actual_tangent_normal_dot':min(smooth),'sections':sections,**normal}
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
  rows=[((90,35),(390,35),'150',240,33.4,False),((425,65),(785,65),'90',605,63.4,False),((398,121),(398,169),'12',396.2,145,True),((826,129),(826,209),'20',824.2,169,True),((826,101),(826,109),'2',824.2,105,True),((90,405),(170,405),'40',130,403.4,False),((170,405),(310,405),'70',240,403.4,False),((110,280),(110,370),'45',108.2,325,True),((710,230),(710,254),'6',708.2,242,True)]
  for a,b,label,x,y,vert in rows:span(a,b);text(label,x,y,vert)
  for aa,bb in [((90,93),(90,33)),((390,93),(390,33)),((425,101),(425,63)),((785,101),(785,63)),((405,121),(396,121)),((405,169),(396,169)),((813,129),(828,129)),((813,209),(828,209)),((785,101),(828,101)),((785,109),(828,109)),((90,380),(90,407)),((170,280),(170,407)),((310,280),(310,407)),((170,280),(108,280)),((633,230),(712,230)),((665,254),(712,254))]:need(exact(aa,bb,.30),('actual dimensional extension',aa,bb))
  k=math.sqrt(.5);tip=A((-3*k,-4+3*k));el=plus(tip,(k,k),24);end=(el[0]+22,el[1]);rad=[(tip,el,end,'R3')];tip=A((90+5*k,-6+5*k));el=plus(tip,(-k,k),24);end=(el[0]-22,el[1]);rad.append((tip,el,end,'R5'));tip=T((110+5*k,45+5*k));el=plus(tip,(k,-k),32);end=(el[0]+35,el[1]);rad.append((tip,el,end,'R5 (2 места)'));tip=B((-45-5-4*k,3+4*k));el=plus(tip,(-k,-k),26);end=(el[0]-24,el[1]);rad.append((tip,el,end,'R4'));tip=B((-45+11-2*k,3-2*k));el=plus(tip,(k,-k),10);end=(el[0]+24,el[1]);rad.append((tip,el,end,'R2'))
  for tip,el,end,label in rad:need(exact(tip,el,.30) and exact(el,end,.30),'actual radius leader');arrow(tip,minus(tip,el));raster_line(tip,el);text(label,(el[0]+end[0])/2,el[1]-1.5)
  from cut_arrow_gate import inspect
  marks=[((130,167.5),(-1,0),-1,'А',(146,170)),((130,388.5),(-1,0),1,'А',(146,391)),((240,167.5),(1,0),1,'Б',(224,170)),((240,388.5),(1,0),-1,'Б',(224,391)),((79.5,280),(0,-1),1,'В',(70.5,297)),((394,280),(0,-1),-1,'В',(397.5,305))];cut_gate=[]
  for i,(t0,d,near0,label,loc) in enumerate(marks):
   a0,keys=inspect(p,{'id':str(i),'role':'cut','tip_mm':list(t0),'direction':list(d),'near_tick_end_sign':near0,'tick_width_mm':.8,'shaft_width_mm':.3});need(not a0['issues'],('actual addressed role cut arrow',a0['issues']));need(abs(a0['angle_deg']-17.5)<.05,'explicit cut 17.5 project convention');text(label,*loc);cut_gate.append(a0)
  for label,x,y in [('А-А',605,43),('Б-Б',609,221)]:
   hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in (label,'(4:1)') and abs(q['chars'][0][2][1]/U-y)<.16 and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<30];need(len(hits)==2 and len({''.join(chr(c[0]) for c in q['chars']) for q in hits})==2,'actual section caption and 4:1 scale');[ink(q,''.join(chr(c[0]) for c in q['chars'])) for q in hits]
  text('В-В',585,369)
  # Independently union front HLR collinear supports; actual visible edge intervals only.
  def independent_front(rr):
   h={};v={};out=[]
   for ln in rr:
    for a0,b0 in zip(ln,ln[1:]):
     dx,dy=minus(b0,a0)
     if math.hypot(dx,dy)<1e-8:continue
     if abs(dy)<1e-7:h.setdefault(round(a0[1],7),[]).append(tuple(sorted((a0[0],b0[0]))))
     elif abs(dx)<1e-7:v.setdefault(round(a0[0],7),[]).append(tuple(sorted((a0[1],b0[1]))))
     else:out.append([a0,b0])
   for table,axis in ((h,0),(v,1)):
    for k0,iv in table.items():
     lo,hi=sorted(iv)[0]
     for a0,b0 in sorted(iv)[1:]:
      if a0<=hi+1e-6:hi=max(hi,b0)
      else:out.append([(lo,k0),(hi,k0)] if axis==0 else [(k0,lo),(k0,hi)]);lo,hi=a0,b0
     out.append([(lo,k0),(hi,k0)] if axis==0 else [(k0,lo),(k0,hi)])
   return out
  f,t,a,b,c=gs;cols=[(F,independent_front(f['sharp']+f['silhouette'])),(T,t['sharp']+t['silhouette']),(A,a['section']),(B,b['full']['sharp']+b['full']['silhouette']),(C,c['full']['sharp']+c['full']['silhouette'])];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/section/full-cut contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  # Actual selected continuous tangent traces on plan, not fabricated bend lines or cap seam edges.
  smooth_segments=0;smoothtest=0;groups={'base_tangent':0,'crown_tangent':0,'footprint_tangent':0}
  for ln in t['smooth']:
   d0=[math.hypot(p0[0]-max(40,min(110,p0[0])),p0[1]-45) for p0 in ln];ys=[p0[1] for p0 in ln]
   tag='base_tangent' if all(abs(y0)<1e-5 for y0 in ys) or all(abs(y0-90)<1e-5 for y0 in ys) else 'crown_tangent' if all(abs(d-5)<1e-5 for d in d0) else 'footprint_tangent' if all(abs(d-11)<1e-5 for d in d0) else None
   if tag:
    for u,v in zip(ln,ln[1:]):
     if math.dist(u,v)<1e-8:continue
     aa,bb=T(u),T(v);need(exact(aa,bb,.30),'actual thin tangent trace from BRep, not sharp/fabricated');smoothtest+=raster_line(aa,bb);groups[tag]+=1;smooth_segments+=1
  need(all(x>0 for x in groups.values()),'actual three separate tangent trace families')
  scale_measurements=[]
  for j,(name,box,view,ratio) in enumerate([('main',(88,79,392,149),cols[0][1],2),('top',(88,174,392,382),cols[1][1],2),('A',(403,99,815,211),cols[2][1],4),('B',(403,228,815,364),cols[3][1],4),('V',(433,374,737,444),cols[4][1],2)]):
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));need(len(pp)==2*counts[j],'actual contour exact inventory, no extra strokes');scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
  hatch=[];rear_points=[]
  for i,q in enumerate((a,b,c)):
   fn=(A,B,C)[i];segments=[(u,v) for ln in q['section'] for u,v in zip(ln,ln[1:])];sa=np.array([u for u,v in segments]);sv=np.array([v for u,v in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   rr=[]
   for ln in q['full']['sharp']+q['full']['silhouette']:
    for aa,bb in zip(ln,ln[1:]):
     for k0 in (.25,.5,.75):
      xy=plus(aa,minus(bb,aa),k0)
      if nearest(xy)>.25:rr.append(fn(xy))
   if i>=1:need(len(rr)>2 and all(black(x,1) for x in rr),'actual rear-only geometry full-cut')
   rear_points.append(len(rr) if i>=1 else 0)
   nn=[0,0];ink0=[0,0];xlo,xhi=((-5,97),(-97,5),(0,150))[i];cy=(105,258,390)[i];sc=(4,4,2)[i]
   for x0 in np.arange(xlo+.3,xhi,.85):
    for y0 in np.arange(-25.5,7,.85):
     X,Y=fn((x0,y0));Y=round((X+Y)/4)*4-X;y0=(cy-Y)/sc
     if nearest((x0,y0))<.20 or not (-25.8<y0<6.8):continue
     xyz=((20,x0,y0),(75,-x0,y0),(x0,45,y0))[i];j=int(s.isInside(V(*xyz),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,('physical hatch material/void',i,nn,ratio));hatch.append({'counts':nn,'ratios':ratio})
  notes=['1. Толщина указана по нормали.', '2. Тонкие линии на виде сверху —', '   линии касательных переходов.', '3. Сопряжения ребра одинаковы', '   вдоль всего контура.', '4. Материал, допуски, шероховатость,', '   контроль и технология не заданы.', '5. Учебная геометрия; не для производства.'];
  for i,label in enumerate(notes):
   h0=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),(652,473+7*i),.08)];need(len(h0)==1,('precise nominal/unknown process status',label));ink(h0[0],label)
  need(not any('±' in ''.join(chr(c[0]) for c in q['chars']) for q in tr),'no deviations authorized; no stacked tolerance glyphs')
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear_points,'hatch':hatch,'scope':'selected dimensions/extensions, exact formed-state sections/full cuts, tangent trace boundaries, cut-arrow role and selected 1200dpi glyph ink','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements,'cut_arrow_roles':cut_gate,'actual_tangent_trace_segments':smooth_segments,'actual_tangent_trace_dense_raster':smoothtest,'actual_tangent_trace_families':groups,'actual_1200dpi_glyph_ink':glyph1200,'deviation_stack_status':'not_applicable_no_source_deviations'}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def validate_authority(q):need(q==R and q['manufacturing_release_allowed'] is False,'immutable authorial midsurface authority; no process/material/flat-pattern inference')
def main():
 import copy
 step=ROOT/'SPURV-0347.step';pdf=ROOT/'SPURV-0347.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[];direct=[];construction_blockers=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m,box in [('mask_outer_contour',(100,92.4,102,93.6)),('mask_rib_R2_glyph',(670,240,672,244)),('mask_cut_head',(132.8,166.7,135,168.3)),('mask_tangent_trace',(210,301.4,212,302.6)),('mask_flange_glyph',(393,143,396,146))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['flange_width_swap','flange_mirror','left_radius','right_radius','left_width','right_width','rib_shift_X','rib_shift_Y','rib_length','crown_radius','rib_height','missing_rib','solid_boss','bottom_shift','bottom_raise','vertical_offset','crown_hole']:
   f=t/(m+'.step');model(f,m)
   if m in ('flange_width_swap','flange_mirror','rib_shift_X','rib_shift_Y','bottom_shift','bottom_raise'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume address mutant must preserve actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
   if m in ('bottom_shift','bottom_raise','vertical_offset'):
    q=cq.importers.importStep(str(f)).val();need(q.isValid() and len(q.Solids())==1,'actual normal negative valid solid');direct.append(reject(lambda:check_normal(q),m+'_direct_normal'))
  from geometry import build_solid
  q=build_solid('chord');need(q.isValid() and len(q.Solids())!=1,'actual chord construction must violate one-solid constraint');construction_blockers.append({'mutation':'chord','kernel_valid':q.isValid(),'actual_solids':len(q.Solids()),'actual_volume_mm3':q.Volume(),'status':'BLOCKED_BEFORE_STEP_NOT_COUNTED_AS_VALID_STEP_NEGATIVE'})
  for m in ['swap_sections','removed_B','removed_V','missing_hatch','wrong_B_scale_geometry','wrong_B_scale_label','wrong_caption','reverse_cut','old_cut_arrow','wrong_L','wrong_base_width','swap_flange_widths','wrong_thickness','wrong_left_R','wrong_right_R','wrong_rib_station','wrong_rib_length','wrong_rib_center','wrong_crown_R','swap_rib_radii','wrong_crown_height','missing_tangency','fake_flat']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m,change in [('invent_K',lambda x:x['unverified_material_process_fields'].update(K_factor=.5)),('invent_flat',lambda x:x['unverified_material_process_fields'].update(flat_pattern='yes')),('invent_material',lambda x:x['unverified_material_process_fields'].update(material='steel')),('invert_flange_source',lambda x:x['geometry']['open_edge_flanges'].reverse()),('invent_tolerance',lambda x:x['unverified_material_process_fields'].update(tolerances='±0,1'))]:
   q=copy.deepcopy(R);change(q);negative.append(reject(lambda:validate_authority(q),m))
  q=copy.deepcopy(R);q['revision']='SOURCE-PLAN-01';negative.append(reject(lambda:validate_revision(q),'wrong_document_revision_historical_source'))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'equal_volume_address_negatives':equal,'direct_normal_standalone_negatives':direct,'construction_blockers':construction_blockers,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'revision':'01','source_revision':'SOURCE-PLAN-01','sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json',ROOT/'source-requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
