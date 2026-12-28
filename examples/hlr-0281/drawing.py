from terminal_tick import draw_tick
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(60+2*q[0],140-2*q[1]);T=lambda q:(60+2*q[0],375-2*q[1]);A=lambda q:(365+2*q[0],145-2*q[1]);B=lambda q:(400+2*q[0],310-2*q[1]);C=lambda q:(795+2*q[0],310-2*q[1])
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
  p=int(n[1])
  if m=='base_unhatched_'+tag and p==1:continue
  if m=='insert_unhatched_'+tag and p!=1:continue
  sg=1 if p==1 or (m=='same_hatch' and p==2) else -1
  hatch(s,z,fn,sg,4 if p in (1,2) else 6)
 if m=='section_only_'+tag:
  for z in sec.values():
   for row in z['section']:
    for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.60)
 else:outline(s,g,fn)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def mark(s,x,y,t,d,m,tag):
 if m=='missing_'+tag:return
 dx,dy=d
 if m=='reverse_'+tag:dx,dy=-dx,-dy
 draw_tick(s,(x,y),((-1 if x<180 else 1,0) if tag=='A' else (0,-1 if y<295 else 1)),5,m,first=(x,y)==(50,311),width=.8,first_vector=(-dy,dx));s.line((x-13*dx,y-13*dy),(x,y),.30);bigarrow(s,x,y,dx,dy)
 if tag=='A':s.text(x, y+18,t,7)
 else:s.text(x-20*dx,y+2,t,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.30);s.line(el,end,.30);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
 s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def glue_line(s,fn,q,r,m,tag):
 if m=='missing_glue_'+tag:return
 if m=='bond_extend' and tag in ('F2','A2'):r=(108,0)
 if m=='bond_shorten' and tag in ('F2','A2'):r=(99,0)
 s.line(fn(q),fn(r),.60 if m=='wrong_glue_width' else 1.20)
def glue_sign(s,tip,el,end,label,m,tag):
 # ГОСТ 2.313-82 §2.2 sign K constructed from three main-width strokes.
 # Local +u points toward shelf, v perpendicular. The stem midpoint is on the physical leader.
 if m=='wrong_glue_leader' and tag=='E2':tip=A((105,0))
 s.line(tip,el,.30);s.line(el,end,.30);L=math.dist(tip,el);u=((el[0]-tip[0])/L,(el[1]-tip[1])/L);v=(-u[1],u[0]);s.arrow(*tip,-u[0],-u[1])
 c=(tip[0]+.65*(el[0]-tip[0]),tip[1]+.65*(el[1]-tip[1]))
 if m=='offset_glue_sign' and tag=='E2':c=(c[0]+4*v[0],c[1]+4*v[1])
 def g(a,b):return (c[0]+a*u[0]+b*v[0],c[1]+a*u[1]+b*v[1])
 if m=='solder_sign' and tag=='E2':s.arc(c[0],c[1],3,90,180,.60)
 elif m!='missing_glue_sign_'+tag:
  s.line(g(0,-3),g(0,3),.60);s.line(g(0,0),g(3,3),.60);s.line(g(0,0),g(3,-3),.60)
 if m=='spurious_closed_circle' and tag=='E2':s.circle(*el,2,.30)
 s.text((el[0]+end[0])/2,el[1]-1.5,label,3.5)
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 if m=='old_width':s.thin=.22
 a,d=read_occurrences(step);f,t,ac,bc,cc=views(a,d)
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,B,m,'B');draw_cut(s,cc,C,m,'C')
 s.text(485,50,'А-А',7);s.text(480,240,'Б-Б',7);s.text(715,240,'В-В',7)
 # §2.1 symbolic 2s only over the authorized planar bond, not the excluded contact strip.
 for fn,tag,z,l,r in ((F,'F1',18,15,60),(F,'F2',0,70,102),(A,'A1',18,15,60),(A,'A2',0,70,102)):
  glue_line(s,fn,(l,z),(r,z),m,tag)
 glue_line(s,B,(12,18),(42,18),m,'B1')
 glue_line(s,C,(-66,0),(-28,0),m,'C2')
 glue_sign(s,A((48,18)),(505,65),(540,65),'п. 2' if m!='swap_glue_refs' else 'п. 3',m,'E1')
 glue_sign(s,A((85,0)),(515,185),(480,185),'п. 3' if m!='swap_glue_refs' else 'п. 2',m,'E2')
 # All assembly dimensions explicitly nominal/reference; no claimed functional fit.
 s.vd(35,80,156,90,200,'38*' if m!='wrong_height' else '39*')
 s.hd(60,300,420,375,375,'120*' if m!='wrong_length' else '121*')
 s.vd(35,215,375,60,60,'80*' if m!='wrong_width' else '81*')
 s.hd(569,581,180,145,161,'6*' if m!='wrong_exclusion' else '7*',short=True)
 # Actual mounting holes, with center offsets from nearest base edges.
 s.hd(60,78,402,375,357,'9*' if m!='wrong_mount_x1' else '8*')
 s.vd(45,357,375,78,60,'9*' if m!='wrong_mount_y1' else '8*')
 s.hd(282,300,195,233,215,'9*' if m!='wrong_mount_x2' else '8*')
 s.vd(320,215,233,300,282,'9*' if m!='wrong_mount_y2' else '8*')
 for x,y,r,sm in ((78,357,6,True),(282,233,8,False)):
  s.center((x-r-3,y),(x+r+3,y),anchors=[(x,y)],solid=sm)
  s.center((x,y-r-3),(x,y+r+3),anchors=[(x,y)],solid=sm)
 s.leader((78-6/math.sqrt(2),357+6/math.sqrt(2)),(95,389),(126,389),'⌀6*' if m!='wrong_mount_d1' else '⌀7*')
 s.leader((282+8/math.sqrt(2),233-8/math.sqrt(2)),(330,202),(364,202),'⌀8*' if m!='wrong_mount_d2' else '⌀9*')
 for x in (50,310):mark(s,x,311,'А',(0,-1),m,'A')
 for y in (204,386):mark(s,140,y,'Б',(-1,0),m,'B');mark(s,240,y,'В',(1,0),m,'C')
 leads=[(A((8,9)),(350,164),(325,164),1),(A((40,24)),(420,65),(390,65),2),(C((-62,-4)),(650,350),(620,350),3)]
 for tip,el,end,k in leads:
  if m=='missing_position' and k==3:continue
  if m=='wrong_pos_address' and k==3:tip=C((-62,9))
  pos(s,tip,el,end,2 if m=='wrong_position' and k==3 else k)
 # Explicitly address the partial planar area, rather than invent a closed-line seam or physical layer.
 x=[350,382,413,442,501,560,639];y0=420;dy=12
 s.text(x[0],408,'Области склеивания, координаты в мм',5,False)
 for row in range(5):s.line((x[0],y0+row*dy),(x[-1],y0+row*dy),.30)
 for xx in x:s.line((xx,y0),(xx,y0+4*dy),.30)
 data=[('Обл.','Поз.','Z','X','Y','Примеч.'),('Е1','1–2','18','15–60','12–42','п. 2'),('Е2','1–3','0','70–102','28–66','п. 3'),('Искл.','1–3','0','102–108','28–66','Не склеивать')]
 if m=='swap_table_owners':data[1]=('Е1','1–3','18','15–60','12–42','п. 2')
 if m=='wrong_table_exclusion':data[3]=('Искл.','1–3','0','101–108','28–66','Не склеивать')
 for i,row in enumerate(data):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(350,480,'Начало координат: левый передний нижний угол основания.',3.5,False)
 s.text(350,489,'X — вдоль длины, Y — вдоль ширины, Z — вверх.',3.5,False)
 s.text(350,498,'Плоскости: А-А Y=32 мм; Б-Б X=40 мм; В-В X=90 мм.',3.5,False)
 notes=['1. * Размеры для справок.',
 '2. Склеивание поз. 1 и 2 в области Е1',
 '   по координатам таблицы.',
 '3. Склеивание поз. 1 и 3 в области Е2;',
 '   полосу Искл. не склеивать.',
 '4. Толщина линий условная; слоя в STEP нет.',
 '5. Марка клея, слой, режим, прочность',
 '   и допуски границ не заданы.',
 '6. Материал и деталировка не утверждены.',
 '7. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='   полосу Искл. склеить полностью.'
 if m=='fabricated_adhesive':notes[6]='5. Клей, слой и прочность подтверждены.'
 for i,tx in enumerate(notes):s.text(652,444+8*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,m=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
 heading(33.6,'Документация')
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if m!='wrong_doc' else R['designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,row in enumerate(R['parts']):
  y=65.6+8*i
  if m=='missing_row' and i==2:continue
  s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
  s.text(178,y,str(2 if m=='wrong_quantity' and row['position']==2 else row['quantity']),3.4);s.text(184,y,'Не выпущ.',2.4,False)
 if m=='invented_material':
  heading(97.6,'Материалы');s.text(112,105.6,'Клей',3.3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],m)
 if m=='spec_field26':
  s.rect(20,5,90,19,.48);s.c.saveState();s.c.translate(*s.p(55,10));s.c.rotate(180);s.c.setFont('Drawing',5.2*U);s.c.drawCentredString(0,0,R['designation']);s.c.restoreState()
 s.c.showPage();s.c.save()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
  w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'))
  w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
 render(ROOT/'SPURV-0281.step',ROOT/'SPURV-0281.pdf')
 specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
