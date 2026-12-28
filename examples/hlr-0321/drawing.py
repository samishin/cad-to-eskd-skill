from terminal_tick import draw_tick
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,validate_authority
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(60+2*q[0],130-2*q[1]);T=lambda q:(60+2*q[0],385-2*q[1]);A=lambda q:(390+2*q[0],145-2*q[1]);B=lambda q:(420+2*q[0],315-2*q[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def hatch(s,g,fn,direction,spacing):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for z in p[1:]:path.lineTo(*s.p(*z))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if direction>0:
  for k in range(0,1450,spacing):s.line((k,0),(k-594,594),s.thin)
 else:
  for k in range(-594,842,spacing):s.line((k,0),(k+594,594),s.thin)
 s.c.restoreState()
def draw_cut(s,cut,fn,m,tag):
 g,sec=cut
 for n,z in sec.items():
  base=n=='P2_BASE';connector='CONNECTOR' in n
  if m=='base_unhatched_'+tag and base:continue
  if m=='support_unhatched_'+tag and not base and not connector:continue
  hatch(s,z,fn,1 if base or connector else -1,4 if base else 6 if connector else 5)
 if m=='section_only_'+tag:
  for n,z in sec.items():
   for row in z['section']:
    for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.60)
 else:outline(s,g,fn)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def mark(s,x,y,t,d,m,tag):
 if m=='missing_'+tag:return
 dx,dy=d
 if m=='reverse_'+tag:dx,dy=-dx,-dy
 draw_tick(s,(x,y),((-1 if x==48 else 1),0) if tag=='A' else (0,(-1 if y==212 else 1)),5,m,first=(tag=='A' and x==48),width=.8,first_vector=(-dy,dx));s.line((x-13*dx,y-13*dy),(x,y),.30);bigarrow(s,x,y,dx,dy)
 if tag=='A':s.text(x,y+18,t,7)
 else:s.text(x-20*dx,y+2,t,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.30);s.line(el,end,.30);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 a,d,gr=read_occurrences(step);f,t,ac,bc=views(a,d)
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,B,m,'B');s.text(530,65,'А-А',7);s.text(500,210,'Б-Б',7)
 s.hd(60,340,410,385,385,'140*' if m!='wrong_length' else '141*');s.vd(40,225,385,60,60,'80*');s.vd(360,62,130,300,340,'34*' if m!='wrong_height' else '35*')
 s.vd(606,291,315,580,580,'12*');s.vd(630,259,291,572,576,'16*')
 for x,y,r in [(18,20,4),(32,23,2),(85,20,4),(71,17,2),(110,51,4),(107,65,2),(8,72,4),(132,8,4)]:
  X,Y=T((x,y));rp=2*r;s.center((X-rp-3,Y),(X+rp+3,Y),anchors=[(X,Y)],solid=r<=2);s.center((X,Y-rp-3),(X,Y+rp+3),anchors=[(X,Y)],solid=r<=2)
 for xx in (48,352):mark(s,xx,345,'А',(0,-1),m,'A')
 for yy in (212,398):mark(s,280,yy,'Б',(-1,0),m,'B')
 # Parent positions only: the two direct pads share number 3. Nested support is represented by parent pos.1.
 pos(s,F((110,22)),(280,42),(320,42),3 if m=='wrong_pos1' else 1)
 pos(s,F((65,6)),(210,160),(245,160),2)
 pos(s,A((25,15)),(440,92),(472,92),1 if m=='wrong_pos3' else 3)
 pos(s,A((78,15)),(552,93),(584,93),3)
 # Actual coordinate table of root instance centres and elevations; separate from detail manufacturing dimensions.
 x=[60,112,162,210,258,310];y0=445;dy=11
 rows=[('Вхождение','X','Y','Z*','Поворот'),('3.1','25','20','12','0°'),('3.2','78','20','12','180°'),('1/1','110','58','28','90°')]
 if m=='swap_address':rows[1],rows[2]=rows[2],rows[1]
 if m=='wrong_elev':rows[3]=('1/1','110','58','27','90°')
 if m=='wrong_rot':rows[2]=('3.2','78','20','12','0°')
 s.text(x[0],435,'Положение опорных плит, мм*',3.5,False)
 for i in range(len(rows)+1):s.line((x[0],y0+dy*i),(x[-1],y0+dy*i),.30)
 for xx in x:s.line((xx,y0),(xx,y0+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+8+dy*i,tx,3.5)
 # Clear instance tags linked to direct table coordinates; no child position on root drawing.
 for xx,yy,tx in [(25,33,'3.1'),(78,33,'3.2'),(117,60,'1/1')]:s.text(*T((xx,yy)),tx,3.5)
 s.text(60,506,'Начало: левый передний нижний угол плиты.',3.5,False);s.text(60,516,'X вдоль длины, Y вдоль ширины, Z вверх.',3.5,False)
 notes=['1. * Размеры для справок.','2. 3.1 и 3.2 — прямые вхождения поз. 3;','   1/1 — локальная поз. 1 внутри узла поз. 1.','3. Все три плиты одной конструкции;','   углы поворота вокруг +Z от оси +X.','4. Состав подузла — в отдельной спецификации.','5. Точность сопряжений, нагрузки и крепление','   не утверждены. Материалы не заданы.','6. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Все три плиты разных конструкций.'
 for i,tx in enumerate(notes):s.text(652,444+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,which='root',m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);info=R if which=='root' else R['subassembly']
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(info['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
 if which=='root':
  heading(33.6,'Документация');s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
  heading(57.6,'Сборочные единицы');heading(81.6,'Детали');part=R['root_parts'];ys=[65.6,89.6,97.6]
 else:heading(33.6,'Детали');part=info['parts'];ys=[41.6,49.6]
 for row,y in zip(part,ys):
  if m=='missing_row' and row['position']==2:continue
  s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'] if m!='wrong_child_designation' or row['position']!=2 else 'СПУРВ.0321.999',3.3,False);s.text(112,y,row['name'],3.3,False)
  qty=row['quantity']+(1 if m=='wrong_quantity' and row['designation']=='СПУРВ.0321.002' else 0)
  s.text(178,y,str(qty),3.4);s.text(184,y,'СБ не вып.' if which=='root' and row['position']==1 else 'Не выпущ.',2.4,False)
 if m=='flatten_children':s.text(112,113.6,'Плита опорная',3.3,False);s.text(36,113.6,'4',3.4);s.text(42,113.6,'СПУРВ.0321.002',3.3,False);s.text(178,113.6,'1',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,info['designation'],info['name'],m)
 if m=='spec_field26':s.rect(20,5,90,19,.48)
 s.c.showPage();s.c.save()
def spec_csv(path,which='root'):
 validate_authority();part=R['root_parts'] if which=='root' else R['subassembly']['parts']
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in part)
def occurrences_csv(path):
 validate_authority()
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз. родителя','Локальная поз.','Вхождение XCAF','Обозначение','Тип'))
  for p in R['root_parts']:
   for n in p['occurrences']:
    w.writerow(['',p['position'],n,p['designation'],'узел' if p['position']==1 else 'деталь'])
    if p['position']==1:
     for q in R['subassembly']['parts']:
      for nn in q['occurrences']:w.writerow([p['position'],q['position'],n+'/'+nn,q['designation'],'деталь'])
def expanded_csv(path):
 # Flattened demand is separate from direct root/child specifications, never added to their positions.
 validate_authority();from collections import Counter
 c=Counter();names={}
 for p in R['root_parts']:
  if p['section']=='Детали':c[p['designation']]+=p['quantity'];names[p['designation']]=p['name']
 for q in R['subassembly']['parts']:c[q['designation']]+=q['quantity']*R['root_parts'][0]['quantity'];names[q['designation']]=q['name']
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Обозначение','Наименование','Кол. в сборке'));w.writerows([k,names[k],c[k]] for k in sorted(c))
if __name__=='__main__':
 render(ROOT/'SPURV-0321.step',ROOT/'SPURV-0321.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv');expanded_csv(ROOT/'expanded.csv')
 specification(ROOT/'specification-A.pdf','A');spec_csv(ROOT/'specification-A.csv','A')
