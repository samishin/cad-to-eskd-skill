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
F=lambda q:(130+5*q[0],295-5*q[1]);T=lambda q:(130+5*q[0],430-5*q[1]);R=lambda q:(325+5*q[0],295-5*q[1]);A=lambda q:(515+5*q[0],295-5*q[1]);B=lambda q:(345+5*q[0],600-5*q[1]);C=lambda q:(720+5*q[0],295-5*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,t,r0,a,b,c=_view_cache[digest]
 for gg,fn in zip((f,t,r0),(F,T,R)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C')]:section0(s,gg,(lambda q:(345+4*q[0],600-4*q[1]))if m=='wrong_scale_B'and tag=='B'else fn,m,tag)
 for tx,x,y in [('А-А',515,113),('Б-Б'if m!='wrong_caption'else'А-А',345,414),('В-В',720,113)]:s.text(x,y,tx,7)
 s.hd(60,200,111,140,137,'⌀28'if m!='wrong_head_d'else'⌀30')
 s.hd(100,160,310,295,295,'⌀12')
 s.vd(40,125,295,100,100,'34'if m!='wrong_height'else'35')
 s.vd(82,175,295,60,100,'24')
 s.vd(178,230,245,155,155,'3')
 s.vd(178,245,295,155,160,'10')
 s.leader((155,237.5),(201,216),(242,216),'⌀10'if m!='wrong_groove'else'⌀11')
 # Capsule radius leader on actual top semicircle and depth on longitudinal cut.
 s.leader(T((0,7)),(209,383),(251,383),'R2'if m!='wrong_R'else'R3')
 s.vd(802,125,150,755,755,'5'if m!='wrong_C_depth'else'6')
 # Actual cut locations on top: A at y0, B at x=-10, V at x0.
 for q,out,xy in[((49,430),(-1,0),(35,448)),((211,430),(1,0),(225,448))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for xx,tag in[(80,'Б'),(130,'В')]:
  for q,out,xy in[((xx,350),(0,-1),(xx+11,343)),((xx,510),(0,1),(xx+11,528))]:cut_mark(s,q,out,(-1,0),tag,xy,m)
 s.line((250,192),(237,192),.30);big(s,(237,192),(-1,0));s.text(255,185,'Г',7);s.text(325,113,'Г',7)
 for fn in(F,R,A,C):s.center(fn((0,35)),fn((0,-1)),anchors=[fn((0,0)),fn((0,34))],solid=m=='solid_axis')
 s.center(T((-15,0)),T((15,0)),anchors=[T((0,0))],solid=m=='solid_axis')
 s.center(T((0,-15)),T((0,15)),anchors=[T((0,0)),T((0,-1)),T((0,5))],solid=m=='solid_axis')
 s.text(440,348,'Координаты и уровни, мм',3.5,False)
 table(s,(440,505,565,625,690),359,[('Элемент','X','Y','Z'),('Головка','0','0','24–34'),('A','X>6','*','30–34'),('Б','X<-6','*','*'),('C1','0','-1','29–34'),('C2','0','5','29–34'),('Канавка','0','0','10–13')])
 for i,tx in enumerate(['* A: нижняя плоскость Z=30+0,2(X-6).','* Б: нижняя плоскость Z=31-0,1Y.','A и Б ограничены окружностью R14.','C: две полуокружности R2, центры C1 и C2,','две касательные стороны, плоское дно Z29.','Канавка кольцевая по всей окружности.','Начало X,Y — ось; X вправо, Y вверх на виде сверху;','Z0 — нижний торец.']):s.text(440,451+9*i,tx,3.5,False)
 if m=='wrong_slope':s.text(270,540,'A: Z=30-0,2(X-6)',3.5,False)
 for i,tx in enumerate(['А-А: Y0; Б-Б: X=-10; В-В: X0.','Два наклонных участка независимы.']):s.text(270,530+9*i,tx,3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0412',name='',scale='5:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Штифт учебный','с двумя разнонаклонными','участками головки']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0412.step',ROOT/'SPURV-0412.pdf')
