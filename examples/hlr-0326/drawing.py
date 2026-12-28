from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from centerlines import center_segments
F=lambda q:(175+2*q[0],125-2*q[1]);T=lambda q:(175+2*q[0],300-2*q[1]);D=lambda q:(485+2*q[0],300-2*q[1]);A=lambda q:(440+2*q[0],125-2*q[1]);B=lambda q:(700+2*q[0],125-2*q[1])
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;u=(x-5.5*dx,y-5.5*dy);s.poly([q,(u[0]-.85*dy,u[1]+.85*dx),(u[0]+.85*dy,u[1]-.85*dx)],fill=1)
def mark(s,q,d,u,label,m):
 if m=='reverse_'+label:d=(-d[0],-d[1])
 sg=(-1 if q[0]<175 else 1) if label=='А' else (-1 if q[0]<485 else 1)
 draw_tick(s,q,(sg*u[0],sg*u[1]),5,m,first=(label=='А' and q[0]<175),width=.8,first_vector=(-u[0],-u[1]))
 s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(q[0]-20*d[0]+4*u[0],q[1]-20*d[1]+4*u[1]+2,label,7)
def axis_poly(s,pts,solid=False):
 # Physical dash-dot by cumulative arclength along an authored master polyline.
 lengths=[0.]
 for a,b in zip(pts,pts[1:]):lengths.append(lengths[-1]+math.dist(a,b))
 def at(t):
  import bisect
  i=min(len(pts)-2,max(0,bisect.bisect_right(lengths,t)-1));r=(t-lengths[i])/(lengths[i+1]-lengths[i]);return (pts[i][0]+r*(pts[i+1][0]-pts[i][0]),pts[i][1]+r*(pts[i+1][1]-pts[i][1]))
 for a,b in center_segments((0,0),(lengths[-1],0),solid=solid):
  ts=[a[0]]+[x for x in lengths if a[0]<x<b[0]]+[b[0]]
  for x,y in zip(ts,ts[1:]):s.line(at(x),at(y),.30)
def table(s,xs,y0,rows):
 dy=12
 for i in range(len(rows)+1):s.line((xs[0],y0+dy*i),(xs[-1],y0+dy*i),.60 if i in (0,len(rows)) else .30)
 for xx in xs:s.line((xx,y0),(xx,y0+dy*len(rows)),.60 if xx in(xs[0],xs[-1]) else .30)
 for i,row in enumerate(rows):
  for j,tt in enumerate(row):s.text((xs[j]+xs[j+1])/2,y0+8+dy*i,tt,3.5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(solid)
 outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,A,m,'A');section(s,b,B,m,'B')
 s.text(440,60,'А-А',7);s.text(700,60,'Б-Б',7);s.text(485,165,'В',7)
 s.hd(55,295,150,125,125,'⌀120' if m!='outer_text' else '⌀122');s.vd(315,89,125,295,295,'18' if m!='height_text' else '19')
 s.leader(T((-10/math.sqrt(2),10/math.sqrt(2))),(115,254),(75,254),'⌀20' if m!='bore_text' else '⌀22')
 for fn in (T,D):
  c=fn((0,0));s.center((c[0]-126,c[1]),(c[0]+126,c[1]),anchors=[c]);s.center((c[0],c[1]-126),(c[0],c[1]+126),anchors=[c])
 # Upper authored axis, thin dashed line. Border is true BRep HLR, not generated from this axis.
 pts=[T((law(a)*math.cos(math.radians(a)),law(a)*math.sin(math.radians(a)))) for a in range(-80,66)]
 axis_poly(s,pts,m=='solid_axis')
 theta=15;rr=law(theta)+3;q=T((rr*math.cos(math.radians(theta)),rr*math.sin(math.radians(theta))))
 s.leader(q,(287,250),(326,250),'P1' if m!='swap_labels' else 'P2')
 # Lower opposite view; y projection reversed relative to world. Two circular tangent axis pieces.
 pts=[D((-32+16*math.cos(math.radians(a)),-(4+16*math.sin(math.radians(a))))) for a in range(-90,1)]
 pts.extend(D((4+20*math.cos(math.radians(a)),-(4+20*math.sin(math.radians(a))))) for a in range(179,89,-1));axis_poly(s,pts,m=='solid_axis')
 q=D((-32+18/math.sqrt(2),-(4-18/math.sqrt(2))));s.leader(q,(397,338),(360,338),'P2' if m!='swap_labels' else 'P1')
 for cx,cy,label in [(-32,4,'С1'),(4,4,'С2')]:
  c=D((cx,-cy));s.center((c[0]-5,c[1]),(c[0]+5,c[1]),anchors=[c]);s.center((c[0],c[1]-5),(c[0],c[1]+5),anchors=[c]);s.text(c[0]+10,c[1]-4,label,3.5) if label=='С1' else s.text(c[0]+17,c[1]+1,label,3.5)
 # Actual source A radial plane through theta45, B through lower tangent seam y=4.
 rt2=math.sqrt(2);u=(1/rt2,-1/rt2);dr=(-1/rt2,-1/rt2)
 for sg in (-1,1):
  q=(175+sg*135*u[0],300+sg*135*u[1]);mark(s,q,dr,u,'А',m)
 for q in (D((-66,-4)),D((66,-4))):mark(s,q,(0,1),(1,0),'Б',m)
 # Auxiliary opposite view label from actual front bottom direction; no dimensions of a shortened projection.
 tip=(245,129);tail=(245,142);s.line(tail,tip,.30);big(s,tip,(0,-1) if m!='reverse_V' else (0,1));s.text(257,143,'В',7)
 # True radial width at theta45/normal width at tangent seam on real sections.
 r=law(45);s.hd(440+2*(r-3),440+2*(r+3),75,89,89,'6' if m!='width1_text' else '7')
 s.hd(700-36,700-28,145,125,125,'4' if m!='width2_text' else '5')
 # Depths in separate address table (not duplicate numeric dimensions). Coordinate origins and law given explicitly.
 xs=[60,132,215,295];rows=[('Дорожка','Торец','Глубина'),('P1','Верхний','4'),('P2','Нижний','5')]
 if m=='wrong_depth':rows[2]=('P2','Нижний','6')
 if m=='wrong_face':rows[1]=('P1','Нижний','4')
 s.text(60,443,'Номинальные параметры, мм',3.5,False);table(s,xs,452,rows)
 s.text(60,501,'P1: r = 28 + 3 sin(2θ + 20°), мм.' if m!='wrong_amplitude' else 'P1: r = 28 + 4 sin(2θ + 20°), мм.',3.5,False)
 s.text(60,511,'Угловой интервал P1: от -80° до 65°.',3.5,False)
 s.text(60,521,'Ширина P1 — радиальная, не нормальная.',3.5,False);s.text(60,531,'θ от +X против часовой стрелки.',3.5,False)
 xs2=[365,412,455,498,541,584,628];rows=[('Дуга P2','Xц','Yц','R','Начало','Конец'),('С1','-32','4','16','-90°','0°'),('С2','4','4','20','180°','90°')]
 if m=='wrong_arc':rows[2]=('С2','4','4','21','180°','90°')
 s.text(365,443,'Центры и радиусы дуг P2, мм',3.5,False);table(s,xs2,452,rows)
 s.text(365,501,'Дуга С1 — против часовой стрелки;',3.5,False);s.text(365,511,'дуга С2 — по часовой стрелке.',3.5,False);s.text(365,521,'Общая касательная в (-16; 4) мм.',3.5,False);s.text(365,531,'Ширина P2 — нормальная к оси.',3.5,False)
 notes=['1. X вправо на обоих торцевых видах.','   Y вверх на виде сверху, вниз на виде В.','   Начало координат — ось диска.','2. P1 — гармонический закон, P2 — две дуги.','   Концы обеих дорожек незамкнутые.','3. P1 в STEP представлен сплайном;','   аналитическое задание — определяющее.','4. Материал, Ra, допуски и технология не заданы.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='   Концы обеих дорожек замкнутые.'
 for i,tx in enumerate(notes):s.text(652,444+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0326.step',ROOT/'SPURV-0326.pdf')
