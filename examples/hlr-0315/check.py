import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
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
rt5=math.sqrt(5);rt2=math.sqrt(2)
o=V(44,0,18);u=V(2/rt5,0,1/rt5);v=V(0,1,0);n=V(-1/rt5,0,2/rt5)
c2=o+u*25+v*35;r2=-(u+v)/rt2;t2=(u-v)/rt2;p2=c2+r2*12
def check_model(path):
 validate_authority()
 s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType() for f in s.Faces())=={'PLANE':10,'TORUS':2,'CYLINDER':1},'true surface classes')
 vol=60*(100*18+56*28/2)-.5*math.pi*(16*(15+15*math.pi/2)+9*12*math.pi/2)
 need(abs(s.Volume()-vol)<1e-5,('independent volume',s.Volume(),vol))
 tor=[];cy=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='TORUS':
   z=a.Torus();tor.append((z.MajorRadius(),z.MinorRadius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area()))
  if f.geomType()=='CYLINDER':
   z=a.Cylinder();cy.append((z.Radius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area()))
 for R,r,c,aa in [(15,4,V(15,30,18),V(0,0,1)),(12,3,c2,n)]:
  need(sum(abs(q[0]-R)<1e-8 and abs(q[1]-r)<1e-8 and eq(q[2],c.toTuple()) and abs(abs(V(*q[3]).dot(aa))-1)<1e-8 and abs(q[4]-.5*math.pi**2*R*r)<1e-6 for q in tor)==1,'true local torus radius centre and surface normal')
 need(len(cy)==1 and abs(cy[0][0]-4)<1e-8 and eq(cy[0][1][1:],(15,18)) and eq(cy[0][2],(1,0,0)) and abs(cy[0][3]-60*math.pi)<1e-6,'true tangent cylindrical opening')
 cyl=next(f for f in s.Faces() if f.geomType()=='CYLINDER');tori=[f for f in s.Faces() if f.geomType()=='TORUS'];torus=next(f for f in tori if abs(f.Area()-15*4*math.pi**2/2)<1e-5)
 shared=[e for e in cyl.Edges() if any(e.isSame(z) for z in torus.Edges())];need(len(shared)==1 and shared[0].geomType()=='CIRCLE' and abs(shared[0].Length()-4*math.pi)<1e-7,'actual shared semicircle at tangent transition')
 for t0 in np.linspace(.05,.95,13):
  q=shared[0].positionAt(float(t0));need(abs(q.x-15)<1e-8 and cyl.normalAt(q).dot(torus.normalAt(q))>1-1e-10,'actual seam tangency normals')
 def expected(q):
  x,y,z=q.toTuple();top=18+max(0,(x-44)/2)
  if min(abs(x),abs(x-100),abs(y),abs(y-60),abs(z),abs(z-top))<.035:return None
  if not(0<x<100 and 0<y<60 and 0<z<top):return False
  for a,b,w,R,r,lo,hi in [(x-15,y-30,z-18,15,4,-90,0),((q-o).dot(u)-25,y-35,(q-o).dot(n),12,3,180,270)]:
   angle=math.degrees(math.atan2(b,a))
   if lo>0:angle%=360
   dist=math.hypot(math.hypot(a,b)-R,w)
   if lo<=angle<=hi:
    if min(abs(dist-r),abs(angle-lo),abs(angle-hi))<.035:return None
    if dist<r:return False
  if x<15:
   d=math.hypot(y-15,z-18)
   if abs(d-4)<.035:return None
   if d<4:return False
  return True
 cnt=Counter()
 def probe(q):
  e=expected(q)
  if e is None:return
  need(s.isInside(q,1e-7)==e,('material or void station',q.toTuple(),e));cnt['material' if e else 'void']+=1
 for x in range(1,100,6):
  for y in range(1,60,6):
   for z in (1,8,14,17,19,24,32,40,47):probe(V(x+.27,y+.27,z+.21))
 # True independent normal circular half profiles at 13+13 arc stations; test radii and material continuity.
 for c,uu,vv,nn,R,r,lo,hi in [(V(15,30,18),V(1,0,0),V(0,1,0),V(0,0,1),15,4,-90,0),(c2,u,v,n,12,3,180,270)]:
  for a in np.linspace(lo+.6,hi-.6,13):
   rr=uu*math.cos(math.radians(a))+vv*math.sin(math.radians(a));p=c+rr*R
   for b in range(195,360,15):
    for d in (-.12,.12):
     q=p+rr*((r+d)*math.cos(math.radians(b)))+nn*((r+d)*math.sin(math.radians(b)));probe(q)
 for x in (0.1,1,7,14.8,15.2):
  for b in range(195,360,15):
   for rr in (3.8,4.2):probe(V(x,15+rr*math.cos(math.radians(b)),18+rr*math.sin(math.radians(b))))
 # Blind end walls and tangent exit; test inside material/void around each address.
 for q,e in [(V(.1,15,16),False),(V(30,29.9,16),False),(V(30,30.1,16),True),(o+u*13+v*34.8-n,False),(o+u*13+v*35.2-n,True),(o+u*24.8+v*23-n,False),(o+u*25.2+v*23-n,True),(V(41,15,16),True),(o+u*2+v*15-n,True)]:need(s.isInside(q,1e-7)==e,('true exit/end wall and distinct cavity',q.toTuple(),e))
 gs=views(s);sections=[]
 # analytical cross-section of original prism by plane plus subtraction of round half area
 base=[V(0,0,0),V(100,0,0),V(100,0,46),V(44,0,18),V(0,0,18)];pts=base+[q+V(0,60,0) for q in base];edges=[(i,(i+1)%5) for i in range(5)]+[(i+5,(i+1)%5+5) for i in range(5)]+[(i,i+5) for i in range(5)]
 inter=[]
 for i,j in edges:
  a,b=pts[i],pts[j];da=(a-p2).dot(t2);db=(b-p2).dot(t2)
  if da*db<0:
   p=a+(b-a)*(-da/(db-da));inter.append((p.dot(r2),p.dot(n)))
 cent=(sum(q[0] for q in inter)/len(inter),sum(q[1] for q in inter)/len(inter));inter.sort(key=lambda q:math.atan2(q[1]-cent[1],q[0]-cent[0]));inter.append(inter[0])
 area=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(inter,inter[1:])))/2-4.5*math.pi
 for g,ar in [(gs[3],1080-8*math.pi),(gs[4],area)]:
  aa=[abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:])))/2 for l in closed_loops(g['section'])]
  need(len(aa)==1 and abs(aa[0]-ar)<.03,('actual normal section area',aa,ar));sections.append({'actual_area_mm2':aa[0],'analytic_area_mm2':ar,'normal':g['normal']})
 need(gs[3]['plane_coord_mm']==8 and eq(gs[3]['normal'],(1,0,0)) and eq(gs[4]['origin'],p2.toTuple()) and eq(gs[4]['normal'],(-t2).toTuple()),'true separate normal planes')
 return s,gs,{'faces':13,'actual_tori':tor,'actual_cylinder':cy,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'material_void_witnesses':dict(cnt),'actual_sections':sections,'independent_blind_end_exit_witnesses':9,'actual_tangent_shared_edge_normal_probes':13}

F=lambda q:(75+2*q[0],135-2*q[1]);T=lambda q:(75+2*q[0],310-2*q[1]);G=lambda q:(350+2*q[0],470-2*q[1]);A=lambda q:(420+2*q[0],190-2*q[1]);B=lambda q:(820+2*q[0],265-2*q[1])
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one sheet');verify_form1(p,page_format='А1',designation='СПУРВ.0315',name='Угольник с дорожками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0315')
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
 f,t,g,a,b=gs;counts=[];samples=0
 for fn,z in [(F,f),(T,t),(G,g),(A,a),(B,b)]:
  rows=z.get('section',[]);h=z.get('full',z);num=0
  for row in rows+h['sharp']+h['silhouette']:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);nn=max(1,math.ceil(math.dist(q,r)/2));sites=[(q[0]+(r[0]-q[0])*i/(nn+1),q[1]+(r[1]-q[1])*i/(nn+1)) for i in range(1,nn+1)]
    need(exact(q,r,.6),('native actual full contour',q,r))
    for v0 in sites:need(black(v0),('physical contour ink',v0));samples+=1
    num+=1
  counts.append(num)
 for q,r in [((75,155),(275,155)),((75,78),(163,78)),((55,99),(55,135)),((300,43),(300,99)),((55,190),(55,310))]:dim(q,r)
 for q,r in [((75,135),(75,157)),((275,135),(275,157)),((75,99),(75,76)),((163,99),(163,76)),((75,99),(53,99)),((75,135),(53,135)),((275,43),(302,43)),((163,99),(302,99)),((75,190),(53,190)),((75,310),(53,310))]:need(exact(q,r,.30),'actual dimension extension')
 cu=o.dot(u)+25;c=B((p2.dot(r2),p2.dot(n)));rp=(c[0]-6/rt2,c[1]+6/rt2);el=(c[0]+30,c[1]-30)
 for tip,el0,end in [(T((15+19/rt2,30-19/rt2)),(167,285),(202,285)),((450-8/rt2,154+8/rt2),(470,134),(501,134)),(G((cu-15/rt2,35-15/rt2)),(529,435),(566,435)),(rp,el,(el[0]+34,el[1]))]:
  need(exact(tip,el0,.30) and exact(el0,end,.30),'actual feature/radius leader');arr(tip,(tip[0]-el0[0],tip[1]-el0[1]))
 # Radius leader axes physically pass true circle centres, from normal sections.
 need(abs(math.dist((450-8/rt2,154+8/rt2),(450,154))-8)<1e-6 and abs(math.dist(rp,c)-6)<1e-6,'true normal section radii')
 p=F((80,36));d0=(1/rt5,2/rt5);tip=(p[0]-14*d0[0],p[1]-14*d0[1]);tail=(tip[0]-13*d0[0],tip[1]-13*d0[1]);need(exact(tail,tip,.30),'auxiliary normal direction');arr(tip,d0,True)
 p=G((cu-12/rt2,35-12/rt2));r=(-1/rt2,1/rt2);dr=(1/rt2,1/rt2)
 marks=[(T((8,-8)),(-1,0),(0,1)),(T((8,68)),(-1,0),(0,1))]+[((p[0]+sg*110*r[0],p[1]+sg*110*r[1]),dr,r) for sg in (-1,1)]
 for q,d0,u0 in marks:
  need(exact((q[0]-5*u0[0],q[1]-5*u0[1]),(q[0]+5*u0[0],q[1]+5*u0[1]),.8) and exact((q[0]-12*d0[0],q[1]-12*d0[1]),q,.30),'actual section address');arr(q,d0,True)
 # Real path center arcs in actual true face views, broken dash-dot, not continuous contour.
 for c0,R,lo,hi in [(T((15,30)),30,-90,0),(G((cu,35)),24,180,270)]:
  ints=[]
  for cc,w in curves:
   if abs(w-.30)>.004 or any(abs(math.dist(q,c0)-R)>.04 for q in (cc[0],cc[-1])):continue
   ang=[math.degrees(math.atan2(c0[1]-q[1],q[0]-c0[0])) for q in (cc[0],cc[-1])]
   if lo>0:ang=[x%360 for x in ang]
   aa=sorted(ang)
   if lo-.04<=aa[0]<aa[1]<=hi+.04:ints.append(aa)
  ints.sort();need(len(ints)>4 and abs(ints[0][0]-lo)<.04 and abs(ints[-1][1]-hi)<.04 and all(abs(R*math.radians(v0[0]-u0[1])-1.5)<.05 or abs(v0[0]-u0[1])<.03 for u0,v0 in zip(ints,ints[1:])),'actual curved dash-dot and angle')
 for c0 in (T((15,30)),G((cu,35))):
  need(black(c0) and all(black((c0[0]+dx,c0[1]+dy),1) for dx,dy in ((2,0),(-2,0),(0,2),(0,-2))),'actual centre crossing marks')
 # Hatch has physical ink within material and white in actual open half-circle and rear material.
 for fn,points in [(A,[(5,8),(30,8),(50,10)]),(B,[(-85,-20),(-55,-20),(-40,-20)])]:
  for q in points:
   xx,yy=fn(q);need(any(black((xx+dx,yy+dy),1) for dx in(-2,-1,0,1,2) for dy in(-1,0,1)),'material hatch real ink')
 for q in [(450,158),(c[0],c[1]+2),(c[0],c[1]-7)]:need(not black(q,0),'actual void or behind unhatched')
 tr=d[0].get_texttrace()
 def tx(t,xy,baseline=False):
  h=[r0 for r0 in tr if ''.join(chr(c0[0]) for c0 in r0['chars'])==t and eq(tuple(x/U for x in r0['chars'][0][2]) if baseline else tuple((r0['bbox'][i]+r0['bbox'][i+2])/2/U for i in(0,1)),xy,.4)]
  need(len(h)==1,('addressed text',t,xy));x0,y0,x1,y1=[round(q*4) for q in h[0]['bbox']]
  # Leader shelf may touch the font bbox bottom; its line alone must not satisfy glyph visibility.
  # At 4x, 3 pixels = .265 mm, below the actual 3.5 mm cap height.
  if t in ('R4','R3','P1','P2') and not baseline:y1-=3
  need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'actual text visible away from adjacent shelf')
 targets=[('А-А',(480,106.2)),('Б-Б',(681,213.2)),('Г',(460,323.2)),('100',(175,152.5)),('44',(119,75.5)),('18',(52.3,117)),('28',(297.3,71)),('60',(52.3,250)),('P1',(184.5,282.6)),('А',(111,330.2)),('А',(111,178.2)),('R4',(485.5,131.6)),('Г',(216.925,34.047)),('P2',(547.5,432.6)),('Б',(538.65,328.072)),('Б',(383.087,483.636)),('R3',(739.107,239.754))]
 for tt,xy in targets:tx(tt,xy)
 xs=[60,102,150,198,246,294];ys=[374,390,406,422];rows=[['Дорожка','X или U','Y или V','R оси','Углы'],['P1','15','30','15','-90°...0°'],['P2','25','35','12','180°...270°']]
 for yy in ys:need(exact((xs[0],yy),(xs[-1],yy),.60 if yy in(ys[0],ys[-1]) else .30),'physical table row')
 for xx in xs:need(exact((xx,ys[0]),(xx,ys[-1]),.60 if xx in(xs[0],xs[-1]) else .30),'physical table column')
 for i,row in enumerate(rows):
  for j,tt in enumerate(row):tx(tt,((xs[j]+xs[j+1])/2,ys[i]+9.1))
 for i,tt in enumerate(['1. P1: X вправо, Y вверх на виде сверху;','   начало — левый нижний угол вида.','2. P2: U вправо, V вверх на виде Г;','   начало — нижний левый угол наклонной грани.','3. Углы от +X или +U против часовой стрелки.','4. P1: от X=0 до X=15 мм по касательной','   к дуге; конец при 0° глухой.','5. P2: оба конца глухие, плоские.','6. Материал, Ra, допуски и технология не заданы.','7. Учебный лист. Не для производства.']):tx(tt,(652,435+9*i),True)
 return {'actual_native_segments':counts,'physical_contour_probe_count':samples,'actual_dimension_text_count':len(targets)+15,'hatch_witnesses':6,'white_witnesses':3,'aux':aux}
def main():
 step=ROOT/'SPURV-0315.step';pdf=ROOT/'SPURV-0315.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('slope','length','width','P1_missing','P1_path','P1_radius','P1_shift','P1_angle','flat_P1','P1_no_exit','P1_nontangent','P1_extra_exit','P2_missing','P2_path','P2_radius','P2_shift','P2_angle','flat_P2','P2_exit','connect'):
   print('STEP',mode,flush=True);f=td/'bad.step';make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('missing_rear_B','missing_hatch_A','missing_hatch_B','length_text','flat_text','low_text','rise_text','width_text','R1_text','R2_text','reverse_А','reverse_Б','reverse_G','swap_labels','solid_arc','missing_centres','wrong_table','swap_table','wrong_end_note'):
   print('PDF',mode,flush=True);f=td/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(74,220,77,230)),('masked_A_arrow',(89,325,93,327)),('masked_table',(215,410,228,421)),('masked_radius',(480,128,492,134)),('masked_aux_arrow',(227,46,230,51))]:
   print('MASK',mode,flush=True);f=td/(mode+'.pdf');doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('authority_radius','authority_end','authority_material','authority_release'):
   data=json.loads((ROOT/'requirements.json').read_text())
   if mode=='authority_radius':data['authority']['features'][1]['round_bottom_radius_mm']=5
   if mode=='authority_end':data['authority']['features'][2]['end']='open'
   if mode=='authority_material':data['authority']['material']='fabricated'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   req=td/'bad_req.json';req.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=req)
   except ValueError as e:need(not f.exists(),'no output on invalid raw authority');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0315','cad':m,'pdf':p,'glyph':g,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
