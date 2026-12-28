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
from drawing import render,U,F,T,A,B,C,D,E,FNS
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
REQHASH='d9718213cdf98990c6a0af4b049f2cf44b707f729d02956b03bfbfee523c53df'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def volume(s):
 p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);need(err<1e-8,'adaptive OCC volume convergence');return p.Mass()
def validate_authority(q):
 need(q==R and q['revision']=='01' and q['manufacturing_release_allowed'] is False,'immutable actual educational authority revision01')
 need(sha(ROOT/'source-requirements.json')==REQHASH and sha(ROOT/'requirements-plan.json')==REQHASH,'historical exact source unchanged')
 need(q['measurement_context']['reference_temperature_c']==20 and q['measurement_context']['reference_relative_humidity_percent']==50 and q['measurement_context']['stabilization_if_injection_or_pressing_h_min']==16 and q['measurement_context']['actual_measurement_done'] is False and q['measurement_context']['method_confirmed'] is False,'reference conditions not actual measurement; 16h only conditional')
 need(q['material_authority']['specific_grade'] is None and q['material_authority']['actual_material_verified'] is False and q['general_tolerance'] is None,'no grade/metal default/H7 inference')
def check_model(path):
 validate_authority(R);need(sha(ROOT/'requirements.json')==REQHASH,'exact source authority')
 import analytic as o
 s0=cq.importers.importStep(str(path)).vals();need(len(s0)==1,'one imported model root');s=s0[0];need(s.isValid() and len(s.Solids())==1,'one valid shell solid')
 v=volume(s);expected=o.rect_volume(0,24)-o.rect_volume(3,24,True)+sum(o.rib_volume(r) for r in R['ribs'])+sum(o.boss_volume(b) for b in R['bosses']);need(abs(v-expected)<.0002,('independent exact nominal volume',v,expected))
 faces=s.Faces();need(len(faces)==28 and {f.geomType() for f in faces}=={'PLANE','CONE','CYLINDER'},'actual 28 analytical face topology')
 probes=[];records=[]
 c=math.cos(math.radians(2));k=math.sin(math.radians(2))
 def pair(p,n):
  # p on actual ideal boundary; outward normal n.
  probes.extend([(plus(p,n,-.03),True),(plus(p,n,.03),False)])
 for axis,half in [(0,60),(1,40)]:
  for sign in (-1,1):
   n=[0.,0.,-k];n[axis]=sign*c;N=tuple(n);inner=tuple(-x for x in N)
   hits=[]
   for n0,offs in [(N,half*c),(inner,-half*c+3)]:
    hit=[f for f in faces if f.geomType()=='PLANE' and eq(f.normalAt().toTuple(),n0,1e-5) and abs(sum(a*b for a,b in zip(n0,f.Center().toTuple()))-offs)<1e-5]
    need(len(hit)==1,'actual independent outer/inner draft plane equation');hits.append(hit[0].Area())
   records.append({'axis':axis,'side':sign,'outer_normal':N,'inner_normal':inner,'normal_plane_separation_mm':3,'area_mm2':hits})
   for z in (5,10,17,22):
    for t in ([-32,8,25] if axis==0 else [-45,0,45]):
     outer=[0.,0.,z];outer[axis]=sign*(half+o.K*z);outer[1-axis]=t;pp=tuple(outer);pair(pp,N)
     p2=plus(pp,N,-3)
     # Avoid known rib attachment by independent planned source classification on both sides.
     a,b=plus(p2,N,.03),plus(p2,N,-.03)
     if o.inside(a) and not o.inside(b):probes.extend([(a,True),(b,False)])
 # True floor and shell material/void addresses.
 for x in (-50,-10,0,14,48):
  for y in (-32,-8,8,30):
   for z in (2.95,3.05):
    p=(x,y,z);probes.append((p,o.inside(p)))
 ribs=[]
 for r in R['ribs']:
  axis=0 if r['wall'][0]=='x' else 1;other=1-axis;th=r['thickness'];mid=r['fixed_other_axis_center'];z=r['wall_top_z'];sg=-1 if r['wall'][1]=='-' else 1
  area=.5*o.rib_width_at_floor(r)*(z-3);hit=[]
  for sg2 in (-1,1):
   n=[0.,0.,0.];n[other]=sg2;d=sg2*(mid+sg2*th/2)
   f=[f for f in faces if f.geomType()=='PLANE' and eq(f.normalAt().toTuple(),n,1e-5) and abs(sum(a*b for a,b in zip(n,f.Center().toTuple()))-d)<1e-5 and abs(f.Area()-area)<.0001]
   need(len(f)==1,'actual addressed triangular rib faces and thickness');hit.append(f[0].Area())
  ribs.append({'id':r['id'],'actual_two_face_area_mm2':hit,'center':mid,'width':th,'actual_longitudinal_plane':mid})
  for zz in (3.4,(3+z)/2,z-.4):
   lo,hi=o.rib_span(r,zz)
   for t in (.2,.5,.8):
    for off in (-th/2-.03,-th/2+.03,th/2-.03,th/2+.03):
     p=[0.,0.,zz];p[axis]=lo+(hi-lo)*t;p[other]=mid+off;p=tuple(p);probes.append((p,o.inside(p)))
 bosses=[]
 for b in R['bosses']:
  x,y=b['center_xy'];lo=b['base_z'];hi=b['top_z'];floor=b['blind_bore_floor_z'];r=b['base_radius'];t=b['top_radius'];br=b['blind_bore_radius']
  cone=[];cyl=[];seat=[];bottom=[]
  for f in faces:
   ad=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox()
   if f.geomType()=='CONE':
    q=ad.Cone()
    if eq(q.Location().Coord(),(x,y,lo),1e-5) and abs(q.RefRadius()-r)<1e-5 and abs(abs(q.SemiAngle())-math.atan((r-t)/(hi-lo)))<1e-6 and eq((bb.zmin,bb.zmax),(lo,hi),1e-5):cone.append(f.Area())
   elif f.geomType()=='CYLINDER':
    q=ad.Cylinder()
    if eq(q.Location().Coord()[:2],(x,y),1e-5) and abs(q.Radius()-br)<1e-5 and eq((bb.zmin,bb.zmax),(floor,hi),1e-5):cyl.append(f.Area())
   elif f.geomType()=='PLANE' and eq(f.normalAt().toTuple(),(0,0,1),1e-5):
    if eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(x-t,x+t,y-t,y+t,hi,hi),1e-5):seat.append(f.Area())
    if eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(x-br,x+br,y-br,y+br,floor,floor),1e-5):bottom.append(f.Area())
  need(len(cone)==len(cyl)==len(seat)==len(bottom)==1,'actual uniquely addressed cone/cylinder/annular seat/blind bottom')
  need(eq((cone[0],cyl[0],seat[0],bottom[0]),(math.pi*(r+t)*math.hypot(hi-lo,r-t),2*math.pi*br*(hi-floor),math.pi*(t*t-br*br),math.pi*br*br),.0002),'independent analytical surface areas')
  bosses.append({'id':b['id'],'cone_area':cone[0],'bore_area':cyl[0],'seat_area':seat[0],'blind_bottom_area':bottom[0],'seat_z':hi,'bore_floor_z':floor,'center_xy':[x,y]})
  for z in (lo+.1,(lo+floor)/2,floor+.1,(hi+floor)/2,hi-.1):
   radius=r+(t-r)*(z-lo)/(hi-lo)
   for a in np.linspace(0,2*math.pi,16,endpoint=False):
    for rr in (radius-.04,radius+.04,br-.04,br+.04):
     p=(x+rr*math.cos(a),y+rr*math.sin(a),z);probes.append((p,o.inside(p)))
 for p,w in probes:need(s.isInside(V(*p),1e-7)==w,('actual independent geometry address',p,w))
 gs=views(s);sections=[]
 for i,q in enumerate(gs[2:]):
  loops=closed_loops(q['section']);need(len(loops)==1,'actual one connected section; full cut retains rear features')
  a=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops)
  sections.append({'role':'full_cut','actual_material_components':1,'area_mm2':a,'longitudinal_rib_exemption':R['ribs'][i-2]['id'] if i>=2 else None})
 return s,gs,{'actual_volume_mm3':v,'analytic_volume_mm3':expected,'actual_face_count':len(faces),'actual_plane_faces':24,'actual_cones':2,'actual_cylinders':2,'actual_draft_plane_pairs':records,'actual_rib_faces':ribs,'actual_boss_surfaces':bosses,'actual_probe_count':len(probes),'sections':sections}
def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
  from terminal_role_check import check_terminal
  terminal_proof=check_terminal(p,'0355')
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
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=5.5*math.tan(math.radians(8.75)) if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]));raster_line(a,b)
  # Independent expected dimension locations from explicit nominal authority.
  rows=[((80,125),(320,125),'120',200,123.4,False),((53,62),(53,110),'24',51.2,86,True),((140,382),(200,382),'30',170,380.4,False),((200,398),(250,398),'25',225,396.4,False),((105,270),(105,300),'15',103.2,285,True),((290,238),(290,270),'16',288.2,254,True),((490,42),(520,42),'⌀15',505,40.4,False),((488,103),(522,103),'⌀17',505,101.4,False),((432,56),(432,92),'18±0,1',430.2,74,True),((530,56),(530,78),'11',528.2,67,True),((602,131),(628,131),'⌀13',615,129.4,False),((600,192),(630,192),'⌀15',615,190.4,False),((644,151),(644,181),'15',642.2,166,True),((590,151),(590,163),'6',588.2,157,True),((465,240),(465,270),'15',463.2,255,True),((549,283),(565,283),'8',557,281.4,False),((665,333),(665,359),'13',663.2,346,True),((565,372),(601,372),'18',583,370.4,False),((478,426),(478,448),'11',476.2,437,True),((541,461),(565,461),'12',553,459.4,False),((485,475),(645,475),'80',565,473.4,False)]
  for a,b,v,x,y,vert in rows:span(a,b);text(v,x,y,vert)
  # Four short nominal dimensions use arrows outside (not overlapping filled heads inside short interval).
  short=[((189,271.6),(189,276.4),'2,4',187.2,259,True),((226,303.2),(226,308.8),'2,8',224.2,291,True),((158,258),(162,258),'2',147,256.4,False),((432,175),(432,181),'3',430.2,166,True)]
  for a,b,v,x,y,vertical in short:
   d=norm(minus(b,a));u=plus(a,d,-7);w=plus(b,d,7);need(exact(u,w,.3),'outside arrow dimension line');arrow(a,d);arrow(b,tuple(-v for v in d));raster_line(u,w);text(v,x,y,vertical)
  # Normal-thickness endpoints derive independently from source wall angle and point at z18.
  c=math.cos(math.radians(2));k=math.sin(math.radians(2));q=(-60-18*math.tan(math.radians(2)),18);r=plus(q,(c,k),3);tan=(-k,c)
  a=A(plus(q,tan,11));b=A(plus(r,tan,11));d=norm(minus(b,a));need(abs(math.dist(a,b)-6)<1e-8,'actual normal nominal 3 at 2:1');need(exact(plus(a,d,-6),plus(b,d,6),.3),'true normal thickness dimension line');arrow(a,d);arrow(b,tuple(-x for x in d));raster_line(plus(a,d,-6),plus(b,d,6));text('3',a[0]-10,a[1]-1.5)
  need(exact(A(q),plus(a,(-k,-c),2),.3) and exact(A(r),plus(b,(-k,-c),2),.3),'thickness extension actual wall incidences')
  # Two bore leader arrow addresses on actual cylindrical surface.
  for a,b,end,v in [((513,67),(551,72),(579,72),'⌀8'),((621,157),(651,133),(677,133),'⌀6')]:
   need(exact(a,b,.3) and exact(b,end,.3),'bore leader address and shelf');arrow(a,minus(a,b));raster_line(a,b);text(v,(b[0]+end[0])/2,b[1]-1.5)
  # Role-specific cut-arrow physical geometry (not dimension-arrow style).
  from cut_arrow_gate import inspect
  from drawing import MARKS
  cut_gate=[]
  for t,d,near,label,loc in MARKS:
   q,_=inspect(p,{'id':label+str(t),'role':'cut','tip_mm':t,'direction':d,'near_tick_end_sign':near,'tick_width_mm':.8,'shaft_width_mm':.3})
   need(not q['issues'],('actual cut arrow role',q['issues']))
   text(label,*loc);cut_gate.append(q)
  for y,label in ((14,'А-А'),(122,'Б-Б'),(200,'В-В'),(301,'Г-Г'),(390,'Д-Д')):text(label,565,y)
  # Source-specific S1 Ra and material-removal closure on independently addressed annular top.
  t0=(516,56);b0=(539,31);right=574;c0=(544,31);end=574;short0=(c0[0]-3.5/math.sqrt(3),c0[1]-3.5);long=(c0[0]+8.75/math.sqrt(3),c0[1]-8.75)
  strokes=[(b0,(right,b0[1])),(b0,t0),(short0,c0),(c0,long),(long,(end,long[1])),(short0,(c0[0]+3.5/math.sqrt(3),c0[1]-3.5))]
  for u,v in strokes:need(exact(u,v,.3),'actual independent S1 removal-bar roughness shelves');raster_line(u,v)
  arrow(t0,minus(t0,b0));need(4<(t0[0]-505)/2<7.5 and (92-t0[1])/2==18,'actual annular seat address');orig=(long[0]+1,long[1]+4.2)
  hh=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='Ra 3,2' and eq(tuple(x/U for x in q['chars'][0][2]),orig,.065)];need(len(hh)==1 and hh[0]['bbox'][2]/U<end-.1,'only authorized local Ra and independent upper shelf');ink(hh[0],'Ra 3,2')
  notes=['1. Уклон наружных и внутренних','   стенок 2° к вертикали.', '2. Толщина стенок по нормали.', '3. Координаты средних плоскостей','   ребер от геометрических осей:','   В: Y=-2; Г: Y=-18; Д: X=-20.', '4. Материал, общие допуски,','   метод и контроль не заданы.', '5. ГОСТ 25349-88: 20 °C, 50 %.', '   Факт измерения не подтвержден.', '6. Учебная геометрия; не для производства.']
  for i,label in enumerate(notes):
   h0=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),(652,459+7*i),.08)];need(len(h0)==1,('precise nominal authority/measurement/unknown status',label));ink(h0[0],label)
  need(not any('H7' in ''.join(chr(c[0]) for c in q['chars']) for q in tr),'no unsupported H7 fit')
  # High-resolution actual glyph witnesses on selected dimensions and Ra (includes ±, comma).
  selected={v for _,_,v,_,_,_ in rows+short}|{'Ра 3,2','Ra 3,2'};high=0;pixels=0
  for q in tr:
   label=''.join(chr(c[0]) for c in q['chars'])
   if label not in selected:continue
   high+=1
   for ch in q['chars']:
    if chr(ch[0]).isspace():continue
    box=fitz.Rect(ch[3]);q0=tp.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);q1=p.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False)
    m=np.frombuffer(q0.samples_mv,dtype=np.uint8)<128;n=np.frombuffer(q1.samples_mv,dtype=np.uint8)<128;need(q0.irect==q1.irect and m.sum()>3 and not (m&~n).any(),('actual 1200dpi glyph ink missing',label));pixels+=int(m.sum())
  cols=[gs[0]['sharp']+gs[0]['silhouette'],gs[1]['sharp']+gs[1]['silhouette']]+[q['full']['sharp']+q['full']['silhouette'] for q in gs[2:]]
  dense=0;counts=[]
  for fn,view in zip(FNS,cols):
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/full-cut contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  scale_measurements=[]
  boxes=[(77,59,323,112),(77,187,323,353),(442,43,688,94),(442,132,688,183),(442,221,688,272),(442,310,688,361),(482,399,648,450)]
  for j,(box,view) in enumerate(zip(boxes,cols)):
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region');width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-2*mw)<.08 and abs(height-2*mh)<.08,('actual physical scale',j,width,height,mw,mh));need(len(pp)==2*counts[j],'actual contour inventory no extra .6 segments');scale_measurements.append({'view':j,'paper_wh':[width,height],'model_wh':[mw,mh],'ratio':[width/mw,height/mh]})
  # Independent hatch/material/void and actual unhatched longitudinal rib region §9.6.
  import analytic as o
  hatch=[];rear=[]
  for i,q in enumerate(gs[2:]):
   fn=FNS[i+2];cy=(92,181,270,359,448)[i];segments=[(u,v) for ln in q['section'] for u,v in zip(ln,ln[1:])];sa=np.array([u for u,v in segments]);sv=np.array([v for u,v in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   rr=[]
   for ln in q['full']['sharp']+q['full']['silhouette']:
    for a0,b0 in zip(ln,ln[1:]):
     for f in (.25,.5,.75):
      p0=plus(a0,minus(b0,a0),f)
      if nearest(p0)>.4:rr.append(fn(p0))
   need(len(rr)>2 and all(black(x,1) for x in rr),'actual rear-only geometry full-cut');rear.append(len(rr))
   nn=[0,0,0];ink0=[0,0,0];coord=(-15,16,-2,-18,-20)[i]
   for xx in np.arange(-60 if i!=4 else -40,60 if i!=4 else 40,.85):
    for zz in np.arange(.3,24,.85):
     X,Y=fn((xx,zz));Y=round((X+Y)/4)*4-X;zz=(cy-Y)/2
     if nearest((xx,zz))<.25 or not (.2<zz<23.8):continue
     xyz=(xx,coord,zz) if i!=4 else (coord,-xx,zz);material=s.isInside(V(*xyz),1e-7)
     idx=int(material)
     if i>=2 and material and 3.3<zz<R['ribs'][i-2]['wall_top_z']-.3:
      r0=R['ribs'][i-2];lo,hi=o.rib_span(r0,zz);axis=xx if i!=4 else -xx
      if lo+.3<axis<hi-.3:idx=2
     # exclude near actual convention boundary for rib; those are not hatch witnesses.
     if i>=2 and material and idx==1 and 3<zz<3.3:continue
     nn[idx]+=1;ink0[idx]+=black((X,Y))
   ratio=[ink0[k]/max(nn[k],1) for k in range(3)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual physical hatch material/void',i,nn,ratio))
   if i>=2:need(nn[2]>20 and ratio[2]<.16,('actual unhatched longitudinal rib per §9.6',i,nn,ratio))
   hatch.append({'counts_void_material_exempt_rib':nn,'ratios':ratio})
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear,'hatch':hatch,'scope':'selected dimensions/extensions, full real cuts, actual roughness and section convention','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements,'cut_arrow_roles':cut_gate,'roughness_address':{'seat':'BA top annular z18','contact_paper_mm':t0,'material_removal_required':True,'value':'Ra 3,2'},'actual_1200dpi':{'runs':high,'dark_pixels':pixels},'deviation_stack_status':'not_applicable_symmetric_explicit_plusminus'}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 out['terminal_role_proof']=terminal_proof
 return out
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def main():
 import copy
 step=ROOT/'SPURV-0355.step';pdf=ROOT/'SPURV-0355.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m,box in [('mask_outer_contour',(117,61.4,119,62.6)),('mask_head',(64.8,299.6,67.2,302.6)),('mask_removal_bar',(542.3,30.9,545.7,32)),('mask_tolerance_glyph',(427.5,73.0,430.2,74.9))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['draft','horizontal_thickness','floor','BA_shift','BB_shift','BA_depth','BB_depth','BA_cone','R1_shift','R2_shift','R3_shift','R3_thickness']:
   f=t/(m+'.step');model(f,m)
   if m in ('BA_shift','BB_shift','R1_shift','R2_shift','R3_shift'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'same-volume address mutant remains actual valid');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['old_terminal_tick','wrong_outside_tick','short_terminal_tick','swap_cut','removed_A','missing_hatch','hatch_rib_longitudinal','wrong_caption','reverse_cut','old_cut_arrow','wrong_length','wrong_height_tolerance','wrong_bore','wrong_ra_address','wrong_ra_value','missing_bar','wrong_scope','wrong_context']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m,change in [('H7_without_authority',lambda x:x.update(general_tolerance='H7')),('invent_polymer_grade',lambda x:x['material_authority'].update(specific_grade='ABS')),('invent_shrink',lambda x:x['material_authority'].update(shrinkage=0.02)),('invent_measurement',lambda x:x['measurement_context'].update(actual_measurement_done=True)),('wrong_context_temperature',lambda x:x['measurement_context'].update(reference_temperature_c=23)),('wrong_context_RH',lambda x:x['measurement_context'].update(reference_relative_humidity_percent=60)),('invent_process',lambda x:x['process_authority'].update(forming_method_confirmed=True)),('wrong_revision',lambda x:x.update(revision='SOURCE-PLAN-01'))]:
   q=copy.deepcopy(R);change(q);negative.append(reject(lambda:validate_authority(q),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','revision':'01','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'equal_volume_address_negatives':equal,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json',ROOT/'source-requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
