import math,csv,hashlib
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,views,read_occurrences,closed_loops,xy
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(115+2*p[0],112-2*p[1])
T=lambda p:(115+2*p[0],375-2*p[1])
A=lambda p:(475+2*p[0],142-2*p[1])
B=lambda p:(475+2*p[0],307-2*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
 seen=set()
 for line in g['sharp']+g['silhouette']:
  for a,b in zip(line,line[1:]):
   if math.dist(a,b)<1e-8:continue
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen:s.line(p,q,.6);seen.add(k)
def hatch(s,g,fn,sg,pitch=5):
 p=s.c.beginPath()
 for row in closed_loops(g['section']):
  pts=[fn(q) for q in row];p.moveTo(*s.p(*pts[0]))
  for q in pts[1:]:p.lineTo(*s.p(*q))
  p.close()
 s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
 if sg>0:
  for k in range(0,1440,pitch):s.line((k,0),(k-594,594),.3)
 else:
  for k in range(-594,842,pitch):s.line((k,0),(k+594,594),.3)
 s.c.restoreState()
def cut(s,g,fn,mut=None,name='A'):
 for n,z in g['sections'].items():
  if mut=='missing_hatch' and n=='P2_ROLLER_1':continue
  # Solid longitudinal axles are shown uncut per 2.305 §9.6.
  if n.startswith(('P3','P4')) and mut!='hatch_pin':continue
  sg=1 if n.startswith('P1') else -1
  pitch=3 if n.startswith(('P5','P6')) else 5
  hatch(s,z,fn,sg,pitch)
 if mut==name+'_section_only':
  for z in g['sections'].values():
   for l in closed_loops(z['section']):
    for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def direction_arrow(s,tip,d,length=16,head=5.2):
 x,y=tip;dx,dy=d;half=math.tan(math.radians(9))*head
 s.line((x-length*dx,y-length*dy),tip,.3)
 s.poly([tip,(x-head*dx-half*dy,y-head*dy+half*dx),(x-head*dx+half*dy,y-head*dy-half*dx)],fill=1)
def mark(s,az,r,lab,mut=None):
 a=math.radians(az);u=(math.cos(a),-math.sin(a));d=(-math.sin(a),-math.cos(a));tip=T(xy(r,az))
 out=(u[0]*(1 if r>0 else -1),u[1]*(1 if r>0 else -1));x,y=tip
 s.line((x+2.5*out[0],y+2.5*out[1]),(x-5.5*out[0],y-5.5*out[1]),.8)
 direction_arrow(s,tip,(-d[0],-d[1]) if mut=='reverse_'+lab else d,12)
 # Labels separately placed, not on trace.
 pos=(x+12,y+7) if r>0 else (x-12,y+4)
 s.text(*pos,lab,7)
def pos(s,anchor,bend,end,n):
 s.line(anchor,bend,.3);s.line(bend,end,.3);s.c.circle(*s.p(*anchor),.55*U,stroke=0,fill=1);s.text((bend[0]+end[0])/2,bend[1]-1.5,str(n),5)
def radius(s,r,az,bend_radius,endx,label,mut=None):
 tip=T(xy(r,az));bend=T(xy(bend_radius,az));end=(endx,bend[1]);s.leader(tip,bend,end,label)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
 t,f,aa,bb=actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T);cut(s,aa,A,mut,'A');cut(s,bb,B,mut,'B')
 s.text(585,64,'А–А' if mut!='bad_cut_label' else 'Б–Б',7);s.text(585,229,'Б–Б',7)
 for az,rad,lab in [(30,117,'А'),(30,-20,'А'),(60,117,'Б'),(60,-30,'Б')]:mark(s,az,rad,lab,mut)
 # Principal assembly envelope as reference, no actual working tolerance.
 s.hd(115,335,398,375,375,'110*' if mut!='wrong_envelope' else '111*')
 s.vd(60,155,375,115,115,'110*')
 s.vd(358,54,112,221,335,'29*' if mut!='wrong_height' else '28*')
 # Explicit polar center and axle centers. Thin construction rays on plan do not claim motion.
 s.line((107,375),(123,375),.3);s.line((115,367),(115,383),.3);s.text(105,386,'O',5)
 for r,az in [(55,30),(94,60)]:
  x,y=T(xy(r,az));s.center((x-22,y),(x+22,y),anchors=((x,y),));s.center((x,y-22),(x,y+22),anchors=((x,y),))
 # Static support and repeated roller position addresses.
 pos(s,T(xy(102,45)),(294,137),(322,137),1)
 pos(s,A((49,14)),(550,56),(530,56),1 if mut=='wrong_position' else 2)
 # Positions on actual full axial cuts: axle solid head and ring material.
 pos(s,A((55,18.5)),(650,55),(675,55),3)
 pos(s,A((60,9.5)),(615,165),(640,165),5)
 pos(s,B((94,27.5)),(710,236),(735,236),4)
 pos(s,B((99,14)),(710,326),(735,326),6 if mut!='wrong_spacer_pos' else 5)
 s.leader(T(xy(55,30)),(225,293),(239,293),'С1' if mut!='swap_station_label' else 'С2')
 s.leader(T(xy(94,60)),(230,190),(244,190),'С2' if mut!='swap_station_label' else 'С1')
 # Actual track radius callouts on plan, radial leaders to true cylindrical edge.
 radius(s,45,13,120,380,'Д1 R45*' if mut!='wrong_track_label' else 'Д1 R46*')
 radius(s,84,78,120,230,'Д2 R84*')
 # Roller diameter reference on A-A, true extent perpendicular to axle.
 s.hd(565,605,76,108,108,'Ø20*' if mut!='wrong_roller_d' else 'Ø21*')
 # Reference axial heights of spacers on both cuts; mount dimensions based on nominal geometry.
 # Vertical lines placed inside free radial gap to avoid through-material extensions.
 s.line((597,120),(613,120),.3);s.line((597,126),(613,126),.3);s.line((611,115),(611,131),.3);s.arrow(611,120,0,1);s.arrow(611,126,0,-1);s.dtext(609.2,123,'3*' if mut!='wrong_spacer_h' else '4*',True)
 s.vd(687,267,291,675,675,'12*')
 # Table reference addresses for static assembly geometry (not kinematic paths).
 cols=(460,488,525,574,625,688,807);yy=363;rows=[('Станция','Дорожка','R оси*','Угол*','Z ролика*','Z дорожки*'),('С1','Д1','55','30°','11...17','8...18'),('С2','Д2','94','60°','20...26','8...28')]
 if mut=='swap_tracks_table':rows[1]=('С1','Д2','55','30°','11...17','8...18')
 if mut=='wrong_station_table':rows[2]=('С2','Д2','94','61°','20...26','8...28')
 s.text((cols[0]+cols[-1])/2,355,'Справочные координаты станций (мм)',5)
 for x in cols:s.line((x,yy),(x,yy+12*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],yy+12*i),(cols[-1],yy+12*i),.3)
 for i,row in enumerate(rows):
  for j,lab in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+8+12*i,lab,3.5)
 notes=['1. * Размеры для справок.','2. Радиусы и углы станций от O,','    углы от луча вправо, против часовой.','3. Д1, Д2 — геометрические дорожки.','    С1, С2 — независимые оси роликов.','4. Контакты только номинальные.','    Движение и крепление не подтверждены.','5. Материал, посадки и нагрузки','    не заданы. Деталировка не выпущена.','6. Учебная сборка. Не для производства.']
 if mut=='bad_TT':notes[5]='4. Контакты рабочие, зазор подтвержден.'
 for i,q0 in enumerate(notes):s.text(388 if mut=='old_tt' else 718,465+i*6.5,q0,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True,audit_mutation=mut);s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
 s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
 heading(33.6,'Документация')
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,row in enumerate(R['parts']):
  y=65.6+8*i
  s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
  s.text(178,y,str(1 if mut=='wrong_quantity' and row['position']==2 else row['quantity']),3.4)
  s.text(184,y,'Не выпущ.',2.4,False)
 if mut=='fake_part':s.text(36,113.6,'7',3.4);s.text(112,113.6,'Шайба',3.3,False);s.text(178,113.6,'1',3.4)
 if mut=='bad_designation':s.text(42,113.6,'СПУРВ.0283.99',3.3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
 render(ROOT/'SPURV-0283.step',ROOT/'SPURV-0283.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
