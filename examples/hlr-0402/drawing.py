from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
def lines(s,rr,fn):
 for row in rr:
  # Edge-on analytic curves may be returned by HLR as hundreds of collinear samples.
  a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
  if l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2) and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):
   s.line(fn(a),fn(b),.60);continue
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section0(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;v=(x-5.5*dx,y-5.5*dy);s.poly([q,(v[0]-.85*dy,v[1]+.85*dx),(v[0]+.85*dy,v[1]-.85*dx)],fill=1)
def cut_mark(s,q,out,d,t,xy,m):
 # ГОСТ2.305 §6.5: arrow at 2.5 mm from OUTER end; stroke length8 (2.5+5.5), 2.303 table1.
 if m=='reverse_'+t:d=(-d[0],-d[1])
 x,y=q;ox,oy=out;dx,dy=d
 oa,ia=(5,5)if m=='bad_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.5)
 s.line((x+oa*ox,y+oa*oy),(x-ia*ox,y-ia*oy),.8);s.line((x-13*dx,y-13*dy),q,.30);big(s,q,d);s.text(*xy,t,7)
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
F=lambda q:(100+2*q[0],265-2*q[1]);S1=lambda q:(360+2*q[0],265-2*q[1]);S2=lambda q:(230+2*q[0],265-2*q[1]);T=lambda q:(100+2*q[0],365-2*q[1]);D=lambda q:(100+2*q[0],62-2*q[1]);A=lambda q:(500+2*q[0],265-2*q[1]);B=lambda q:(640+2*q[0],265-2*q[1]);C=lambda q:(500+2*q[0],365-2*q[1]);E=lambda q:(640+2*q[0],365-2*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,g,h,t,d,a,b,c,e=_view_cache[digest]
 for gg,fn in zip((f,g,h,t,d),(F,S1,S2,T,D)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C'),(e,E,'E')]:section0(s,gg,(lambda q:(640+3*q[0],365-3*q[1]))if m=='wrong_scale_E'and tag=='E'else fn,m,tag)
 for tx,x,y in [('Д',360,111),('А-А',500,111),('Б-Б'if m!='wrong_caption'else'А-А',640,111),('В-В',500,312),('Г-Г',640,312)]:s.text(x,y,tx,7)
 # Non-projected right view separately addressed by physical sight arrow; left view regular first-angle.
 q=(145,141);d=(1,0)if m=='reverse_sight'else(-1,0);s.line((q[0]-13*d[0],q[1]),q,.30);big(s,q,d);s.text(161,134,'Д',7)
 # True nominal outer diameters and total length, independent station table below.
 s.vd(40,125,265,76,80,'70'if m!='wrong_length'else'71')
 s.hd(76,124,111,125,125,'⌀24');s.hd(80,120,278,265,265,'⌀20')
 s.hd(64,136,290,233,233,'⌀36'if m!='wrong_d'else'⌀38')
 # P/Q are true open scallops. Arrow tips lie on actual cut contour, not an imaginary full hole.
 s.leader(C((13,0)),(555,321),(590,321),'P: R5'if m!='wrong_P_r'else'P: R6')
 s.leader(E((-14,0)),(585,414),(555,414),'Q: 8×12'if m!='wrong_Q_axes'else'Q: 12×8')
 c=D((2,1));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,6);el=plus(c,u,32);s.leader(q,el,(160,el[1]),'H: ⌀6'if m!='wrong_H_d'else'H: ⌀7')
 s.vd(644,253,265,650,650,'6'if m!='wrong_H_depth'else'7')
 # Cut marks in separate terminal plans (projection direction is first-angle).
 for q,out,xy in[((54,365),(-1,0),(44,382)),((146,365),(1,0),(158,382))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((54,60),(-1,0),(44,44)),((146,60),(1,0),(158,78))]:cut_mark(s,q,out,(0,1),'Б',xy,m)
 for yy,tag in[(209,'В'),(175,'Г')]:
  for q,out,xy in[((54,yy),(-1,0),(30,yy+18)),((146,yy),(1,0),(158,yy+18))]:cut_mark(s,(q[0],q[1]+(2 if m=='wrong_station'else 0)),out,(0,1),tag,xy,m)
 # Actual shared axis for all coaxial outer stages, independent eccentric H and scallop centers.
 for fn in(F,S1,S2):
  c=fn((0,0));top=fn((0,70));s.center((c[0]+(2 if m=='wrong_axis_address'and fn is F else 0),c[1]+3),(top[0]+(2 if m=='wrong_axis_address'and fn is F else 0),top[1]-3),anchors=[(c[0]+(2 if m=='wrong_axis_address'and fn is F else 0),c[1]),(top[0]+(2 if m=='wrong_axis_address'and fn is F else 0),top[1])],solid=m=='solid_axis')
 s.center((500,268),(500,122),anchors=[(500,265),(500,125)],solid=m=='solid_axis')
 for fn in(T,D,C,E):
  c=fn((0,0));sz=40;aa=[c]+([fn((18,0))]if fn is C else[fn((-18,0))]if fn is E else[]);s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=aa,solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 # H is exactly 12 mm at scale2, its own centreline; P/Q reference is a partial arc center.
 c=D((2,1));s.center((c[0]-10,c[1]),(c[0]+10,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-10),(c[0],c[1]+10),anchors=[c],solid=m=='solid_axis')
 for fn,xy,sz in[(C,(18,0),14),(E,(-18,0),16)]:
  c=fn(xy);s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 s.text(190,334,'Наружные ступени, мм',3.5,False)
 table(s,(190,230,270,314),344,[('Z1','Z2','⌀'),('0','16','20'),('16','56','36'),('56','70','24')])
 s.text(190,403,'Координаты центров и уровни, мм',3.5,False)
 table(s,(190,225,270,310,365),413,[('Эл.','X','Y','Z'),('P','18','0','22–34'),('Q','-18'if m!='wrong_Q_center'else'-17','0','39–51'),('H','2','-1','0–6')])
 s.text(190,469,'Начало — центр нижнего торца.',3.5,False);s.text(190,478,'X вправо, Y вверх на виде сверху.',3.5,False);s.text(190,487,'Z от нижней плоскости.',3.5,False)
 s.text(480,436,'P — открытая круговая выборка R5.',3.5,False)
 s.text(480,445,'Q — открытая эллиптическая выборка.',3.5,False);s.text(480,454,'   Полные оси X8, Y12.',3.5,False)
 s.text(480,463,'В-В: Z28; Г-Г: Z45.',3.5,False);s.text(480,472,'H — отдельное глухое отверстие.',3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0402',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Вал учебный с круговой','и эллиптической открытыми','выборками']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0402.step',ROOT/'SPURV-0402.pdf')
