import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from scipy.integrate import quad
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
def lens(r):
 R=40;d=30
 if r<=R-d:return math.pi*r*r
 return r*r*math.acos((d*d+r*r-R*R)/(2*d*r))+R*R*math.acos((d*d+R*R-r*r)/(2*d*R))-.5*math.sqrt((-d+r+R)*(d+r-R)*(d-r+R)*(d+r+R))
def check_model(path):
 validate_authority()
 s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType() for f in s.Faces())=={'PLANE':5,'CYLINDER':3,'CONE':2},'true surface classes')
 vol=math.pi*(40**2-10**2)*18+math.pi*6**2*4-quad(lambda z:lens(3+(z-6)*11/12),6,18,points=[6+7*12/11],epsabs=1e-8)[0]-math.pi*8*(8**2+8*2+2**2)/3
 need(abs(s.Volume()-vol)<.01,('independent exact lens-integral volume',s.Volume(),vol))
 cones=[]
 for f in s.Faces():
  if f.geomType()=='CONE':
   c=BRepAdaptor_Surface(f.wrapped).Cone();cones.append((c.RefRadius(),c.Location().Coord(),c.SemiAngle(),c.Axis().Direction().Coord(),f.Area()))
 for r,pt,theta in [(3,(30,0,6),math.atan(11/12)),(2,(-18,-14,10),math.atan(6/8))]:
  need(sum(abs(q[0]-r)<1e-8 and eq(q[1],pt) and abs(q[2]-theta)<1e-8 and eq(q[3],(0,0,1)) for q in cones)==1,'true addressed cone radii axes and angles')
 def expected(x,y,z):
  radial=math.hypot(x,y);boss=math.hypot(x,y-19)
  if min(abs(radial-40),abs(radial-10),abs(boss-6))<.035:return None
  if z>18:return z<22 and boss<6
  if radial>40 or radial<10:return False
  for cx,cy,z0,rf,k in [(30,0,6,3,11/12),(-18,-14,10,2,6/8)]:
   if z>z0:
    d=math.hypot(x-cx,y-cy)-(rf+k*(z-z0))
    if abs(d)<.035:return None
    if d<0:return False
  return True
 n=Counter()
 def probe(x,y,z):
  e=expected(x,y,z)
  if e is None:return
  need(s.isInside(V(x,y,z),1e-7)==e,('actual material/void witness',x,y,z,e));n['material' if e else 'void']+=1
 for z in (.3,5.8,6.2,9.8,10.2,14,17.8,18.2,21.8,22.2):
  for x in range(-39,40,4):
   for y in range(-39,40,4):probe(x+.31,y+.27,z)
 for cx,cy,z0,rf,k in [(30,0,6,3,11/12),(-18,-14,10,2,6/8)]:
  for z in np.linspace(z0+.1,17.9,8):
   for a in range(0,360,15):
    for d in (-.15,.15):
     r=rf+k*(z-z0)+d;probe(cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a)),float(z))
 for x,y,z,e in [(39.9,0,17.8,False),(39.9,0,10,True),(30,0,5.9,True),(30,0,6.1,False),(-18,-14,9.9,True),(-18,-14,10.1,False),(-25,-14,17.9,False),(-27,-14,17.9,True)]:need(s.isInside(V(x,y,z),1e-7)==e,'targeted floor/open edge witness')
 gs=views(s);sections=[]
 for g,areas,normal,pos in zip(gs[2:],([344.72727272727275,540],[2*math.sqrt(40**2-18**2)*18-8*(8+2)]),((0,-1,0),(1,0,0)),(0,-18)):
  need(eq(g['normal'],normal) and g['plane_coord_mm']==pos,'actual section address')
  aa=sorted(abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(l,l[1:])))/2 for l in closed_loops(g['section']))
  need(eq(aa,sorted(areas),1e-5),('section material islands',aa,areas));sections.append({'plane':pos,'normal':normal,'islands':len(aa),'areas_mm2':aa})
 return s,gs,{'faces':10,'actual_cones':cones,'analytic_volume_mm3':vol,'imported_volume_mm3':s.Volume(),'material_void_witnesses':dict(n),'actual_sections':sections}
T=lambda q:(175+2*q[0],250-2*q[1]);F=lambda q:(175+2*q[0],110-2*q[1]);A=lambda q:(435+2*q[0],185-2*q[1]);B=lambda q:(655+2*q[0],185-2*q[1]);C=lambda q:(450+5*(q[0]-37),390-5*(q[1]-13))
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one sheet');verify_form1(p,page_format='А1',designation='СПУРВ.0311',name='Диск кольцевой',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0311')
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
 t,f,a,b=gs;counts=[];samples=0
 for fn,z in [(T,t),(F,f),(A,a),(B,b),(C,a)]:
  rows=z.get('section',[]);h=z.get('full',z);n=0
  for row in rows+h['sharp']+h['silhouette']:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);nn=max(1,math.ceil(math.dist(q,r)/2));sites=[(q[0]+(r[0]-q[0])*i/(nn+1),q[1]+(r[1]-q[1])*i/(nn+1)) for i in range(1,nn+1)]
    if fn==C:sites=[v for v in sites if math.dist(v,(450,390))<46]
    if not sites:continue
    need(exact(q,r,.6),('native actual full contour',q,r))
    for v in sites:need(black(v),('physical contour ink',v));samples+=1
    n+=1
  counts.append(n)
 for q,r in [((95,128),(255,128)),((275,74),(275,110)),((130,66),(130,74)),((542,149),(542,173)),((750,149),(750,165))]:dim(q,r)
 for q,r in [((95,110),(95,130)),((255,110),(255,130)),((255,74),(277,74)),((255,110),(277,110)),((163,66),(128,66)),((163,74),(128,74)),((511.8,149),(544,149)),((501,173),(544,173)),((655+2*math.sqrt(40**2-18**2),149),(752,149)),((631,165),(752,165))]:need(exact(q,r,.30),'actual dimension extension')
 for tip,el,end in [(T((-10/math.sqrt(2),10/math.sqrt(2))),(121,204),(90,204)),(T((30-14/math.sqrt(2),14/math.sqrt(2))),(235,185),(275,185)),(T((-18-8/math.sqrt(2),-14-8/math.sqrt(2))),(108,312),(72,312)),(T((-6,19)),(145,178),(110,178))]:need(exact(tip,el,.30) and exact(el,end,.30),'actual feature leader');arr(tip,(tip[0]-el[0],tip[1]-el[1]))
 for q,d0,u in [(T((-45,0)),(0,-1),(1,0)),(T((45,0)),(0,-1),(1,0)),(T((-18,-44)),(-1,0),(0,1)),(T((-18,44)),(-1,0),(0,1))]:
  need(exact((q[0]-5*u[0],q[1]-5*u[1]),(q[0]+5*u[0],q[1]+5*u[1]),.8) and exact((q[0]-12*d0[0],q[1]-12*d0[1]),q,.30),'actual section address');arr(q,d0,True)
 ctr=A((37,13));need(exact((ctr[0]+19/math.sqrt(2),ctr[1]+19/math.sqrt(2)),(554,215),.30) and exact((554,215),(578,215),.30),'detail source shelf')
 for c0,r in [(ctr,19),((450,390),47.5)]:
  need(sum(abs(w-.3)<.004 and all(abs(math.dist(q,c0)-r)<.04 for q in (cc[0],cc[-1])) for cc,w in curves)==4,'physical detail circle')
 for fn,points in [(A,[(-30,8),(20,4),(36,3)]),(B,[(-30,8),(10,8),(20,12)]),(C,[(37,6),(39,10)])]:
  for q in points:
   xx,yy=fn(q);need(any(black((xx+dx,yy+dy),1) for dx in(-2,-1,0,1,2) for dy in(-1,0,1)),'material hatch real ink')
 for fn,q in [(A,(-5,9)),(A,(29,15)),(B,(-16,15)),(C,(35,14)),(C,(43,14))]:need(not black(fn(q),0),'void/behind unhatched')
 tr=p.get_texttrace()
 def tx(t,xy,baseline=False):
  h=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.4)]
  need(len(h)==1,('addressed text',t,xy));x0,y0,x1,y1=[round(q*4) for q in h[0]['bbox']];need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'actual text visible')
 targets=[('А-А',(435,98.2)),('Б-Б',(655,98.2)),('В',(566,210.2)),('В (5:1)',(450,325.2)),('⌀80',(175,125.5)),('18',(272.3,92)),('4',(127.3,70)),('12',(539.3,161)),('8',(747.3,157)),('⌀20',(105.5,201.6)),('P1',(255,182.6)),('P2',(90,309.6)),('E1',(127.5,175.6))]
 for tt,xy in targets:tx(tt,xy)
 for q,d0,u,label in [(T((-45,0)),(0,-1),(1,0),'А'),(T((45,0)),(0,-1),(1,0),'А'),(T((-18,-44)),(-1,0),(0,1),'Б'),(T((-18,44)),(-1,0),(0,1),'Б')]:tx(label,(q[0]-19*d0[0]+4*u[0],q[1]-19*d0[1]+4*u[1]+.2))
 xs=[60,95,145,195,245,295];ys=[379,394,409,424,439];rows=[['Поз.','X','Y','⌀1','⌀2'],['P1','30','0','28','6'],['P2','-18','-14','16','4'],['E1','0','19','12','-']]
 for yy in ys:need(exact((xs[0],yy),(xs[-1],yy),.60 if yy in(ys[0],ys[-1]) else .30),'physical table row')
 for xx in xs:need(exact((xx,ys[0]),(xx,ys[-1]),.60 if xx in(xs[0],xs[-1]) else .30),'physical table column')
 for i,row in enumerate(rows):
  for j,tt in enumerate(row):tx(tt,((xs[j]+xs[j+1])/2,ys[i]+9.1))
 for i,tt in enumerate(['1. X — вправо, Y — вверх на торцевом виде,','   начало координат — ось сквозного отверстия.','2. P1 и P2 — глухие прямые круговые конусы','   с плоским дном. Размер входа P1 относится','   к полной окружности до пересечения с краем.','3. Для P1, P2: ⌀1 — вход, ⌀2 — дно.','   Для E1: ⌀1 — наружный диаметр выступа.','4. Материал, Ra, допуски и технология не заданы.','5. Учебный лист. Не для производства.']):tx(tt,(652,444+9*i),True)
 return {'actual_native_segments':counts,'physical_contour_probe_count':samples,'actual_dimension_text_count':len(targets)+24,'hatch_witnesses':8,'white_witnesses':5,'aux':aux}
def main():
 step=ROOT/'SPURV-0311.step';pdf=ROOT/'SPURV-0311.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('outer','bore','boss_missing','boss_dia','boss_height','boss_shift','P1_missing','P2_missing','swap','closed','P1_shift','P1_depth','P1_opening','P1_floor','P2_depth','P2_opening','P2_floor','P2_mirror','P2_through'):
   f=td/'bad.step';make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('missing_rear_A','missing_hatch_A','missing_hatch_B','outer_text','thick_text','boss_h_text','bore_text','depth1_text','depth2_text','reverse_А','reverse_Б','swap_addresses','detail_missing','table_angle','table_mirror','table_swap'):
   f=td/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(94,108,100,112)),('masked_A_arrow',(84,245,86,254)),('masked_table',(207,398,235,407)),('masked_detail',(462,380,469,393))]:
   f=td/(mode+'.pdf');doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('authority_depth','authority_xy','authority_material','authority_release'):
   data=json.loads((ROOT/'requirements.json').read_text())
   if mode=='authority_depth':data['authority']['features'][1]['depth_mm']=13
   if mode=='authority_xy':data['authority']['features'][2]['axis_xy_mm']=[-18,14]
   if mode=='authority_material':data['authority']['material']='fabricated'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   req=td/'bad_req.json';req.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=req)
   except ValueError as e:need(not f.exists(),'no output on invalid raw authority');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0311','cad':m,'pdf':p,'glyph':g,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
