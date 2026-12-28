import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from scipy.integrate import quad
from scipy.optimize import brentq
from geometry import cq,V,views,make_model,closed_loops,validate_authority
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t
def radius(a):return 28+3*math.sin(2*a+math.radians(20))
def check_model(path):
 validate_authority()
 s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType() for f in s.Faces())=={'PLANE':8,'CYLINDER':6,'EXTRUSION':2},'true surface classes')
 upper_area=6*quad(radius,math.radians(-80),math.radians(65),epsabs=1e-10)[0];lower_area=4*(16+20)*math.pi/2
 vol=math.pi*(60**2-10**2)*18-4*upper_area-5*lower_area
 need(abs(s.Volume()-vol)<.01,('analytic volume vs spline approximation',s.Volume(),vol))
 cyl=[];cfaces={}
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(f.wrapped).Cylinder();k=(round(c.Location().X()),round(c.Location().Y()),round(c.Radius()));cyl.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area()));cfaces[k]=f
 for cx,cy,r,h,angle in [(0,0,60,18,2*math.pi),(0,0,10,18,2*math.pi),(-32,4,14,5,math.pi/2),(-32,4,18,5,math.pi/2),(4,4,18,5,math.pi/2),(4,4,22,5,math.pi/2)]:
  need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],(cx,cy)) and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-r*h*angle)<1e-6 for q in cyl)==1,'true local circular wall or disk cylinder')
 seams=0
 for a,b in [((-32,4,14),(4,4,22)),((-32,4,18),(4,4,18))]:
  f,g=cfaces[a],cfaces[b];es=[e for e in f.Edges() if any(e.isSame(z) for z in g.Edges())]
  need(len(es)==1 and es[0].geomType()=='LINE' and abs(es[0].Length()-5)<1e-7,'actual shared tangent seam')
  for t in np.linspace(.05,.95,13):
   p=es[0].positionAt(float(t));need(abs(p.y-4)<1e-8 and f.normalAt(p).dot(g.normalAt(p))>1-1e-10,'actual tangent seam surface normals');seams+=1
 # Independently sample actual imported top/bottom spline boundary edges, no evaluation from builder.
 # Diagnostic geometric approximation bounds are not manufacturing tolerances.
 errs=[];tans=[];spline_edges=[]
 for e in s.Edges():
  if e.geomType()!='BSPLINE':continue
  p0,p1=e.startPoint(),e.endPoint()
  need(abs(p0.z-p1.z)<1e-7 and any(abs(p0.z-z)<1e-7 for z in (14,18)),'actual spline depth faces')
  points=[e.positionAt(float(i/400)) for i in range(401)]
  offsets=[];angles=[]
  for i,p in enumerate(points):
   a=math.atan2(p.y,p.x);r=math.hypot(p.x,p.y);off=3 if r-radius(a)>0 else -3;exp=radius(a)+off
   errs.append(abs(r-exp));offsets.append(off);angles.append(math.degrees(a))
   dr=6*math.cos(2*a+math.radians(20));v=V(dr*math.cos(a)-exp*math.sin(a),dr*math.sin(a)+exp*math.cos(a),0).normalized()
   tans.append(math.degrees(math.acos(min(1,abs(e.tangentAt(i/400).dot(v))))))
  need(len(set(offsets))==1 and abs(min(angles)+80)<1e-6 and abs(max(angles)-65)<1e-6,'upper distinct open sector endpoints and side')
  need(all((b-a)*(angles[-1]-angles[0])>0 for a,b in zip(angles,angles[1:])),'actual spline radial angle monotonic')
  spline_edges.append({'z_mm':p0.z,'radial_offset_mm':offsets[0],'angle_limits_deg':[min(angles),max(angles)],'samples':len(points)})
 need(len(spline_edges)==4 and {(round(e['z_mm']),e['radial_offset_mm']) for e in spline_edges}=={(14,-3),(14,3),(18,-3),(18,3)},'four independently observed spline edges')
 need(max(errs)<.00002 and max(tans)<.005,('diagnostic master law/spline error',max(errs),max(tans)))
 # Independent material predicate with explicit disjoint top and bottom depth intervals.
 def expected(x,y,z):
  r=math.hypot(x,y)
  if min(abs(r-60),abs(r-10),abs(z),abs(z-18),abs(z-5),abs(z-14))<.035:return None
  if not(10<r<60 and 0<z<18):return False
  a=math.atan2(y,x);ang=math.degrees(a);diff=abs(r-radius(a))-3
  if z>14 and -80<=ang<=65:
   if abs(diff)<.035 or min(abs(ang+80),abs(ang-65))<.035:return None
   if diff<0:return False
  if z<5:
   for cx,cy,rr,lo,hi in [(-32,4,16,-90,0),(4,4,20,90,180)]:
    th=math.degrees(math.atan2(y-cy,x-cx));dif=abs(math.hypot(x-cx,y-cy)-rr)-2
    if lo<=th<=hi:
     if abs(dif)<.035:return None
     if dif<0:return False
  return True
 cnt=Counter()
 def probe(x,y,z):
  e=expected(x,y,z)
  if e is None:return
  need(s.isInside(V(x,y,z),1e-7)==e,('material or void station',x,y,z,e));cnt['material' if e else 'void']+=1
 for x in range(-58,59,5):
  for y in range(-58,59,5):
   for z in (.3,4.8,5.2,9,13.8,14.2,17.8):probe(x+.24,y+.31,z)
 for ang in np.linspace(-79.5,64.5,40):
  a=math.radians(ang);rr=radius(a)
  for off in (-3.15,-2.85,0,2.85,3.15):
   for z in (13.8,14.2,17.8):probe((rr+off)*math.cos(a),(rr+off)*math.sin(a),z)
 for cx,cy,rr,lo,hi in [(-32,4,16,-90,0),(4,4,20,90,180)]:
  for ang in np.linspace(lo+.6,hi-.6,26):
   a=math.radians(ang)
   for off in (-2.15,-1.85,0,1.85,2.15):
    for z in (.2,4.8,5.2):probe(cx+(rr+off)*math.cos(a),cy+(rr+off)*math.sin(a),z)
 # Actual end walls and independent continuous material between opposite faces.
 for a in (-81,-79,64,66):
  t=math.radians(a);r=radius(t);need(s.isInside(V(r*math.cos(t),r*math.sin(t),16),1e-7)==(a not in(-79,64)),'actual upper open sector end')
 for x,y,e in [(-32.2,-12,True),(-31.8,-12,False),(3.8,24,False),(4.2,24,True),(-16,4,False)]:
  need(s.isInside(V(x,y,2),1e-7)==e,'actual lower open path end/seam')
 # Full cuts: analytical A radial plane, B y=4 tangent plane. Two material islands from bore, not false removed sections.
 gs=views(s);sections=[]
 q=math.sqrt(.5);need(eq(gs[3]['normal'],(q,-q,0)) and eq(gs[3]['origin'],(0,0,0)) and gs[4]['plane_coord_mm']==4,'true addressed section planes')
 basearea=(math.sqrt(60**2-4**2)-math.sqrt(10**2-4**2))*18
 def xcross(off):return brentq(lambda x:math.hypot(x,4)-radius(math.atan2(4,x))-off,20,40)
 for g,ar in [(gs[3],[876,900]),(gs[4],[basearea-20,basearea-4*(xcross(3)-xcross(-3))])]:
  aa=sorted(abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:])))/2 for l in closed_loops(g['section']))
  need(eq(aa,sorted(ar),.0002),('actual radial/normal section area',aa,ar));sections.append({'actual_areas_mm2':aa,'analytical_areas_mm2':sorted(ar),'material_islands':len(aa),'normal':g['normal']})
 return s,gs,{'faces':16,'actual_cylinders':cyl,'spline_edge_samples':spline_edges,'max_radial_master_error_mm':max(errs),'max_tangent_angle_error_deg':max(tans),'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'actual_tangent_shared_seam_normal_probes':seams,'material_void_witnesses':dict(cnt),'actual_section_areas':sections}

F=lambda q:(175+2*q[0],125-2*q[1]);T=lambda q:(175+2*q[0],300-2*q[1]);D=lambda q:(485+2*q[0],300-2*q[1]);A=lambda q:(440+2*q[0],125-2*q[1]);B=lambda q:(700+2*q[0],125-2*q[1])
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one sheet');verify_form1(p,page_format='А1',designation='СПУРВ.0326',name='Диск с дорожками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0326')
 lines=[];arrows=[];curves=[]
 for dr in p.get_drawings():
  w=(dr.get('width') or 0)/U;pts=[]
  for it in dr['items']:
   if it[0]=='l':a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,w));pts.extend((a,b))
   elif it[0]=='c':curves.append((tuple(tuple(v/U for v in x) for x in it[1:]),w))
  if dr['type']=='f' and pts:arrows.append(pts)
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any(abs(v-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in(-1,0,1) for dy in(-1,0,1) for x,y,v in bins.get((xx+dx,yy+dy),[]))
 pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=1):
  x,y=(round(v*U*4) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 def arr(t,d,big=False):
  dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;h=5.5 if big else 2.7;w=.85 if big else .55;base=(t[0]-dx*h,t[1]-dy*h);exp=[t,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)]
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow vector',t,d));need(black((t[0]-.6*dx,t[1]-.6*dy),1),'physical arrow ink')
 def dim(a,b):need(exact(a,b,.30),'dimension span');arr(a,(a[0]-b[0],a[1]-b[1]));arr(b,(b[0]-a[0],b[1]-a[1]))
 f,t,bot,a,b=gs;counts=[];samples=0
 for fn,z in [(F,f),(T,t),(D,bot),(A,a),(B,b)]:
  rows=z.get('section',[]);h=z.get('full',z);num=0
  for row in rows+h['sharp']+h['silhouette']:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);nn=max(1,math.ceil(math.dist(q,r)/2));sites=[(q[0]+(r[0]-q[0])*i/(nn+1),q[1]+(r[1]-q[1])*i/(nn+1)) for i in range(1,nn+1)]
    need(exact(q,r,.6),('native actual full contour',q,r))
    for v in sites:need(black(v),('physical contour ink',v));samples+=1
    num+=1
  counts.append(num)
 r=radius(math.pi/4);x0=440+2*(r-3);x1=440+2*(r+3)
 for q,r0 in [((55,150),(295,150)),((315,89),(315,125)),((x0,75),(x1,75)),((664,145),(672,145))]:dim(q,r0)
 for q,r0 in [((55,125),(55,152)),((295,125),(295,152)),((295,89),(317,89)),((295,125),(317,125)),((x0,89),(x0,73)),((x1,89),(x1,73)),((664,125),(664,147)),((672,125),(672,147))]:need(exact(q,r0,.30),'actual dimension extension')
 t0=math.radians(15);r=radius(t0)+3
 for tip,el,end in [(T((-10/math.sqrt(2),10/math.sqrt(2))),(115,254),(75,254)),(T((r*math.cos(t0),r*math.sin(t0))),(287,250),(326,250)),(D((-32+18/math.sqrt(2),-4+18/math.sqrt(2))),(397,338),(360,338))]:
  need(exact(tip,el,.30) and exact(el,end,.30),'actual feature leader');arr(tip,(tip[0]-el[0],tip[1]-el[1]))
 rt2=math.sqrt(2);u=(1/rt2,-1/rt2);dr=(-1/rt2,-1/rt2)
 marks=[((175+sg*135*u[0],300+sg*135*u[1]),dr,u) for sg in (-1,1)]+[(D((x,-4)),(0,1),(1,0)) for x in (-66,66)]
 for q,d0,u0 in marks:
  need(exact((q[0]-5*u0[0],q[1]-5*u0[1]),(q[0]+5*u0[0],q[1]+5*u0[1]),.8) and exact((q[0]-12*d0[0],q[1]-12*d0[1]),q,.30),'actual section address');arr(q,d0,True)
 need(exact((245,142),(245,129),.30),'actual opposite view arrow source');arr((245,129),(0,-1),True)
 # Real centre marks for both P2 arc centres and both disk axes.
 from centerlines import check_cross
 for c0 in (T((0,0)),D((0,0)),D((-32,-4)),D((4,-4))):check_cross(d[0],c0);need(black(c0),'actual centre crossing ink')
 # Physical dash-dot by independent calculation from length and observed visible stroke geometry.
 upper=[T((radius(math.radians(j))*math.cos(math.radians(j)),radius(math.radians(j))*math.sin(math.radians(j)))) for j in range(-80,66)]
 lower=[D((-32+16*math.cos(math.radians(j)),-(4+16*math.sin(math.radians(j))))) for j in range(-90,1)]+[D((4+20*math.cos(math.radians(j)),-(4+20*math.sin(math.radians(j))))) for j in range(179,89,-1)]
 axis_gaps=0;axis_strokes=0
 for pts in (upper,lower):
  import bisect
  L=[0.]
  for p0,p1 in zip(pts,pts[1:]):L.append(L[-1]+math.dist(p0,p1))
  D0=L[-1];opts=[(abs((D0-n*4.2)/(n+1)-8),n,(D0-n*4.2)/(n+1)) for n in range(1,int(D0/4.2)+1) if 2.4<=(D0-n*4.2)/(n+1)<=15.2]
  _,n,long=min(opts)
  def at(t):
   i=min(len(pts)-2,max(0,bisect.bisect_right(L,t)-1));r=(t-L[i])/(L[i+1]-L[i]);return (pts[i][0]+r*(pts[i+1][0]-pts[i][0]),pts[i][1]+r*(pts[i+1][1]-pts[i][1]))
  segs=[(0,long)];gaps=[];pos=long
  for j in range(n):
   gaps.extend([pos+.75,pos+2.7+.75]);segs.append((pos+1.5,pos+2.7));pos+=4.2;segs.append((pos,pos+long));pos+=long
  for lo,hi in segs:
   need(black(at((lo+hi)/2),1),'actual centre path stroke');axis_strokes+=1
  good=sum(not black(at(x),0) for x in gaps);need(good>=len(gaps)-4,'actual center path gaps, not continuous contour');axis_gaps+=good
 for fn,points in [(A,[(-40,8),(-25,10),(20,6),(40,8)]),(B,[(-40,8),(-25,10),(18,8),(45,6)])]:
  for q in points:
   xx,yy=fn(q);need(any(black((xx+dx,yy+dy),1) for dx in(-2,-1,0,1,2) for dy in(-1,0,1)),'material hatch real ink')
 for fn,q in [(A,(2,8)),(A,(radius(math.pi/4)-1.5,16)),(B,(0,8)),(B,(-16,2.5)),(B,(30,16))]:need(not black(fn(q),0),'actual void/behind unhatched')
 tr=d[0].get_texttrace()
 def tx(t,xy,baseline=False):
  h=[r0 for r0 in tr if ''.join(chr(c0[0]) for c0 in r0['chars'])==t and eq(tuple(x/U for x in r0['chars'][0][2]) if baseline else tuple((r0['bbox'][i]+r0['bbox'][i+2])/2/U for i in(0,1)),xy,.4)]
  need(len(h)==1,('addressed text',t,xy));x0,y0,x1,y1=[round(q*4) for q in h[0]['bbox']]
  if t in ('P1','P2','⌀20','6','4') and not baseline:y1-=3
  need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'actual text visible away from adjacent line')
  if t.startswith('P1: r = '):
   for char in h[0]['chars']:
    if chr(char[0]).isspace():continue
    a0,b0,a1,b1=[round(q*4) for q in char[3]]
    need((im[b0:b1+1,a0:a1+1]<90).sum()>10,('actual formula glyph ink',chr(char[0])))
 targets=[('А-А',(440,58.197)),('Б-Б',(700,58.197)),('В',(485,163.197)),('⌀120',(175,147.499)),('18',(312.298,107.001)),('⌀20',(95,251.599)),('P1',(306.5,247.599)),('P2',(378.5,335.599)),('С1',(431,303.099)),('С2',(510,308.099)),('А',(96.511,406.97)),('А',(287.43,216.051)),('Б',(357,288.197)),('Б',(621,288.197)),('В',(257,141.197)),('6',(501.638,72.498)),('4',(668,142.499))]
 for tt,xy in targets:tx(tt,xy)
 for xs,rows in [([60,132,215,295],[('Дорожка','Торец','Глубина'),('P1','Верхний','4'),('P2','Нижний','5')]),([365,412,455,498,541,584,628],[('Дуга P2','Xц','Yц','R','Начало','Конец'),('С1','-32','4','16','-90°','0°'),('С2','4','4','20','180°','90°')])]:
  for i in range(4):need(exact((xs[0],452+12*i),(xs[-1],452+12*i),.60 if i in (0,3) else .30),'physical table row')
  for xx in xs:need(exact((xx,452),(xx,488),.60 if xx in(xs[0],xs[-1]) else .30),'physical table column')
  for i,row in enumerate(rows):
   for j,tt in enumerate(row):tx(tt,((xs[j]+xs[j+1])/2,459.1+12*i))
 for x,rows in [(60,['P1: r = 28 + 3 sin(2θ + 20°), мм.','Угловой интервал P1: от -80° до 65°.','Ширина P1 — радиальная, не нормальная.','θ от +X против часовой стрелки.']),(365,['Дуга С1 — против часовой стрелки;','дуга С2 — по часовой стрелке.','Общая касательная в (-16; 4) мм.','Ширина P2 — нормальная к оси.'])]:
  for i,tt in enumerate(rows):tx(tt,(x,501+10*i),True)
 for i,tt in enumerate(['1. X вправо на обоих торцевых видах.','   Y вверх на виде сверху, вниз на виде В.','   Начало координат — ось диска.','2. P1 — гармонический закон, P2 — две дуги.','   Концы обеих дорожек незамкнутые.','3. P1 в STEP представлен сплайном;','   аналитическое задание — определяющее.','4. Материал, Ra, допуски и технология не заданы.','5. Учебный лист. Не для производства.']):tx(tt,(652,444+9*i),True)
 return {'actual_native_segments':counts,'physical_contour_probe_count':samples,'actual_dimension_text_count':len(targets)+27,'hatch_witnesses':8,'white_witnesses':5,'curve_axis_ink_strokes':axis_strokes,'curve_axis_white_gaps':axis_gaps,'aux':aux}
def main():
 step=ROOT/'SPURV-0326.step';pdf=ROOT/'SPURV-0326.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('outer','bore','upper_missing','lower_missing','upper_amplitude','upper_phase','upper_start','upper_end','upper_width','upper_depth','lower_width','lower_radius','lower_tangent','lower_end','lower_depth','upper_copied','lower_copied','upper_closed','connected'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('missing_rear_A','missing_rear_B','missing_hatch_A','missing_hatch_B','outer_text','height_text','bore_text','width1_text','width2_text','reverse_А','reverse_Б','reverse_V','swap_labels','solid_axis','wrong_depth','wrong_face','wrong_amplitude','wrong_arc','wrong_note'):
   print('PDF',mode,flush=True);f=td/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(54,289,56,297)),('masked_A_arrow',(268,203,273,207)),('masked_table',(247,480,263,485)),('masked_formula',(60,495,120,501)),('masked_formula_amplitude',(84.2,497.5,86.6,502.7)),('masked_width',(496,69,506,75))]:
   print('MASK',mode,flush=True);f=td/(mode+'.pdf');doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('authority_amplitude','authority_phase','authority_end','authority_material','authority_release'):
   data=json.loads((ROOT/'requirements.json').read_text())
   if mode=='authority_amplitude':data['authority']['features'][1]['radial_center_law']['amplitude_mm']=4
   if mode=='authority_phase':data['authority']['features'][1]['radial_center_law']['phase_deg']=25
   if mode=='authority_end':data['authority']['features'][2]['ends']='closed'
   if mode=='authority_material':data['authority']['material']='fabricated'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   req=td/'bad_req.json';req.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=req)
   except ValueError as e:need(not f.exists(),'no output on invalid raw authority');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0326','cad':m,'pdf':p,'glyph':g,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
