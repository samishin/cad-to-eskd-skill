"""One A1, 2:1 actual assembly + explicitly nonnormative diagnostic location map."""
import math,csv,hashlib
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(80+2*p[0],135-2*p[1])
T=lambda p:(80+2*p[0],340-2*p[1])
A=lambda p:(440+2*p[0],140-2*p[1])
B=lambda p:(440+2*p[0],255-2*p[1])
M=lambda p:(80+p[0],510-p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
 seen=set()
 for line in g['sharp']+g['silhouette']:
  for aa,bb in zip(line,line[1:]):
   p,q=fn(aa),fn(bb);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen and math.dist(p,q)>1e-8:s.line(p,q,.6);seen.add(k)
def hatching(s,g,fn,sg):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if sg>0:
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
 else:
  for k in range(-594,842,4):s.line((k,0),(k+594,594),.3)
 s.c.restoreState()
def mark(s,tip,d,t,label):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),(x,y),.6)
 base=(x-5.2*dx,y-5.2*dy);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)],fill=1)
 s.text(*label,t,7)
def pos(s,anchor,elbow,end,n):
 s.line(anchor,elbow,.3);s.line(elbow,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
MARKS=[((150,150),(-1,0),'А',(166,148)),((150,350),(-1,0),'А',(166,348)),((66,244),(0,-1),'Б',(56,260)),((374,244),(0,-1),'Б',(386,260))]
POS=[(F((10,4)),(53,110),(34,110),1),(F((30,25)),(135,45),(115,45),2),(B((86,22)),(635,185),(654,185),3)]
W1=[((25,15),(40,15)),((55,15),(70,15)),((85,15),(100,15))]
W2=[((88,37),(88,45)),((88,57),(88,65))]
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
WCOLS=(440,480,525,590,655,830)
WROWS=[('Группа','Контакт','Координата','Длина / шаг','Интервалы, мм'),('W1','C12','Y15; Z8','15 / 30','X25–40; 55–70; 85–100'),('W2','C13','X88; Z8','8 / 20','Y37–45; 57–65')]
PCOLS=(440,480,535,590,645,830)
PROWS=[('Поз.','X','Y','Z','Описание'),('1','0','0','0','Плита основания'),('2','20','15','8','Нижний угол профиля'),('3','60','31','8','Нижний угол профиля')]
NOTES=['1. * Размеры для справок.',
'2. X, Y от левого нижнего угла плана;',
'    Z от нижней плоскости основания.',
'3. W1, W2 — учебные адреса участков.',
'    Тип, катет, сторона и способ сварки',
'    не заданы. Швы в STEP отсутствуют.',
'4. Контакт C23 — без сварки по заданию.',
'5. Деталировки, материал и контроль',
'    не утверждены.',
'6. Учебная КД. Не для производства.']
def diagnostic(s,mut=None):
 s.text(150,407,'Учебная карта участков — не обозначение шва',4.2)
 s.rect(*M((0,90)),*M((140,0)),.3)
 # Thin reference outlines omit scheduled edge portions entirely: not normative weld graphics.
 for a,b in [((20,15),(20,31)),((20,31),(120,31)),((120,31),(120,15)),((60,31),(60,75)),((60,75),(88,75)),((64,31),(64,75)),((84,31),(84,75))]:s.line(M(a),M(b),.3)
 # Indicate endpoints of scheduled edge as diagnostic baseline extension outside scheduled interval only.
 for a,b in [((20,15),(24,15)),((101,15),(120,15)),((88,31),(88,36)),((88,66),(88,75))]:s.line(M(a),M(b),.3)
 rows1=W1 if mut!='continuous_W1' else [((25,15),(100,15))]
 rows2=W2 if mut!='missing_W2' else W2[:1]
 if mut=='shift_W1':rows1=[((a[0]+1,a[1]),(b[0]+1,b[1])) for a,b in W1]
 for aa,bb in rows1+rows2:s.line(M(aa),M(bb),.6)
 if mut=='false_C23_weld':s.line(M((60,31)),M((88,31)),.6)
 # Plain, non-weld explanatory shelf and labels. No half arrow/circle/side symbols.
 s.line(M((32.5,15)),(106,523),.3);s.line((106,523),(124,523),.3);s.text(115,521.5,'W2' if mut=='swap_map_labels' else 'W1',3.5)
 s.line(M((88,41)),(235,463),.3);s.line((235,463),(251,463),.3);s.text(243,461.5,'W1' if mut=='swap_map_labels' else 'W2',3.5)
 s.line(M((74,31)),(233,486),.3);s.line((233,486),(270,486),.3);s.text(251.5,484.5,'C23 без сварки',3.5)
 s.text(150,536,'Масштаб карты 1:1. Условные адреса, не геометрия шва.',3.5)
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name'])
 f,t,a,b=view_data or actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T)
 for i,(data,fn) in enumerate(((a,A),(b,B))):
  g,sec=data
  for n,z in sec.items():
   if mut=='missing_hatch' and n=='P2_ANGLE':continue
   hatching(s,z,fn,1 if n=='P1_BASE' else -1)
  outline(s,g,fn)
 s.text(530,60,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(580,175,'Б–Б',7)
 for tip,d,t0,lab in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and t0=='А' else d,t0,lab)
 s.hd(80,360,365,340,340,'140*' if mut!='wrong_gabarit' else '141*')
 s.vd(45,160,340,80,80,'90*');s.vd(390,67,135,320,360,'34*')
 for anchor,elbow,end,n in POS:pos(s,anchor,elbow,end,1 if mut=='wrong_position' and n==3 else n)
 diagnostic(s,mut)
 wr=[tuple(row) for row in WROWS]
 if mut=='swap_schedule':wr[1],wr[2]=(wr[1][0],*wr[2][1:]),(wr[2][0],*wr[1][1:])
 if mut=='wrong_pitch':wr[2]=(*wr[2][:3],'8 / 25',wr[2][4])
 table(s,WCOLS,320,wr,'Адресная ведомость учебных участков')
 pr=[tuple(row) for row in PROWS]
 if mut=='wrong_coord':pr[3]=('3','61','31','8',pr[3][-1])
 table(s,PCOLS,365,pr,'Номинальное расположение деталей, мм')
 notes=list(NOTES)
 if mut=='invent_type':notes[4]='    ГОСТ 5264-80-Т1, катет 6.'
 if mut=='false_weld_note':notes[6]='4. Контакт C23 — сварной.'
 for i,q in enumerate(notes):s.text(652,445+8*i,q,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True)
 s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' — Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
 heading(33.6,'Документация')
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0347 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,row in enumerate(R['parts']):
  y=65.6+8*i;s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and i==1 else 1),3.4)
  s.text(184,y,'Не выпущ.' if mut!='fake_release' else 'Выпущен',2.4,False)
 if mut=='fake_weld_part':s.text(36,89.6,'4',3.4);s.text(112,89.6,'Сварной шов',3.3,False);s.text(178,89.6,'2',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
 render(ROOT/'SPURV-0346.step',ROOT/'SPURV-0346.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
