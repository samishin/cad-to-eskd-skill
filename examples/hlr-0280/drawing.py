import math,csv,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def F(p):return (80+2*p[0],110-2*p[1])
def T(p):return (80+2*p[0],310-2*p[1])
def A(p):return (80+2*p[0],410-2*p[1])
def B(p):return (520+2*p[0],310-2*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn,omit=False):
 for line in g['sharp']+g['silhouette']:
  # Only the third repeated group Б head is conventionally omitted on plan per 2.313 §1.2.
  if omit and all(math.dist(p,(112,37))<5.501 for p in line):continue
  for a,b in zip(line,line[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,sg,offset=0):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if sg>0:
  for k in range(offset,1450,4):s.line((k,0),(k-594,594),.3)
 else:
  for k in range(-594+offset,842,4):s.line((k,0),(k+594,594),.3)
 s.c.restoreState()
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy)
 s.text(x-16*dx,y-16*dy+1,t,7)
def pos(s,anchor,elbow,end,n):
 s.line(anchor,elbow,.3);s.line(elbow,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name'])
 f,t,a,b=view_data or actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T,omit=mut!='extra_repeated_head')
 for data,fn in ((a,A),(b,B)):
  g,sec,raw=data
  for n,z in sec.items():
   if mut=='missing_hatch' and n=='P2_MIDDLE':continue
   hatching(s,z,fn,-1 if n.startswith('P2') else 1,2 if n.startswith('P3') else 0)
  if mut=='hatched_rivets':
   for n,z in raw.items():
    if n.startswith(('P4_','P5_')):hatching(s,z,fn,1)
  outline(s,g,fn)
 s.text(240,374,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(590,267,'Б–Б',7)
 for tip in ((65,270),(415,270)):mark(s,tip,(0,-1),'А')
 for tip in ((270,156),(270,324)):mark(s,tip,(-1,0),'Б')
 # Actual gabarits are reference dimensions, not independent part dimensions.
 s.hd(80,400,348,310,310,'160*' if mut!='wrong_gabarit' else '161*');s.vd(45,170,310,80,80,'70*')
 # The observed round heads on the plan use center lines. The third representative is center-only.
 for g in R['groups']:
  for j,(x,y) in enumerate(g['centers_mm']):
   px,py=T((x,y));r=9 if g['position']==4 else 11
   s.center((px-r-3,py),(px+r+3,py),anchors=[(px,py)],solid=False)
   s.center((px,py-r-3),(px,py+r+3),anchors=[(px,py)],solid=False)
   label=g['id']
   if mut=='swap_group' and x==112:label='А'
   s.text(px+(-15 if g['position']==4 else 15),py-10,label,4.7)
 # Group A/B longitudinal fastener axes in actual respective cut sections.
 for x in (35,):
  px,py=A((x,0));s.center((px,py-27),(px,py+10),anchors=[(px,py)])
 for y in (30,44):
  px,py=B((y,0));s.center((px,py-29),(px,py+12),anchors=[(px,py)])
 # Position dots in real material or head surface; group labels separate.
 pos(s,T((5,65)),(54,141),(38,141),1)
 pos(s,T((15,55)),(106,128),(122,128),2)
 pos(s,T((78,50)),(203,139),(220,139),3)
 pos(s,T((37.5,50)),(177,190),(193,190),4 if mut!='wrong_position' else 5)
 pos(s,T((97.5,44)),(302,203),(318,203),5)
 # Group grip is reference from actual contact surfaces, not new manufacturing tolerance.
 # use two section dimensions clear of neighboring outlines.
 s.vd(420,396,410,380,400,'7*')
 s.vd(680,292,310,626,660,'9*')
 # Visible grouping addresses. All feature dimensions are educational nominal values; no standard class.
 table(s,(502,540,585,630,675,720,774,828),72,[('Гр.','Поз.','X, мм','Y, мм','Слои','Стержень','Пакет'),
 ('А','4','35±0,1','20±0,1','1, 2','⌀6*','7*'),('А','4','35±0,1','50±0,1','1, 2','⌀6*','7*'),('Б','5','95±0,1','30±0,1','1–3','⌀8*','9*'),('Б','5','95±0,1','44±0,1','1–3','⌀8*','9*'),('Б','5','112±0,1' if mut!='wrong_coordinate' else '113±0,1','37±0,1','1–3','⌀8*','9*')],'Адреса соединений',3.3)
 table(s,(502,544,620,696,762,828),151,[('Поз.','X, мм','Y, мм','Z*, мм','Габариты*'),
 ('1','0','0','0','160×70×4'),('2','10±0,1','10±0,1','4','140×50×3'),('3','70±0,1','17±0,1','7','60×36×2')],'Расположение пластин',3.3)
 table(s,(502,542,616,690,760,828),374,[('Группа','Стержень*','Пакет*','Низ*','Верх*'),('А','⌀6','7','⌀9×2','⌀9×2'),('Б','⌀8','9','⌀12×2,5','⌀11×3')],'Учебная геометрия крепежа',3.5)
 notes=['1. * Размеры для справок.', '2. X, Y от левого нижнего угла', '    нижней плиты; Z от её низа.', '3. А — поз. 4, Б — поз. 5.', '4. Заклёпки в осевом разрезе не', '    штриховать. Формы авторские.', '5. Материал, посадки и технология', '    клёпки не утверждены.', '6. Деталировочные чертежи отсутствуют.', '7. Учебная сборка. Не для производства.']
 for i,q in enumerate(notes):s.text(652,445+8.5*i,q,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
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
        s.text(178,y,str(4 if mut=='wrong_quantity' and row['position']==5 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    if mut=='fake_rivet_standard':s.text(36,113.6,'6',3.4);s.text(112,113.6,'ГОСТ 10299-80',3.3,False);s.text(178,113.6,'5',3.4)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0280.step',ROOT/'SPURV-0280.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
