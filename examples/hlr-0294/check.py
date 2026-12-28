import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from geometry import cq,V,views,make_model,closed_loops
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
def unit(a):return a.normalized()
def model(path):
 s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType() for f in s.Faces())=={'PLANE':23,'CYLINDER':5,'TORUS':2},'true surface classes and count')
 bb=s.BoundingBox();need(eq((bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax),(0,0,0,100,100,30)),'bounds')
 ts=[];cs=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='TORUS':
   t=a.Torus();ts.append((t.MajorRadius(),t.MinorRadius(),t.Location().Coord(),t.Axis().Direction().Coord(),f.Area()))
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cs.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area()))
 for rr,p,n,area in [(20,(30,42,25),(0,0,1),20*4*math.pi**2/2),(20,(50,55,5),(1,0,0),4*math.pi/6*(20*math.pi-8))]:
  need(sum(abs(R-rr)<1e-6 and abs(r-4)<1e-6 and eq(x,p) and abs(abs(V(*d).dot(V(*n)))-1)<1e-7 and abs(A-area)<1e-5 for R,r,x,d,A in ts)==1,'true addressed toroidal bottom, axis and area')
 tc=(0,math.sqrt(3)/2,-.5)
 for p,n,area in [((0,22,25),(1,0,0),30*4*math.pi),((50,42,25),(0,1,0),13*4*math.pi),((50,65,5+10*math.sqrt(3)),tc,4*(11*math.pi/(math.sqrt(3)/2)+8*.5/(math.sqrt(3)/2)))]:
  need(sum(abs(r-4)<1e-6 and V(*n).cross(V(*x)-V(*p)).Length<1e-6 and abs(abs(V(*d).dot(V(*n)))-1)<1e-7 and abs(A-area)<(.01 if p[1]==65 else 1e-5) for r,x,d,A in cs)==1,'true addressed cylindrical bottom, axis and area')
 # Independent true local frames and normal section probe, no model builder coords.
 stations=[]
 for x in (2,7,15,23,28):stations.append((V(x,22,25),V(1,0,0),V(0,1,0),'straight1'))
 for a in (7,20,35,50,65,82):
  th=math.radians(a);stations.append((V(30+20*math.sin(th),42-20*math.cos(th),25),V(math.cos(th),math.sin(th),0),V(-math.sin(th),math.cos(th),0),'bend1'))
 for y in (43,46,49,52,54):stations.append((V(50,y,25),V(0,1,0),V(-1,0,0),'straight2'))
 for a in (3,8,13,18,24,28):
  th=math.radians(a);stations.append((V(50,55+20*math.sin(th),5+20*math.cos(th)),V(0,math.cos(th),-math.sin(th)),V(-1,0,0),'bend2'))
 for l in (1,3,5,7,9,10):stations.append((V(50,65+l*math.sqrt(3)/2,5+10*math.sqrt(3)-l/2),V(*tc),V(-1,0,0),'straight3'))
 def mat(p):return s.isInside(p,1e-7)
 count=Counter();sections=[]
 for p,t,b,k in stations:
  u=t.cross(b)
  # Independent normal stations inside or outside radius, including walls and open top.
  for ang in range(10,180,10):
   th=math.radians(ang);v=b*math.cos(th)-u*math.sin(th)
   need(not mat(p+v*3.75) and mat(p+v*4.25),('true normal radius',k,p.toTuple(),ang));count[k]+=2
  for z in (.5,2):
   for sign in (-1,1):need(not mat(p+u*z+b*(sign*3.75)) and mat(p+u*z+b*(sign*4.25)),('straight wall junction',k));count[k]+=2
  need(not mat(p) and not mat(p+u*1),'centerline contiguous void');count[k]+=2
 # Normal actual edge on straight and both bends (local plane). The section of curved swept torus at true normal is exact circle.
 for i in (2,7,13,18,24):
  p,t,b,k=stations[i];op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*p.toTuple()),gp_Dir(*t.toTuple())),False);op.Build();need(op.IsDone(),'real normal intersection');edges=cq.Shape.cast(op.Shape()).Edges()
  from OCP.BRepAdaptor import BRepAdaptor_Curve
  hits=[]
  for e in edges:
   if e.geomType()!='CIRCLE':continue
   c=BRepAdaptor_Curve(e.wrapped).Circle()
   if abs(c.Radius()-4)<1e-6 and eq(c.Location().Coord(),p.toTuple(),1e-5) and abs(abs(V(*c.Axis().Direction().Coord()).dot(t))-1)<1e-7:hits.append(e.Length())
  need(abs(sum(hits)-4*math.pi)<1e-5,('normal circular bottom actual edge',k,hits));sections.append({'address':k,'origin':p.toTuple(),'arc_length_mm':sum(hits),'radius_mm':4})
 # Pocket floor and wall independent witnesses, including real contact between steps and no route to independent P3.
 n=0
 for xa,xb,ya,yb,z in [(39,61,76,86,8),(39,61,86,94,12),(70,90,55,75,18)]:
  for x in np.linspace(xa+.5,xb-.5,8):
   for y in np.linspace(ya+.5,yb-.5,6):need(not mat(V(x,y,z+.25)) and mat(V(x,y,z-.25)),('addressed pocket floor',xa,ya));n+=2
 for y in np.linspace(55.4,74.6,20):
  for x in (60,64,69.5):need(mat(V(x,y,25)),('separating material bridge P3',x,y));n+=1
 for y in np.linspace(74.5,80,24):need(not mat(V(50,y,17)),('physical connection to P1',y));n+=1
 for x in np.linspace(39.5,60.5,22):need(not mat(V(x,86-.2,15)) and not mat(V(x,86+.2,15)),'P1-P2 actual connected void');n+=2
 # Independent planar wall positions, exact analytic addresses for cavity and isolation.
 for pt in [(38.75,82,20),(61.25,82,20),(50,94.25,20),(69.75,62,24),(90.25,62,24),(80,54.75,24),(80,75.25,24)]:need(mat(V(*pt)),('actual wall material',pt));n+=1
 return s,views(s),{'faces':30,'tori':ts,'cylinders':cs,'normal_witnesses':dict(count),'circular_normal_sections':sections,'pocket_and_connectivity_witnesses':n,'volume_mm3_diagnostic':s.Volume()}

F=lambda q:(85+2*q[0],105-2*q[1]);T=lambda q:(85+2*q[0],380-2*q[1]);A=lambda q:(410+2*q[0],150-2*q[1]);B=lambda q:(410+2*q[0],280-2*q[1]);C=lambda q:(410+2*q[0],410-2*q[1])
def pdfcheck(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one sheet');verify_form1(p,page_format='А1',designation='СПУРВ.0294',name='Блок с криволинейным пазом',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0294')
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
  return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in(-1,0,1) for dy in(-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=2):
  x,y=(round(v*U*4) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 def arr(t,d,big=False):
  dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;h=5.5 if big else 2.7;w=.85 if big else .55;base=(t[0]-dx*h,t[1]-dy*h);exp=[t,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)]
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
 top,front,a,b,c=gs;counts=[];rear=[]
 for fn,g in [(T,top),(F,front),(A,a),(B,b),(C,c)]:
  rows=g.get('section',[]);h=g.get('full',g);rows2=h['sharp']+h['silhouette'];n=0;rs=0
  sec=set()
  for row in rows:
   for x,y in zip(row,row[1:]):sec.add(tuple(sorted((tuple(round(v,3) for v in x),tuple(round(v,3) for v in y)))))
  for row in rows+rows2:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);need(exact(q,r,.6),('native CAD contour',q,r));need(all(black((q[0]+(r[0]-q[0])*i/(nn+1),q[1]+(r[1]-q[1])*i/(nn+1))) for nn in (max(1,math.ceil(math.dist(q,r)/2)),) for i in range(1,nn+1)),('visible native contour',q,r));n+=1
  for row in rows2:
   for x,y in zip(row,row[1:]):
    if tuple(sorted((tuple(round(v,3) for v in x),tuple(round(v,3) for v in y)))) not in sec:rs+=1
  counts.append(n);rear.append(rs)
 for x in (115,185):
  for y in (168,392):need(exact((x,y-5),(x,y+5),.8) and exact((x+12,y),(x,y),.30),'cut markers');arr((x,y),(-1,0),True)
 for x in (74,296):need(exact((x-5,252),(x+5,252),.8) and exact((x,264),(x,252),.30),'C cut markers');arr((x,252),(0,-1),True)
 for q,r in [((85,126),(285,126)),((311,180),(311,380)),((64,45),(64,105)),((85,410),(145,410)),((51,336),(51,380)),((208,270),(208,296)),((395,100),(395,150)),((622,264),(622,280)),((636,256),(636,280)),((624,374),(624,410))]:
  need(exact(q,r,.30),'dimension span');arr(q,(q[0]-r[0],q[1]-r[1]));arr(r,(r[0]-q[0],r[1]-q[1]))
 for tip,bend,end in [(T((30+20/math.sqrt(2),42-20/math.sqrt(2))),(210,361),(258,361)),(B((55+20*math.cos(math.radians(75)),5+20*math.sin(math.radians(75)))),(520+68/math.tan(math.radians(75)),202),(605,202)),((454,108),(454,77),(490,77))]:need(exact(tip,bend,.30) and exact(bend,end,.30),'real radius leader');arr(tip,(tip[0]-bend[0],tip[1]-bend[1]))
 arcstats=[]
 for ctr,lo,hi in [(T((30,42)),-90,0),(B((55,5)),60,90)]:
  iv=[]
  for cc,w in curves:
   if abs(w-.30)>.004 or any(abs(math.dist(q,ctr)-40)>.04 for q in (cc[0],cc[-1])):continue
   aa=sorted(math.degrees(math.atan2(ctr[1]-q[1],q[0]-ctr[0])) for q in (cc[0],cc[-1]))
   if lo-.04<=aa[0]<aa[1]<=hi+.04:iv.append(aa)
  iv.sort();need(len(iv)>=3 and abs(iv[0][0]-lo)<.04 and abs(iv[-1][1]-hi)<.04,'true curved axis dash-dot intervals');need(all(abs(40*math.radians(v[0]-u[1])-1.5)<.05 for u,v in zip(iv,iv[1:])),'actual arc gaps');arcstats.append(len(iv))
 tr=p.get_texttrace()
 def tx(t,xy,baseline=False):
  hits=[r for r in tr if ''.join(chr(c[0]) for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.32)]
  need(len(hits)==1,('addressed physical text',t,xy));x0,y0,x1,y1=[round(v*4) for v in hits[0]['bbox']];need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'text visible')
 targets=[('А-А',(510,68.197)),('Б-Б',(510,198.197)),('В-В',(510,328.197)),('100±0,2',(185,123.498)),('100±0,2',(308.298,280)),('30±0,1',(61.298,75)),('30±0,1',(115,407.499)),('22±0,1',(48.298,358)),('13±0,1',(205.298,283)),('R20±0,1',(234,358.599)),('R20±0,1',((520+68/math.tan(math.radians(75))+605)/2,199.599)),('25±0,1',(392.299,125)),('R4±0,05',(472,74.598)),('8±0,1',(619.298,272)),('12±0,1',(633.298,268)),('18±0,1',(621.299,392)),('А',(132,168.197)),('А',(132,392.197)),('Б',(202,168.197)),('Б',(202,392.197)),('В',(66,262.197)),('В',(304,262.197)),('П1',(185,217.098)),('П2',(185,199.099)),('П3',(245,249.099)),('П1',(56,465.099)),('П2',(56,474.099)),('П3',(56,483.099))]
 for t,xy in targets:tx(t,xy)
 for i,t in enumerate(['X=39–61; Y=76–86','X=39–61; Y=86–94','X=70–90; Y=55–75']):tx(t,(76,466+9*i),True)
 for i,t in enumerate(['1. R20 — радиусы оси круглого дна.','2. Поворот 1 в XY на 90°±1°.','   Поворот 2 в YZ вниз на 30°±1°.','3. Участки оси касательны; после поворота 2','   прямой участок до полости П1.','4. R4 задан в нормальном сечении паза.','5. X вправо, Y вверх на виде сверху; Z от низа.','6. Ra, материал и технология не заданы.','7. Учебный лист. Не для производства.']):tx(t,(652,444+9*i),True)
 # Actual raster hatch inside solid and no hatch in open grooves/pockets, avoid center/leader crossings.
 hc=0;vc=0
 for fn,solidpts,voidpts in [(A,[(y,z) for y in (8,35,70,90) for z in (5,10,15)],[(20,23),(23,27)]),(B,[(y,z) for y in (5,20,45,95) for z in (2,4,6)],[(50,27),(74,20),(80,16),(90,18)]),(C,[(x,z) for x in (6,20,34,65,95) for z in (4,8,12)],[(50,28),(80,25)])]:
  for q in solidpts:
   xx,yy=fn(q);need(any(black((xx+dx,yy+dy),1) for dx in(-2,-1,0,1,2) for dy in(-2,-1,0,1,2)),'real hatch ink');hc+=1
  for q in voidpts:need(not black(fn(q),1),('open void without hatch',q));vc+=1
 return {'native_contour_segment_counts':counts,'full_cut_rear_segment_counts_diagnostic':rear,'physical_dim_and_identifier_count':len(targets),'curve_dashdot_count':arcstats,'hatch_witnesses':hc,'void_witnesses':vc,'auxiliary':aux}

def main():
 step=ROOT/'SPURV-0294.step';pdf=ROOT/'SPURV-0294.pdf';s,gs,m=model(step);p=pdfcheck(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('radius1','radius2','angle2','shift_path','reverse_bend','radius_bottom','omit_bend','disconnected','join_both','pocket_depth','step_depth','fill_floor'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   try:model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode in ('missing_hatch','missing_rear','solid_axis_arc','wrong_length','wrong_location','wrong_r1','wrong_r2','wrong_bottom','wrong_pocket','swap_pockets','wrong_angle'):
   f=td/'bad.pdf';print('PDF',mode,flush=True);render(step,f,mode)
   try:pdfcheck(f,s,gs)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(84,200,86,210)),('masked_pocket_address',(75,462,130,469)),('masked_bend_angle',(652,458,725,463))]:
   f=td/'bad.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:pdfcheck(f,s,gs)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
 report={'status':'passed','model':m,'pdf':p,'glyph':g,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False};(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),sha(pdf))
if __name__=='__main__':main()
