"""Linked detail sheets for author-declared P1/P2 only; no extra corpus records."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,read_part,p1_views,p2_views
from drawing import outline,hatch,mark,segments,add
from sheet_style import S,U
from paper_form1_layout import form1
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@lru_cache(maxsize=3)
def observed(path,digest,part):
 s=read_part(path);return p1_views(s) if part=='P1' else p2_views(s)
L=lambda p:(70+2*p[0],300-2*p[1])
L1=lambda p:(70+2*p[0],85-2*p[1])
L2=lambda p:(70+2*p[0],130-2*p[1])
J=lambda p:(100+2*p[0],100-2*p[1])
J1=lambda p:(100+2*p[0],210-2*p[1])
J2=lambda p:(270+2*p[0],100-2*p[1])
P1MARKS=[((50,250),(0,-1),(-1,0),'А',(38,262)),((370,250),(0,-1),(1,0),'А',(382,262)),((50,202),(0,-1),(-1,0),'Б',(38,214)),((370,202),(0,-1),(1,0),'Б',(382,214))]
P2MARKS=[((136,174),(-1,0),(0,-1),'А',(150,169)),((136,286),(-1,0),(0,1),'А',(150,294))]
P1LEADS=[(L((12-3/math.sqrt(2),12-3/math.sqrt(2))),(74,296),(45,296),'4 отв. Ø6'),(L((30-5/math.sqrt(2),25+5/math.sqrt(2))),(108,228),(82,228),'S1 R5'),(L((81,52)),(260,178),(284,178),'S2')]
P2LEADS=[(J1((-4/math.sqrt(2),4/math.sqrt(2))),(79,189),(48,189),'T1 R4'),(J1((17,-26)),(165,252),(188,252),'T2')]
P1NOTES=['1. Материал, допуски, шероховатость',
'    и технологические данные не заданы.',
'2. Учебная деталировка. Не для производства.']
P2NOTES=['1. * Размеры для справок.',
'2. Материал, допуски, шероховатость',
'    и технологические данные не заданы.',
'3. Учебная деталировка. Не для производства.']
HROWS=[('Отв.','X, мм','Y, мм'),('1','12','12'),('2','128','12'),('3','12','58'),('4','128','58')]
HCOLS=(410,455,517,575)
P1DATA=['S1: центры (30; 25) и (105; 25).','R5 на обоих концах; паз сквозной.','S2: X42–120; Y46–52; сквозной.','Углы S2 номинально острые.','Отверстия — сквозные Ø6.','X, Y от нижнего левого угла плана.']
PCOLS=(390,438,500,550,585)
PROWS=[('Элемент','X, мм','Y, мм','Z, мм'),('Лапа','-8–30','-10–30','0–5'),('Стойка','-8–30','25–30','5–17'),('T1','0; 18','0','-6–0'),('T2','12–22','22–26','-6–0')]
P2DATA=['T1: центры (0; 0), (18; 0), R4 на обоих концах.','T2: прямоугольный выступ, номинально острые углы.','Начало О — центр левого полукруга T1','на плоскости Z=0 лапы. X вправо, Y вниз на виде В.','Z отсчитывается от нижней плоскости лапы.']
def text_table(s,cols,y,rows,h=10):
 for x in cols:s.line((x,y),(x,y+h*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+h*i),(cols[-1],y+h*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+7.5+h*i,t,3.5)
def center(s,p,L):
 x,y=p;s.center((x-L,y),(x+L,y),anchors=[p]);s.center((x,y-L),(x,y+L),anchors=[p])
def long_center(s,a,b,L):
 s.center((a[0]-L,a[1]),(b[0]+L,b[1]),anchors=[a,b])
 for x,y in (a,b):s.center((x,y-L),(x,y+L),anchors=[(x,y)])
def make_sheet(path,part):
 s=S(path,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));r=R['definitions'][part];s.c.setTitle(r['designation']+' — '+r['name']);s.rect(20,5,589,415,.6);return s
def finish(s,part):
 r=R['definitions'][part];form1(s,designation=r['designation'],name=r['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
def cut(s,z,fn,mut=None):
 g,sec=z
 if mut!='missing_hatch':
  for zz in sec.values():hatch(s,zz,fn,1)
 if mut=='section_only':
  for zz in sec.values():outline(s,zz,fn,('section',))
 else:outline(s,g,fn)
def render_part(step,pdf,part,mut=None,*,view_data=None):
 s=make_sheet(pdf,part);v=view_data or observed(str(Path(step).resolve()),sha(step),part)
 if part=='P1':
  t,a,b=v;outline(s,t,L)
  cut(s,a,L1,mut);cut(s,b,L2)
  s.text(210,58,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(210,103,'Б–Б',7)
  for tip,d,o,lab,anchor in P1MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
  for i,xy in enumerate([(12,12),(128,12),(12,58),(128,58)],1):
   center(s,L(xy),8.5);x0,y0=L(xy);s.text(x0+13,y0-10,str(i),3.5)
  long_center(s,L((30,25)),L((105,25)),12.5)
  for anchor,el,end,t0 in P1LEADS:s.leader(anchor,el,end,'S1 R4' if mut=='wrong_radius' and t0=='S1 R5' else t0)
  s.hd(70,350,322,300,300,'140' if mut!='wrong_length' else '141');s.vd(400,160,300,350,350,'70');s.vd(375,69,85,350,350,'8')
  s.text(410,150,'Координаты центров отверстий',4.2,False);text_table(s,HCOLS,157,HROWS)
  for i,t0 in enumerate(P1DATA):s.text(410,222+8*i,t0 if mut!='wrong_S2_address' or i!=2 else 'S2: X42–119; Y46–52; сквозной.',3.5,False)
  for i,t0 in enumerate(P1NOTES):s.text(410,322+9*i,t0,3.5,False)
 else:
  f,b,a=v;outline(s,f,J);outline(s,b,J1);cut(s,a,J2,mut)
  s.text(290,52,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(122,169,'В',7)
  for tip,d,o,lab,anchor in P2MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' else d,o,lab,anchor,mut)
  tip=(120,132);d=(0,-1);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.line(add(tip,d,-12),tip,.3);s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(136,140,'В',7)
  # Bottom projection local actual Y is reversed, physical x-direction retained.
  long_center(s,J1((0,0)),J1((18,0)),10.5)
  for anchor,el,end,t0 in P2LEADS:s.leader(anchor,el,end,'T1 R5' if mut=='wrong_radius' and t0=='T1 R4' else t0)
  # Origin O at actual left capsule center, not a datum. Leader dot is an address reference.
  o=J1((0,0));s.line(o,(78,230),.3);s.line((78,230),(49,230),.3);s.c.circle(*s.p(*o),.45*U,stroke=0,fill=1);s.text(63.5,228.5,'О (0; 0)',3.5)
  s.hd(84,160,125,100,100,'38*' if mut!='wrong_length' else '39*');s.vd(55,66,112,84,92,'23*')
  s.vd(190,190,270,160,160,'40*')
  s.vd(350,66,90,330,330,'12*');s.vd(368,90,100,330,330,'5*');s.vd(350,100,112,330,322,'6*')
  s.text(390,151,'Локальные координаты, мм',4.2,False);text_table(s,PCOLS,158,PROWS)
  for i,t0 in enumerate(P2DATA):s.text(390,224+8*i,t0 if mut!='wrong_T2_address' or i!=1 else 'T2: ширина 5, неподтверждённое изменение.',3.5,False)
  for i,t0 in enumerate(P2NOTES):s.text(410,307+9*i,t0,3.5,False)
 finish(s,part)
if __name__=='__main__':
 render_part(ROOT/'P1.step',ROOT/'P1.pdf','P1');render_part(ROOT/'P2.step',ROOT/'P2.pdf','P2')
