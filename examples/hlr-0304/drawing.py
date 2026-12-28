import math,csv,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def F(p):return (95+2*p[0],170-2*p[1])
def T(p):return (95+2*p[0],350-2*p[1])
def A(p):return (475+2*p[0],350-2*p[1])
def B(p):return (390+2*p[0],515-2*p[1])
def E(p):return (690+2*p[0],170-2*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
 for line in g['sharp']+g['silhouette']:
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
 f,t,e,a,b=view_data or actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 for g,fn in ((f,F),(t,T),(e,E)):outline(s,g,fn)
 for data,fn in ((a,A),(b,B)):
  g,sec,raw=data
  for n,z in sec.items():
   if mut=='missing_hatch' and n=='P2_LEFT':continue
   hatching(s,z,fn,-1 if n.startswith(('P2','P3')) else 1)
  outline(s,g,fn)
 s.text(595,194,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(510,365,'Б–Б',7)
 for tip in ((72,310),(360,310)):mark(s,tip,(0,-1),'А')
 for tip in ((72,266),(360,266)):mark(s,tip,(0,-1),'Б')
 s.hd(87,343,197,118,94,'128*' if mut!='wrong_gabarit' else '127*')
 s.vd(48,222,350,95,95,'64*');s.vd(380,40,170,335,335,'65*')
 # Independent left/right sleeve projected axes actual in front and appropriate cuts; avoid axes through unrelated geometry.
 for fn,x0,x1,z in ((F,-4,16,42),(F,104,124,48),(A,-4,16,42),(B,104,124,48)):
  a=fn((x0,z));b=fn((x1,z));s.center((a[0]-7,a[1]),(b[0]+7,b[1]),anchors=[a,b])
 # Visible left ring axis; right invisible axis omitted from exterior end view.
 for y,z,r in ((20,42,16),):
  px,py=E((-y,z));s.center((px-2*r-5,py),(px+2*r+5,py),anchors=[(px,py)]);s.center((px,py-2*r-5),(px,py+2*r+5),anchors=[(px,py)])
 pos(s,T((8,58)),(124,211),(145,211),1)
 pos(s,T((-2,20)),(59,365),(33,365),2 if mut!='wrong_position' else 3)
 pos(s,T((122,42)),(350,365),(378,365),3)
 table(s,(32,60,130,200,275,350),395,[('Поз.','Y оси, мм','Z оси, мм','Наружный*','Внутренний*'),
 ('2','20','42','⌀24','⌀14'),('3','42' if mut!='wrong_coordinate' else '43','48','⌀20','⌀12')],'Адреса осей втулок',3.3)
 table(s,(32,60,150,240,350),444,[('Поз.','X начало*','X конец*','Прочее*'),
 ('1','0','120','120×64×65'),
 ('2','-4','16','Бурт ⌀32×4'),
 ('3','104','124','Длина 20')],'Осевые положения деталей, мм',3.5)
 notes=['1. * Размеры для справок.', '2. X, Y от левого нижнего угла', '    рамки; Z от нижней плоскости.', '3. Втулки имеют различные оси.', '4. Совпадения поверхностей', '    номинальные; посадки не заданы.', '5. Учебная сборка. Не для производства.']
 for i,q in enumerate(notes):s.text(652,464+9*i,q,3.5,False)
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
        s.text(178,y,str(2 if mut=='wrong_quantity' and row['position']==3 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    if mut=='fake_solder_standard':s.text(36,113.6,'6',3.4);s.text(112,113.6,'ГОСТ 21931-76',3.3,False);s.text(178,113.6,'5',3.4)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0304.step',ROOT/'SPURV-0304.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
