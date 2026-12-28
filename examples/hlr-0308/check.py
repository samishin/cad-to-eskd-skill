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
REQHASH=sha(ROOT/'requirements.json')
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t

def check_model(path):
 validate_authority()
 s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType() for f in s.Faces())=={'PLANE':19,'CYLINDER':3},'actual analytic surface classes')
 # Independent geometric volume from formed centre length and actual normal cuts (no neutral-axis/K assumption).
 h=3.5;area=30*(35+45*math.pi/3+26)-8*8-.5*math.pi*4**2-6*9-5*45*math.radians(18);vol=h*area
 need(abs(s.Volume()-vol)<1e-5,'independent formed volume')
 cs=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(f.wrapped).Cylinder();cs.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area()))
 for rr in (43.25,46.75):
  need(sum(abs(q[0]-rr)<1e-7 and eq((q[1][0],q[1][2]),(35,45)) and abs(abs(q[2][1])-1)<1e-8 and abs(q[3]-rr*(30*math.pi/3-5*math.radians(18)))<1e-5 for q in cs)==1,'true concentric surfaces and independent edge-step area')
 need(sum(abs(q[0]-4)<1e-7 and eq(q[1][:2],(8,-5)) and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-4*math.pi*h)<1e-5 for q in cs)==1,'actual round root cylindrical surface')
 def mat(p):return s.isInside(p,1e-7)
 count=Counter();slots=Counter();total=0
 # Independent coordinate transforms and station logic, intentionally not model builder frame().
 stations=[]
 for u in (1,4,7,9,10.5,11.5,13,16,20,28,34):stations.append(('S1',u,V(u,0,0),V(0,0,1)))
 for a in (2,7,15,20,21,23,26,30,35,39,41,45,54,59):
  t=math.radians(a);stations.append(('W1',a,V(35+45*math.sin(t),0,45*(1-math.cos(t))),V(-math.sin(t),0,math.cos(t))))
 for u in (1,5,12,16,18,20,22,25):stations.append(('S2',u,V(35+45*math.sqrt(3)/2+.5*u,0,22.5+math.sqrt(3)/2*u),V(-math.sqrt(3)/2,0,.5)))
 for tag,u,p,n in stations:
  for y in np.arange(-14.6,14.7,.7):
   absent=False
   if tag=='S1':
    if u<8:dist=abs(y+5)
    else:dist=math.hypot(u-8,y+5)
    if abs(dist-4)<.15:continue
    absent=dist<4 and u<12
   elif tag=='S2':
    if abs(abs(y-6)-3)<.15:continue
    absent=u>17 and abs(y-6)<3
   else:
    if abs(y-10)<.15:continue
    absent=22<u<40 and y>10
   q=p+V(0,float(y),0)
   if absent:
    for z in (-1.6,0,1.6):need(not mat(q+n*z),('actual empty slot/step',tag,u,y,z));slots[tag]+=1
   else:
    for z in (-1.60,0,1.60):need(mat(q+n*z),('actual material at normal station',tag,u,y,z));count[tag]+=1
    for z in (-1.9,1.9):need(not mat(q+n*z),('constant normal thickness',tag,u,y,z));count[tag]+=1
   total+=1
 # Actual section polygons and their material connectedness, C is two disjoint islands.
 gs=views(s);sections=[]
 for g,areas,point,normal in zip(gs[3:],([105],[87.5],[21,63]),((20,0,0),(57.5,0,45*(1-math.sqrt(3)/2)),(35+45*math.sqrt(3)/2+11,0,22.5+11*math.sqrt(3))),((1,0,0),(math.sqrt(3)/2,0,.5),(.5,0,math.sqrt(3)/2))):
  need(eq(g['origin'],point) and eq(g['normal'],normal),'independent actual section origin and normal')
  loops=closed_loops(g['section']);aa=sorted(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(poly,poly[1:])))/2 for poly in loops)
  need(eq(aa,sorted(areas),1e-5),('actual normal section area and islands',aa,areas));sections.append({'origin_mm':g['origin'],'normal':g['normal'],'material_islands':len(loops),'area_mm2':aa})
 return s,gs,{'faces':22,'true_cylinders':cs,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'normal_station_count':len(stations),'normal_address_samples':total,'normal_material_thickness_witnesses':dict(count),'actual_cut_void_witnesses':dict(slots),'actual_section_areas':sections}

F=lambda q:(80+2*q[0],160-2*q[1]);T=lambda q:(80+2*q[0],320-2*q[1]);G=lambda q:(390+2*q[0],160-2*q[1]);A=lambda q:(510+5*q[0],245-5*q[1]);B=lambda q:(510+2*q[0],350-2*(q[1]+23.52885682970026));C=lambda q:(510+2*q[0],500-2*(q[1]+52.810889132455344))
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one sheet');verify_form1(p,page_format='А1',designation='СПУРВ.0308',name='Полоса криволинейная',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0308')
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
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
 def dim(a,b):need(exact(a,b,.30),'dimension span');arr(a,(a[0]-b[0],a[1]-b[1]));arr(b,(b[0]-a[0],b[1]-a[1]))
 f,t,g,a,b,c=gs;counts=[];samples=0
 for fn,z in [(F,f),(T,t),(G,g),(A,a),(B,b),(C,c)]:
  rows=z.get('section',[]);h=z.get('full',z);n=0
  for row in rows+h['sharp']+h['silhouette']:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);need(exact(q,r,.6),('native actual full contour',q,r));nn=max(1,math.ceil(math.dist(q,r)/2))
    for i in range(1,nn+1):need(black((q[0]+(r[0]-q[0])*i/(nn+1),q[1]+(r[1]-q[1])*i/(nn+1))),('physical contour ink',q,r));samples+=1
    n+=1
  counts.append(n)
 # Actual linear dimensions and physical extension addresses; G true view is not shortened top projection.
 xe=390+2*(35*.5+45*math.sqrt(3)/2+26);xs=xe-18
 for q,r in [((80,205),(150,205)),((435,267),(585,267)),((602,236.25),(602,253.75)),((80,371),(104,371)),((45,322),(45,338)),((45,338),(45,350)),((226,290),(226,300)),((xs,205),(xe,205)),((575,142),(575,154)),((575,130),(575,142))]:dim(q,r)
 q=F((35+45*math.sqrt(3)/2,22.5));r=F((35+45*math.sqrt(3)/2+13,22.5+13*math.sqrt(3)));u=(.5,-math.sqrt(3)/2);n=(math.sqrt(3)/2,.5);qa=(q[0]+30*n[0],q[1]+30*n[1]);ra=(r[0]+30*n[0],r[1]+30*n[1]);dim(qa,ra);need(abs(math.dist(qa,ra)-52)<1e-6,'true tangent length 26')
 for a0,b0 in [(q,(qa[0]+2*n[0],qa[1]+2*n[1])),(r,(ra[0]+2*n[0],ra[1]+2*n[1]))]:need(exact(a0,b0,.30),'aligned dimensional extension')
 # True radius line and arc centers, not label-only dimension.
 def pol(c,r,a):return (c[0]+r*math.cos(math.radians(a)),c[1]-r*math.sin(math.radians(a)))
 ctr=F((35,45));tip=pol(ctr,90,-48);el=pol(ctr,125,-48)
 for tip,el,end in [(tip,el,(290,el[1])),(T((8+4/math.sqrt(2),-5+4/math.sqrt(2))),(120,306),(145,306)),(T((35+45*math.sin(math.radians(31)),10)),(220,273),(255,273))]:need(exact(tip,el,.30) and exact(el,end,.30),'actual radius/step leader');arr(tip,(tip[0]-el[0],tip[1]-el[1]))
 # Dimensions to actual S1 and S2 side edges, not ambiguous centreline offset.
 for q,r in [((80,322),(43,322)),((80,338),(43,338)),((80,350),(43,350)),((xe,142),(577,142)),((xe,154),(577,154)),((xe,130),(577,130)),((xs,148),(xs,207)),((xe,154),(xe,207)),((80,338),(80,373)),((104,330),(104,373))]:need(exact(q,r,.30),'actual slot extension origin')
 for c0,radius,lo,hi in [(ctr,90,-90,-30),(ctr,58,-90,-30)]:
  iv=[]
  for cc,w in curves:
   if abs(w-.30)>.004 or any(abs(math.dist(q,c0)-radius)>.04 for q in(cc[0],cc[-1])):continue
   aa=sorted(math.degrees(math.atan2(c0[1]-q[1],q[0]-c0[0])) for q in(cc[0],cc[-1]));
   if lo-.04<=aa[0]<aa[1]<=hi+.04:iv.append(aa)
  iv.sort();need(iv and abs(iv[0][0]-lo)<.04 and abs(iv[-1][1]-hi)<.04,'actual true-angle and centreline arc')
  if radius==90:need(len(iv)>5 and all(abs(radius*math.radians(v[0]-u[1])-1.5)<.05 for u,v in zip(iv,iv[1:])),'actual curved dash-dot pattern')
  else:need(all(abs(u[1]-v[0])<.03 for u,v in zip(iv,iv[1:])),'actual angle dimension arc continuity')
 for th,sgn in ((-90,-1),(-30,1)):
  t0=math.radians(th);arr(pol(ctr,58,th),(-sgn*math.sin(t0),-sgn*math.cos(t0)))
 # Actual normal cut markers, all directions and source positions derived independently.
 pB=F((35+45*.5,45*(1-math.sqrt(3)/2)));pC=F((35+45*math.sqrt(3)/2+11,22.5+11*math.sqrt(3)))
 for pt,th in [(F((20,0)),0),(pB,30),(pC,60)]:
  a0=math.radians(th);u=(-math.sin(a0),-math.cos(a0));dr=(-math.cos(a0),math.sin(a0))
  for sg in (-1,1):
   q=(pt[0]+sg*13*u[0],pt[1]+sg*13*u[1]);need(exact((q[0]-5*u[0],q[1]-5*u[1]),(q[0]+5*u[0],q[1]+5*u[1]),.8) and exact((q[0]-13*dr[0],q[1]-13*dr[1]),q,.30),'actual normal section pointer');arr(q,dr,True)
 pv=F((35+45*math.sqrt(3)/2+4.5,22.5+4.5*math.sqrt(3)));dr=(math.sqrt(3)/2,.5);tip=(pv[0]-22*dr[0],pv[1]-22*dr[1]);tail=(tip[0]-13*dr[0],tip[1]-13*dr[1]);need(exact(tail,tip,.30),'actual auxiliary view source');arr(tip,dr,True)
 # Hatching real material only; C has two islands and rear material visible but not hatched.
 hc=0;vc=0
 for fn,ys,offset in [(A,[-12,-5,2,10],0),(B,[-12,-5,2,8],-23.52885682970026),(C,[-12,-5,0,12],-52.810889132455344)]:
  for y in ys:
   xx,yy=fn((y,offset));need(any(black((xx+dx,yy+dy),1) for dx in(-2,-1,0,1,2) for dy in(-1,0,1)),'physical material hatch');hc+=1
 for fn,q in [(B,(0,-13.52885682970026)),(C,(6,-52.810889132455344)),(C,(6,-42.810889132455344)),(C,(0,-23.810889132455344))]:need(not black(fn(q),0),'rear/slot no hatch');vc+=1
 tr=p.get_texttrace()
 def tx(t,xy,baseline=False):
  h=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.32)]
  need(len(h)==1,('addressed text',t,xy));x0,y0,x1,y1=[round(q*4) for q in h[0]['bbox']];need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'actual text visible')
 targets=[('А-А (5:1)',(510,206.197)),('Б-Б',(510,278.197)),('В-В',(510,378.197)),('Г',(470,78.197)),('35',(115,202.498)),('26',(264.757,106.232)),('60°',(174.459,116)),('R45',(261.822,160.492)),('30',(510,264.499)),('3,5',(599.298,245)),('12',(92,368.499)),('8',(42.298,330)),('6',(42.298,344)),('R4',(132.5,303.599)),('Паз S1',(92,381.099)),('5',(223.298,295)),('W1',(237.5,270.599)),('9',(545.942,202.498)),('6',(572.298,148)),('6',(572.298,136)),('Паз S2',(545.944,217.098)),('А',(140,176.197)),('А',(140,144.197)),('Б',(205.5,169.398)),('Б',(204.321,124.283)),('В',(273.799,67.771)),('В',(246.086,51.771)),('Г',(199.631,77.109))]
 for t,xy in targets:tx(t,xy)
 for i,t in enumerate(['Плоскости разрезов:','А-А — 20 мм от начала прямого участка 1.','Б-Б — 30° от начала дуги.','В-В — 22 мм от начала прямого участка 2.']):tx(t,(80,404+10*i),True)
 notes=['1. Размеры заданы для сформированного состояния.','2. R45 и длины прямых участков — по середине','   толщины; переходы касательные.','3. W1: уступ верхней кромки вида сверху (+Y),','   от 22° до 40° от начала дуги.','4. S1 — открытый паз с круглым дном;','   S2 — открытый прямоугольный паз.','5. Материал, Ra, допуски и технология не заданы.','6. Назначение, упругость и развёртка не заданы.','7. Учебный лист. Не для производства.']
 for i,t in enumerate(notes):tx(t,(652,435+9*i),True)
 return {'actual_native_segments':counts,'physical_contour_probe_count':samples,'actual_dimension_text_count':len(targets),'hatch_witnesses':hc,'rear_and_slot_white_witnesses':vc,'aux':aux}

def main():
 step=ROOT/'SPURV-0308.step';pdf=ROOT/'SPURV-0308.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('radius_wrong','thickness_wrong','angle_wrong','length2_wrong','local_thickness','S1_missing','slot_mirror','S1_width','S1_depth','swap_slots','S1_square','S2_missing','S2_shift','S2_width','S2_depth','step_missing','step_other_side','step_width','step_start','step_end'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('section_only_B','section_only_C','missing_hatch_A','missing_hatch_B','missing_hatch_C','solid_axis_arc','wrong_length1','wrong_length2','wrong_angle','wrong_radius','wrong_width','wrong_thickness','wrong_S1_depth','wrong_S1_width','wrong_root','wrong_step','wrong_S2_depth','wrong_S2_width','reverse_А','reverse_Б','reverse_В','wrong_step_angle'):
   f=td/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(79,300,81,308)),('masked_aux_dim',(538,198,554,205)),('masked_step_angle',(652,466,725,472))]:
   f=td/(mode+'.pdf');doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('authority_radius','authority_slot_swap','authority_fabricated_material','authority_release_true'):
   data=json.loads((ROOT/'requirements.json').read_text())
   if mode=='authority_radius':data['authority']['features'][0]['mid_surface_radius_mm']=46
   elif mode=='authority_slot_swap':data['authority']['features'][1],data['authority']['features'][2]=data['authority']['features'][2],data['authority']['features'][1]
   elif mode=='authority_fabricated_material':data['requirements']['material']='invented'
   elif mode=='authority_release_true':data['manufacturing_release_allowed']=True
   ap=td/(mode+'.json');ap.write_text(json.dumps(data,ensure_ascii=False));out=td/(mode+'.pdf')
   try:render(step,out,authority_path=ap)
   except ValueError as e:need(not out.exists(),'no output on invalid raw authority');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact repeat PDF')
 report={'status':'passed','model':m,'pdf':p,'glyph':g,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False};(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),sha(pdf))
if __name__=='__main__':main()
