from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from section_geometry import closed_loops
from centerlines import check_cross,check_raster_cross
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='8f0f32e9e47cceb66a366731f762f8446bc01121916eb991b2e6b4061b5a566b'
S3=math.sqrt(3)
P0=(0,0,0);P1=(35,0,0);P2=(60,25,0);P3=(60,70,0);P4=(60,70+9*S3,9);P5=(60,85+9*S3,9+15*S3)
T0=(1,0,0);T1=(0,1,0);T2=(0,.5,S3/2)
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def material(x,y,z):
 r=math.hypot(y,z)
 if 0<x<35 and 4<r<6:return True
 a=math.degrees(math.atan2(y-25,x-35));r=math.hypot(math.hypot(x-35,y-25)-25,z)
 if -90<a<0 and 4<r<6:return True
 if 25<y<70 and 4<math.hypot(x-60,z)<6:return True
 a=math.degrees(math.atan2(z-18,y-70));r=math.hypot(math.hypot(y-70,z-18)-18,x-60)
 if -90<a<-30 and 4<r<6:return True
 v=(x-60,y-P4[1],z-9);t=dot(v,T2);r=math.sqrt(max(0,dot(v,v)-t*t))
 return 0<t<30 and 4<r<6
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH,'authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==12,'one valid body 12 analytic faces')
 length=35+25*math.pi/2+45+18*math.pi/3+30;volume=20*math.pi*length
 props=GProp_GProps();er=BRepGProp.VolumePropertiesGK_s(s.wrapped,props,1e-10,True,False,False,False,False);need(abs(volume-props.Mass())<2e-6 and er<1e-7,'analytic scalar volume')
 cylinders=[];tori=[];planes=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cylinders.append((c.Radius(),*c.Location().Coord(),*c.Axis().Direction().Coord(),f.Area()))
  elif f.geomType()=='TORUS':
   t=a.Torus();tori.append((t.MajorRadius(),t.MinorRadius(),*t.Location().Coord(),*t.Axis().Direction().Coord(),f.Area()))
  else:
   need(f.geomType()=='PLANE','actual analytic faces');planes.append((f.Center().toTuple(),f.normalAt().toTuple(),f.Area()))
 exp=[(r,*p,*t,2*math.pi*r*l) for r in (4,6) for p,t,l in ((P0,T0,35),(P2,T1,45),(P4,T2,30))]
 need(len(cylinders)==6 and all(any(eq(a,b) for a in cylinders) for b in exp),'six actual local cylinder axes, lengths and radii')
 exp_t=[(R0,r,*p,*axis,2*math.pi*r*R0*angle) for r in (4,6) for R0,p,axis,angle in ((25,(35,25,0),(0,0,-1),math.pi/2),(18,(60,70,18),(-1,0,0),math.pi/3))]
 need(len(tori)==4 and all(any(eq(a,b) for a in tori) for b in exp_t),'four actual torus major/minor radii, centers, plane normals and angle areas')
 need(abs(dot(tori[0][5:8],next(t[5:8] for t in tori if t[0]!=tori[0][0])))<1e-8,'perpendicular actual bend planes')
 need(len(planes)==2 and any(eq(x,P0) and eq(n,(-1,0,0)) and abs(a-20*math.pi)<1e-6 for x,n,a in planes) and any(eq(x,P5) and eq(n,T2) and abs(a-20*math.pi)<1e-6 for x,n,a in planes),'two actual normal annular ends')
 # Each circular joint may be split into several exact OCC arcs. Group by physical center and sum actual circumference.
 stations=[(P0,T0),(P1,T0),(P2,T1),(P3,T1),(P4,T2),(P5,T2)];seams=[]
 for p,t in stations:
  for rad in (4,6):
   hits=[]
   for e in s.Edges():
    if e.geomType()!='CIRCLE':continue
    c=BRepAdaptor_Curve(e.wrapped).Circle()
    if abs(c.Radius()-rad)<1e-6 and eq(c.Location().Coord(),p) and abs(dot(c.Axis().Direction().Coord(),t))>1-1e-9:hits.append(e.Length())
   need(hits and abs(sum(hits)-2*math.pi*rad)<1e-6,'true tangent/end ring circumference')
   seams.append({'center_mm':p,'axis':t,'radius_mm':rad,'actual_arc_count':len(hits),'circumference_mm':sum(hits)})
 # Actual analytic radial normals at tangent endpoints of both bends are collinear with join circle planes.
 for p,t,c0,n in ((P1,T0,(35,25,0),(0,0,1)),(P2,T1,(35,25,0),(0,0,1)),(P3,T1,(60,70,18),(1,0,0)),(P4,T2,(60,70,18),(1,0,0))):
  radial=tuple(x-y for x,y in zip(p,c0));need(abs(dot(radial,t))<1e-6 and abs(dot(n,t))<1e-8 and abs(dot(n,radial))<1e-6,'tangent join from actual cylinder and torus axes')
 # Independent material/void classifier and local normal stations on all five path parts.
 def basis_straight(p,t,u,v,l):
  for z in np.linspace(.3,l-.3,9):yield (tuple(x+z*y for x,y in zip(p,t)),u,v)
 def bend_stations(R0,c,axis_kind,a,b):
  for th in np.linspace(a+.7,b-.7,13):
   q=math.radians(th)
   if axis_kind=='Z':yield ((c[0]+R0*math.cos(q),c[1]+R0*math.sin(q),c[2]),(math.cos(q),math.sin(q),0),(0,0,1))
   else:yield ((c[0],c[1]+R0*math.cos(q),c[2]+R0*math.sin(q)),(0,math.cos(q),math.sin(q)),(1,0,0))
 groups=[list(basis_straight(P0,T0,(0,1,0),(0,0,1),35)),list(bend_stations(25,(35,25,0),'Z',-90,0)),list(basis_straight(P2,T1,(1,0,0),(0,0,1),45)),list(bend_stations(18,(60,70,18),'X',-90,-30)),list(basis_straight(P4,T2,(1,0,0),(0,S3/2,-.5),30))]
 counts={};nprobes=0;void=0
 for i,grp in enumerate(groups,1):
  cnt=0
  for c,u,v in grp:
   need(not s.isInside(V(*c),1e-6),'actual continuous centerline void');void+=1
   for th in range(0,360,15):
    a=math.radians(th);n=tuple(x*math.cos(a)+y*math.sin(a) for x,y in zip(u,v))
    for rad,expected in ((3.75,False),(4.25,True),(5,True),(5.75,True),(6.25,False)):
     p=tuple(x+rad*y for x,y in zip(c,n));need(material(*p)==expected and s.isInside(V(*p),1e-6)==expected,'actual normal thickness each local cylindrical/torus station');cnt+=1
  counts[str(i)]=cnt;nprobes+=cnt
 # Ensure passage stays open through tangent joins and each physical normal end.
 path_void=[]
 for p,t in stations:
  if p in (P0,P5):continue
  for off in (-.15,0,.15):path_void.append(tuple(x+off*y for x,y in zip(p,t)))
 for p,t,u,v in ((P0,T0,(0,1,0),(0,0,1)),(P5,T2,(1,0,0),(0,S3/2,-.5))):
  sign=1 if p==P0 else -1
  for a in range(0,360,45):
   aa=math.radians(a);n=tuple(x*math.cos(aa)+y*math.sin(aa) for x,y in zip(u,v))
   for rad,expected in ((0,False),(3.8,False),(5,True)):
    q=tuple(x+.2*sign*y+rad*z for x,y,z in zip(p,t,n));need(s.isInside(V(*q),1e-6)==expected,'actual annular open end material/void')
   q=tuple(x-.2*sign*y+5*z for x,y,z in zip(p,t,n));need(not s.isInside(V(*q),1e-6),'no material beyond normal end')
 need(all(not s.isInside(V(*q),1e-6) for q in path_void),'continuous bore at actual tangent joins')
 # Actual arbitrary-plane normal sections: exact concentric circles, not projected ellipse or drawn substitute.
 gs=views(s);measured=[]
 spec=[((15,0,0),T0),((60,79,18-9*S3),(0,S3/2,.5)),((60,P4[1]+7.5,9+7.5*S3),T2)]
 for g,(p,n) in zip(gs[3:],spec):
  need(eq(g['origin'],p) and eq(g['normal'],n),'actual requested section origin and normal')
  edges=g['actual_edges'];need(len(edges)==2 and all(e.geomType()=='CIRCLE' for e in edges),'two actual exact circle intersections')
  radii=[]
  for e in edges:
   c=BRepAdaptor_Curve(e.wrapped).Circle();need(eq(c.Location().Coord(),p) and abs(dot(c.Axis().Direction().Coord(),n))>1-1e-9,'actual concentric circle section axis and center')
   radii.append(c.Radius());need(abs(e.Length()-2*math.pi*c.Radius())<1e-6,'actual complete circles')
  need(eq(sorted(radii),(4,6)),'equal section true normal radii at all 3 sites')
  loops=closed_loops(g['section']);need(len(loops)==2,'outer and nested inner ring, not 2 islands')
  areas=sorted(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(poly,poly[1:])))/2 for poly in loops)
  need(abs((areas[1]-areas[0])-20*math.pi)<.03,'independent normal annular area')
  # Concentric nested exact circular boundaries define ONE connected material component.
  measured.append({'origin_mm':p,'normal':n,'actual_circle_radii_mm':sorted(radii),'material_components':1,'boundary_loops':2,'analytic_area_mm2':20*math.pi,'sampled_area_mm2':areas[1]-areas[0]})
 return s,gs,{'faces':12,'analytic_volume_mm3':volume,'adaptive_imported_volume_mm3':props.Mass(),'centerline_length_mm_reference':length,'actual_cylinder_addresses':6,'actual_torus_addresses':4,'actual_tangent_and_end_ring_groups':seams,'bend_planes_dihedral_deg':90,'normal_thickness_witnesses':nprobes,'normal_probe_counts_by_path_part':counts,'connected_centerline_void_witnesses':void+len(path_void),'open_normal_end_witnesses':64,'equal_actual_normal_sections':measured}
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0286',name='Трубка пространственно изогнутая',scale='2:1',material='',revision='01',blank_organization=True)
 aux=check_aux(p,'СПУРВ.0286');lines=[];arrows=[];curves=[]
 for dr in p.get_drawings():
  width=(dr.get('width') or 0)/U;pts=[]
  for it in dr['items']:
   if it[0]=='l':
    a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
   elif it[0]=='c':curves.append((tuple(tuple(v/U for v in x) for x in it[1:]),width))
  if dr['type']=='f' and pts:arrows.append(pts)
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 def arr(t,d,big=False):
  dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
  h=5.5 if big else 2.7;w=.85 if big else .55;base=(t[0]-dx*h,t[1]-dy*h);exp=[t,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)]
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
 def leader(t,e,end):
  need(exact(t,e,.30) and exact(e,end,.30),'leader anchor');arr(t,(t[0]-e[0],t[1]-e[1]))
 pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=2):
  x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 F=lambda q:(400+2*q[0],140-2*q[1]);D=lambda q:(100+2*q[0],140-2*q[1]);T=lambda q:(400+2*q[0],390-2*q[1]);A=lambda q:(680+5*q[0],210-5*q[1])
 f,g,t,a,b,c=gs;counts=[]
 for fn,rows in ((F,f['sharp']+f['silhouette']),(D,g['sharp']+g['silhouette']),(T,t['sharp']+t['silhouette']),(A,a['section'])):
  n=0
  for row in rows:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);need(exact(q,r,.6),('native CAD contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
  counts.append(n)
 # Three same-letter section stations, true normal direction including oblique sources.
 for yy in (122,158):
  need(exact((430,yy-5),(430,yy+5),.8) and exact((443,yy),(430,yy),.30),'actual straight normal source');arr((430,yy),(-1,0),True)
 Bp=D((79,18-9*S3));Cp=D((P4[1]+7.5,9+7.5*S3))
 for ctr,th in ((Bp,30),(Cp,60)):
  e=(math.sin(math.radians(th)),math.cos(math.radians(th)));v=(-math.cos(math.radians(th)),math.sin(math.radians(th)))
  for sg in (-1,1):
   x,y=ctr[0]+18*sg*e[0],ctr[1]+18*sg*e[1]
   need(exact((x-5*e[0],y-5*e[1]),(x+5*e[0],y+5*e[1]),.8) and exact((x-13*v[0],y-13*v[1]),(x,y),.30),'actual oblique normal source');arr((x,y),v,True)
 # Real circular section plotted once under §7.7; no duplicate circles in blank area.
 for q in ((650,330),(710,330),(680,300),(680,360)):
  need(not black(q,1),'duplicate of identical section forbidden')
 # Dimensional anchors and arrows. True tangent endpoints on the axis.
 for q,r in [((400,420),(470,420)),((550,250),(550,340)),((650,255),(710,255))]:
  need(exact(q,r,.30),'actual dimension span');arr(q,(q[0]-r[0],q[1]-r[1]));arr(r,(r[0]-q[0],r[1]-q[1]))
 for q,r in [((400,390),(400,422)),((470,390),(470,422)),((520,250),(552,250)),((520,340),(552,340)),((650,210),(650,257)),((710,210),(710,257)),((700,210),(700,162)),((710,210),(710,162)),((695,164),(715,164))]:need(exact(q,r,.30),'actual extension origin')
 arr((700,164),(1,0));arr((710,164),(-1,0))
 q=D((P4[1],P4[2]));r=D((P5[1],P5[2]));u=(.5,-S3/2);n=(S3/2,.5)
 qa=(q[0]+35*n[0],q[1]+35*n[1]);ra=(r[0]+35*n[0],r[1]+35*n[1])
 need(exact(qa,ra,.30) and abs(math.dist(qa,ra)-60)<1e-6,'actual inclined true straight length')
 need(exact(q,(qa[0]+2*n[0],qa[1]+2*n[1]),.30) and exact(r,(ra[0]+2*n[0],ra[1]+2*n[1]),.30),'inclined dimension extensions normal to axis')
 arr(qa,(-u[0],-u[1]));arr(ra,u)
 def pol(c,r,a):return (c[0]+r*math.cos(math.radians(a)),c[1]-r*math.sin(math.radians(a)))
 c1=T((35,25));c2=D((70,18))
 tip=pol(c1,50,-45);el=(523.033008588991,393.033008588991);leader(tip,el,(560,el[1]))
 e=(c2[0]-22*math.cos(math.radians(-78)),c2[1]+22*math.sin(math.radians(-78)));leader(pol(c2,36,-78),e,(e[0]-35,e[1]))
 # Actual angle arcs and projected curved axes; validate explicit dash-dot arc intervals by measured PDF endpoints.
 def intervals(center,r,a,b):
  out=[]
  for cc,w in curves:
   if abs(w-.30)>.004:continue
   p0,p1=cc[0],cc[-1]
   if not all(abs(math.dist(q,center)-r)<.04 for q in (p0,p1)):continue
   aa=[math.degrees(math.atan2(-(q[1]-center[1]),q[0]-center[0])) for q in (p0,p1)]
   lo,hi=sorted(aa)
   if a-.05<=lo<hi<=b+.05:out.append((lo,hi))
  return sorted(out)
 for ctr,radius,a0,b0 in ((c1,30,-90,0),(c2,65,-90,-30)):
  iv=intervals(ctr,radius,a0,b0);need(iv and abs(iv[0][0]-a0)<.03 and abs(iv[-1][1]-b0)<.03 and all(abs(u[1]-v[0])<.03 for u,v in zip(iv,iv[1:])),'actual angular dimension arc')
  for th,sgn in ((a0,-1),(b0,1)):
   a1=math.radians(th);arr(pol(ctr,radius,th),(-sgn*math.sin(a1),-sgn*math.cos(a1)))
 need(exact(c1,pol(c1,33,-90),.30) and exact(c1,pol(c1,33,0),.30),'first true angular radial extension')
 need(exact(pol(c2,36,-90),pol(c2,68,-90),.30),'second angular radial extension from axis');need(math.dist(q,pol(c2,36,-30))<1e-6,'shared radial extension from true tangent')
 arcstats=[]
 for ctr,radius,a0,b0 in ((c1,50,-90,0),(c2,36,-90,-30)):
  iv=intervals(ctr,radius,a0,b0);need(len(iv)>=5 and abs(iv[0][0]-a0)<.03 and abs(iv[-1][1]-b0)<.03,'curved centerline must be dash-dot, not continuous')
  lengths=[radius*math.radians(h-l) for l,h in iv];gaps=[radius*math.radians(v[0]-u[1]) for u,v in zip(iv,iv[1:])]
  need(all(abs(v-1.5)<.05 for v in gaps) and all((abs(v-1.2)<.05 if k%2 else 2.4<v<15.2) for k,v in enumerate(lengths)),'actual measured long/short/gap curved axis pattern')
  need(all(black(pol(ctr,radius,(l+h)/2)) for l,h in iv),'actual visible curved axis strokes')
  white=sum(not black(pol(ctr,radius,(u[1]+v[0])/2),1) for u,v in zip(iv,iv[1:]))
  need(white>=len(gaps)-2,'actual curved axis gaps physically white except legitimate crossings')
  arcstats.append({'radius_paper_mm':radius,'stroke_count':len(iv),'measured_stroke_lengths_mm':lengths,'measured_gap_lengths_mm':gaps,'visible_white_gap_count':white})
 # Straight input axis is a real thin dash-dot line, not solid or omitted, independent measured intervals.
 st=[]
 for q,r,w in lines:
  if abs(w-.30)<.004 and abs(q[1]-390)<.02 and abs(r[1]-390)<.02 and 393.9<=min(q[0],r[0]) and max(q[0],r[0])<=470.1:st.append(tuple(sorted((q[0],r[0]))))
 st=sorted(set(st));need(len(st)>=5 and abs(st[0][0]-394)<.05 and abs(st[-1][1]-470)<.05,'actual straight axis strokes')
 need(all(abs(v[0]-u[1]-1.5)<.05 for u,v in zip(st,st[1:])),'actual straight axis gaps')
 need(all(black(((l+h)/2,390)) for l,h in st),'actual straight axis ink')
 cross=check_cross(p,(680,210));need(check_raster_cross(p,(680,210)),'physical representative section center crossing')
 traces=p.get_texttrace()
 def traced(tx,xy,baseline=False,angle=None):
  hits=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
  need(len(hits)==1,('addressed text',tx,xy));x0,y0,x1,y1=[round(v*5) for v in hits[0]['bbox']];need(int((im[y0:y1+1,x0:x1+1]<90).sum())>12,('visible glyph ink',tx,xy))
  if angle is not None:need(eq(hits[0]['dir'],(math.cos(math.radians(angle)),-math.sin(math.radians(angle))),.002),'actual rotated dimension text')
  return hits[0]
 targets=[('А-А (5:1)',(680,149.197),None),('35±0,2',(435,417.499),None),('45±0,2',(547.298,295),None),('30±0,2',(314.322,112.268),60),('R25±0,2',(541.517,390.632),None),('R18±0,2',(217.927,80.079),None),('90°±1°',(479.761,360.935),25),('60°±1°',(266.998,167.606),23),('⌀12±0,1',(680,252.499),None),('2±0,1',(705,161.099),None),('⌀8 мм*',(680,270.099),None)]
 for tx,xy,ang in targets:traced(tx,xy,angle=ang)
 for xy in [(451,122.197),(451,158.197),(247,103.197),(283,172.197),(264,70.197),(312,101.197)]:traced('А',xy)
 need(sum(1 for r in traces if '(5:1)' in ''.join(chr(c[0]) for c in r['chars']))==1,'one common section title under §7.7')
 roughtip=F((0,3));el=(369,102)
 need(exact(roughtip,el,.30),'actual end face Ra address');arr(roughtip,(roughtip[0]-el[0],roughtip[1]-el[1]));x,y=el;traced('Ra 3,2',(x+5,y-2.7),True)
 for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'physical Ra mark')
 # True annular hatch on one common section: connected material; interior bore white.
 hc=vc=0
 for th in range(5,360,10):
  a0=math.radians(th)
  for rad in (4.6,5.4):
   xx,yy=A((rad*math.cos(a0),rad*math.sin(a0)));yy=4*round((xx+yy)/4)-xx
   if 4.25<math.hypot((xx-680)/5,(210-yy)/5)<5.75:
    need(black((xx,yy)),('actual annulus material hatch',xx,yy));hc+=1
 for x,y in ((-2,-2),(-2,2),(2,-2),(2,2),(-1,2.4),(1,-2.4)):
  xx,yy=A((x,y));yy=4*round((xx+yy)/4)-xx
  need(not black((xx,yy),1),'actual annular through bore unhatched');vc+=1
 need(hc>40 and vc==6,'actual hatch coverage')
 cols=[45,75,132,189,246,350]
 data=[('Точка','X','Y','Z','Положение'),('0','0','0','0','Начало трубы'),('1','35','0','0','Начало гиба 1'),('2','60','25','0','Конец гиба 1'),('3','60','70','0','Начало гиба 2'),('4','60','85,588','9','Конец гиба 2'),('5','60','100,588','34,981','Конец трубы')]
 for i,row in enumerate(data):
  for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,286.099+11*i))
 for i in range(8):need(exact((45,280+11*i),(350,280+11*i),.30),'reference table row')
 for x in cols:need(exact((x,280),(x,357),.30),'reference table column')
 for i,tx in enumerate(['Три одинаковых сечения А-А:','15 мм от начала прямого участка 1.','30° от начала гиба 2.','15 мм от начала прямого участка 3.','Система правая; 0 — центр начального торца.','X — вдоль участка 1, Y — вдоль 2; Z = X×Y.']):traced(tx,(45,376+9*i),True)
 notes=['1. R и длины прямых участков — по оси.','2. Гиб 1 в плоскости XY, гиб 2 в плоскости','   YZ при X=60 мм*. Угол между','   плоскостями гибов 90°±1°.','3. Толщина стенки задана по нормали.','4. Торцы одинаковые, плоские, Ra 3,2.','   Остальные поверхности не нормированы.','5. * Размеры для справок; координаты округлены.','6. Материал, технология и развёртка не заданы.','7. Учебный лист. Не для производства.']
 for i,tx in enumerate(notes):
  r=traced(tx,(652,444+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
 return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'actual_normal_section_display_count':1,'actual_normal_planes_marked':3,'curved_axis_patterns':arcstats,'straight_axis_strokes':len(st),'representative_center_cross':cross,'addressed_dimension_and_view_text_count':len(targets),'hatch_witnesses':hc,'annular_void_witnesses':vc,'addressed_reference_table_cells':35,'addressed_end_Ra':1,'auxiliary':aux}
def main():
 from glyph_audit import review_layer_pair
 step=ROOT/'SPURV-0286.step';pdf=ROOT/'SPURV-0286.pdf';solid,gs,m=check_model(step);p=check_pdf(pdf,solid,gs)
 glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
 if '--light' in sys.argv:print(m,p,glyph);return
 ms=['length1','length2','length3','radius1','radius2','angle1','angle2','mirror_second','plane_tilt','outer_d','wall_wrong','local_bend_wall','missing_end','gap_end','blocked_bore','extra_hole']
 pm=['thin_old','missing_hatch_A','wrong_normal_section','duplicate_section','duplicate_section_no_label','solid_axis_arc','reverse_B','wrong_section_label','wrong_length1','wrong_length2','wrong_length3','wrong_radius1','wrong_radius2','wrong_angle1','wrong_angle2','wrong_d','wrong_t','wrong_inner','wrong_end_ra','wrong_station_coord','swap_station','wrong_planes_note','wrong_thickness_note']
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
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390)),('masked_annular_contour',(677,179,684,181)),('masked_table_coord',(145,337,176,343)),('masked_angle_text',(258,160,276,173))]:
   f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,solid,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
 report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()
