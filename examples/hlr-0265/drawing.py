from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from form2_layout import form2
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
from functools import lru_cache
import csv

def F(q):return(140+2*q[0],195-2*q[1])
def T(q):return(140+2*q[0],307-2*q[1])
def A(q):return(438+2*q[0],215-2*q[1])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(x/m for x in a)
def polar(c,r,d):t=math.radians(d);return(c[0]+r*math.cos(t),c[1]-r*math.sin(t))
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
 for poly in g['sharp']+g['silhouette']:
  for a,b in zip(poly,poly[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatch(s,g,fn,sg,pitch):
 path=s.c.beginPath()
 for l in closed_loops(g['section']):
  q=[fn(z) for z in l];path.moveTo(*s.p(*q[0]));[path.lineTo(*s.p(*v)) for v in q[1:]];path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(-500,1200,pitch):s.line((k,0),(k-sg*420,420),.22)
 s.c.restoreState()
def mark(s,x,y,t,n):
 s.line((x-3,y),(x+3,y),.8);s.line((x,y-9*n),(x,y),.22);s.arrow(x,y,0,n);s.text(x,y-17*n,t,7)
def pos(s,tip,el,end,n):
 s.line(tip,el,.22);s.line(el,end,.22);s.c.circle(*s.p(*tip),.6*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def half_arrow(s,tip,el,double=False):
 n=unit(sub(tip,el));a=add(tip,n,-2.9);side=(-n[1],n[0]);s.poly([tip,a,add(a,side,.85)],fill=1)
 if double:s.poly([tip,a,add(a,side,-.85)],fill=1)
def weld(s,tip,el,end,closed,mut):
 n=unit(sub(tip,el));h=unit(sub(end,el));radius=2 if mut!='wrong_circle_size' else 1
 if closed:
  s.line(tip,add(el,n,radius),.22);s.line(add(el,h,radius),end,.22);s.circle(*el,radius,.22)
 else:s.line(tip,el,.22);s.line(el,end,.22)
 half_arrow(s,tip,el,mut=='double_arrow')
 x=min(el[0],end[0])+2;y=el[1]-1.5
 if mut=='wrong_side':y=el[1]+6.5
 tag='ГОСТ 5264-80-Т1-' if mut!='wrong_type' else 'ГОСТ 5264-80-Т3-'
 s.text(x,y,tag,3.5,False);x+=pdfmetrics.stringWidth(tag,'Drawing',3.5*U/CAP)/U+1
 s.line((x,y),(x,y-3.5),.22);s.line((x,y-3.5),(x+3.5,y),.22);s.line((x+3.5,y),(x,y),.22);s.text(x+4.5,y,'5' if mut!='wrong_leg' else '4',3.5,False)
 return x,y

def render(step,pdf,mut=None):
 f,t,(g,sec)=actual(str(Path(step).resolve()),sha(step));s=S(pdf);s.c.setTitle(R['drawing_designation']+' - '+R['name']);s.rect(20,5,589,415,.6)
 outline(s,f,F);outline(s,t,T)
 for n,p in sec.items():
  if mut=='missing_hatch' and n=='P2_POST':continue
  hatch(s,p,A,-1 if n=='P2_POST' else 1,3 if n=='P3_GUSSET' else 4)
 outline(s,g,A);s.text(438,58,'А-А',7)
 for x in (34,246):mark(s,x,307,'А',-1 if mut!='reverse_cut' else 1)
 for fn,c in ((F,(140,127)),(A,(438,147))):
  x,y=c;draw_center(s,(x,y-75),(x,y+75),anchors=[c])
 draw_center(s,(34,307),(246,307),anchors=[(140,307)]);draw_center(s,(140,219),(140,389),anchors=[(140,307)])
 for x in (-40,40):
  for y in (-30,30):
   a,b=T((x,y));draw_center(s,(a-11,b),(a+11,b),anchors=[(a,b)]);draw_center(s,(a,b-11),(a,b+11),anchors=[(a,b)])
 s.vd(28,59,195,104,40,'68*');s.hd(40,240,405,387,387,'100*')
 s.vd(274,227,387,240,240,'80*');s.hd(60,220,397,367,367,'80±0,1');s.vd(257,247,367,220,220,'60±0,1')
 s.leader(polar(T((-40,30)),8,135),(57,218),(95,218),'4 отв. ⌀8±0,1')
 s.hd(438,490,240,215,215 if mut=='old_sole_extension' else 199,'26±0,1')
 pos(s,F((-35,3)),(57,207),(29,207),1);pos(s,F((-12,40)),(81,88),(52,88),2);pos(s,F((32,18)),(246,131),(269,131),3 if mut!='wrong_pos' else 2)
 ctip=F((-18,8)) if mut!='wrong_weld_address' else F((-13,8));otip=T((35,-3)) if mut!='wrong_open_address' else T((35,3))
 weld(s,ctip,(83,148),(30,148),mut not in ('missing_circle','swap_closed'),mut);weld(s,otip,(286,245),(341,245),mut=='extra_circle' or mut=='swap_closed',mut)
 notes=['1. * Размеры для справок.','2. Отверстия симметричны относительно осей плиты.','3. Кольцевой шов — по наружной кромке стойки.','4. Короткий шов — по ближней кромке подошвы','    косынки (на виде сверху), длина 18 мм.','5. Ось стойки от центра плиты: ±0,1 мм по двум осям.','    Середина косынки по ширине плиты: ±0,1 мм.','6. Остальные кромки не сваривают по заданию.','7. Швы в STEP условно не смоделированы.','    Материал, технология, контроль не утверждены.','8. Деталировка не входит в комплект.','9. Учебная сборка. Не для производства.']
 if mut=='wrong_tt_open':notes[4]='    косынки (на виде сверху), длина 28 мм.'
 if mut=='wrong_tt_side':notes[3]='4. Короткий шов — по дальней кромке подошвы'
 for i,v in enumerate(notes):s.text(405,260+7.5*i,v,3.3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision=R['revision']);s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
 heading(33.6,'Документация');s.text(23,41.6,'А2',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False);heading(57.6,'Детали')
 for i,row in enumerate(R['parts']):
  y=65.6+8*i;s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and row['position']==3 else row['quantity']),3.4);s.text(184,y,'Не выпущ.',2.4,False)
 if mut=='fake_bead':s.text(36,89.6,'4',3.4);s.text(112,89.6,'Сварной шов',3.3,False);s.text(178,89.6,'1',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],p['occurrence'],p['designation']] for p in R['parts'])
if __name__=='__main__':
 render(ROOT/'SPURV-0265.step',ROOT/'SPURV-0265.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
