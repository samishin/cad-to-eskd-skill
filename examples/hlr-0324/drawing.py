import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,sha
from sheet_style import S,U,CAP
from form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(75+2*q[0],125-2*q[1]);T=lambda q:(75+2*q[0],360-2*q[1]);A=lambda q:(630+2*q[0],150-2*q[1]);B=lambda q:(630+2*q[0],330-2*q[1])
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
  sg=1 if p in (1,4) or (m=='same_hatch' and p==2) else -1
  hatch(s,z,fn,sg,4 if p in (1,2) else 6)
 if m=='section_only_'+tag:
  for z in sec.values():
   for row in z['section']:
    for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.60)
 else:outline(s,g,fn)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
from functools import lru_cache
from pathlib import Path
@lru_cache(maxsize=3)
def actual(path,digest):
 a,d=read_occurrences(path);return views(a,d)
AXES=[((145,60),(145,114),()),((275,70),(275,114),()),((102,280),(188,280),((145,280),)),((145,237),(145,323),((145,280),)),((244,280),(306,280),((275,280),)),((275,249),(275,311),((275,280),)),((550,85),(550,139),()),((550,275),(550,321),())]
MARKS=[((145,188),(-1,0),(0,-1),'А',(166,186)),((145,372),(-1,0),(0,1),'А',(166,374)),((275,188),(-1,0),(0,-1),'Б',(296,186)),((275,372),(-1,0),(0,1),'Б',(296,374))]
def add(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t)
def mark(s,tip,d,o,lab,pos):
 s.line(add(tip,o,2.5),add(tip,o,-5.5),.8);s.line(add(tip,d,-15),tip,.3);s.arrow(*tip,*d);s.text(*pos,lab,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.30);s.line(el,end,.30);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
 s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def glue_sign(s,tip,el,end,label,m,tag):
 # ГОСТ 2.313-82 §2.2 sign K constructed from three main-width strokes.
 s.line(tip,el,.30);s.line(el,end,.30);L=math.dist(tip,el);u=((el[0]-tip[0])/L,(el[1]-tip[1])/L);v=(-u[1],u[0]);s.arrow(*tip,-u[0],-u[1])
 c=add(tip,u,L*.65)
 if m=='offset_glue_sign' and tag=='E2':c=add(c,v,4)
 def g(a,b):return add(add(c,u,a),v,b)
 if m=='solder_sign' and tag=='E2':s.arc(c[0],c[1],3,90,180,.60)
 elif m!='missing_glue_sign_'+tag:
  s.line(g(0,-3),g(0,3),.60);s.line(g(0,0),g(3,3),.60);s.line(g(0,0),g(3,-3),.60)
 if m=='spurious_closed_circle' and tag=='E2':s.circle(*el,2,.30)
 s.text((el[0]+end[0])/2,el[1]-1.5,label,3.5)
BONDS=[('E1',T((35,40)),30,20,240,A((-55,10)),A((-55,27)),A((-55,18.5)),(443,80),(405,80),'п. 2'),
       ('E2',T((100,40)),18,35,115,B((-49,11)),B((-49,22)),B((-49,16.5)),(443,270),(405,270),'п. 3')]
LEADS=[(F((10,4)),(55,160),(42,160),1),(T((18.6,34)),(53,250),(40,250),2),(T((102,37)),(305,175),(325,175),3),(T((103,51)),(345,180),(365,180),4)]
HD=[(75,375,392,360,360,'150*')];VD=[(37,200,360,75,75,'80*'),(55,65,125,145,75,'30*')]
TABLE=[('Обл.','Поз.','X; Y','R','Угол, °','Z'),('Е1','1–2','35; 40','15','20–240','10–27'),('Е2','3–4','100; 40','9','35–115','11–22')]
NOTES=['1. * Размеры для справок.',
       '2. Склеивание поз. 1 и 2 в Е1.',
       '3. Склеивание поз. 3 и 4 в Е2.',
       '4. Области по таблице; без полного',
       '    замкнутого шва.',
       '5. Клей, слой, режим и прочность',
       '    не заданы. Толщина линии условная.',
       '6. Крепление опоры не определено.',
       '7. Учебная КД. Не для производства.']
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 f,t,ac,bc=actual(str(Path(step).resolve()),sha(step))
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,B,m,'B')
 if m!='missing_axes':
  for p,q,anchors in AXES:s.center(p,q,anchors=anchors)
 s.text(550,60,'А–А' if m!='wrong_labels' else 'В–В',7);s.text(550,240,'Б–Б',7)
 for tip,d,o,lab,p in MARKS:mark(s,tip,tuple(-v for v in d) if m=='reverse_A' and lab=='А' else d,o,lab,p)
 for tag,c,r,a,b,q0,q1,tip,el,end,label in BONDS:
  if m=='missing_glue_'+tag:continue
  if tag=='E2' and m=='closed_glue_arc':b=a+360
  if tag=='E2' and m=='short_glue_arc':b-=10
  w=.60 if m=='wrong_glue_width' else 1.20;s.arc(*c,r,a,b-a,w)
  s.line(q0,q1,w)
  if tag=='E2' and m=='wrong_glue_leader':tip=(tip[0]+10,tip[1])
  glue_sign(s,tip,el,end,'п. 2' if tag=='E2' and m=='swap_glue_refs' else label,m,tag)
 for a,b,y,ya,yb,lab in HD:s.hd(a,b,y,ya,yb,'151*' if m=='wrong_length' else lab)
 for i,(x,a,b,xa,xb,lab) in enumerate(VD):s.vd(x,a,b,xa,xb,'99*' if m=='vd'+str(i) else lab)
 for tip,el,end,n in LEADS:
  if m=='missing_position' and n==4:continue
  pos(s,tip,el,end,3 if m=='wrong_position' and n==4 else n)
 x=[400,430,470,517,545,600,652];y0=409;dy=12
 s.text(x[0],400,'Области склеивания, координаты в мм',5,False)
 for row in range(4):s.line((x[0],y0+row*dy),(x[-1],y0+row*dy),.30)
 for xx in x:s.line((xx,y0),(xx,y0+3*dy),.30)
 for i,row in enumerate(TABLE):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+8+dy*i,'1–4' if m=='swap_table_owners' and i==2 and j==1 else tx,3.5)
 s.text(400,457,'Начало: левый передний нижний угол основания.',3.5,False)
 s.text(400,465,'Азимут 0° — по +X; против часовой стрелки с +Z.',3.5,False)
 s.text(400,473,'X, Y — в плоскости основания; Z вверх.',3.5,False)
 for i,w in enumerate(NOTES):s.text(718 if m!='old_TT_position' else 540,451+i*6.5,'3. Склеивание поз. 1 и 4.' if m=='wrong_note' and i==2 else w,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=m)
 s.finish()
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
  if m=='missing_row' and i==3:continue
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
 render(ROOT/'SPURV-0324.step',ROOT/'SPURV-0324.pdf')
 specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
