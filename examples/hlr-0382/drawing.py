import math,csv
from geometry import ROOT,R,IDS,DEFS,DEF_BY_ID,POSES,views,read_occurrences,closed_loops,validate_authority,detail_views
import cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(90+2*q[0],120-2*q[1]);T=lambda q:(90+2*q[0],350-2*q[1]);A=lambda q:(450+2*q[0],160-2*q[1]);B=lambda q:(450+2*q[0],280-2*q[1]);VV=lambda q:(450+2*q[0],380-2*q[1])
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
def bigarrow(s,x,y,dx,dy):
 a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.30);s.line(el,end,.30);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def cut_mark(s,q,out,d,t,xy,m):
 if m=='reverse_'+t:d=(-d[0],-d[1])
 x,y=q;ox,oy=out;dx,dy=d;oa,ia=(5,5)if m=='bad_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.5)
 s.line((x+oa*ox,y+oa*oy),(x-ia*ox,y-ia*oy),.8);s.line((x-13*dx,y-13*dy),q,.30);bigarrow(s,*q,*d);s.text(*xy,t,7)
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def draw_cut(s,cut,fn,m,tag):
 g,sec=cut
 for n,z in sec.items():
  if m=='unhatched_'+tag and n!=IDS[0]:continue
  i=IDS.index(n);hatch(s,z,fn,1 if m=='same_hatch'else (1,-1,-1)[i],(4,5,5)[i])
 if m!='missing_rear_'+tag:outline(s,g,fn)
 for n,z in sec.items():lines(s,z['section'],fn)
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
def stamp(s,des,name,fmt,scale='2:1'):
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=des,name='',material='',scale=scale,page_format=fmt,revision='01',mass_display='',blank_organization=True,paper_mode=True);s.text=old
 for i,t in enumerate(name):s.text(s.w-90,s.h-39+8*i,t,3.5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 a,d=read_occurrences(step);f,t,ac,bc,vc=views(a,d)
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,(lambda q:(450+3*q[0],280-3*q[1]))if m=='wrong_scale_B'else B,m,'B');draw_cut(s,vc,VV,m,'V')
 s.text(530,115,'А-А',7);s.text(570,235,'Б-Б'if m!='wrong_caption'else'А-А',7);s.text(570,335,'В-В',7)
 s.hd(90,330,73,104,104,'120*'if m!='wrong_length'else'121*');s.vd(48,190,350,90,90,'80*');s.vd(354,100,120,270,330,'10*')
 # Each position dot is within the actual component's projected material.
 pos(s,T((105,63)),(350,215),(389,215),1)
 pos(s,T((20,20)),(105,278),(65,278),2 if m!='wrong_pos_A'else 1)
 pos(s,T((88,20))if m!='wrong_pos_address'else T((102,45)),(305,286),(365,286),2 if m!='wrong_pos_B'else 1)
 for q,out,xy in[((138,177),(0,-1),(155,170)),((138,363),(0,1),(155,375))]:cut_mark(s,q,out,(-1,0),'А',xy,m)
 for yy,lab in[(302,'Б'),(240,'В')]:
  if m=='wrong_station'and lab=='В':yy+=4
  for q,out,xy in[((76,yy),(-1,0),(66,yy+18)),((344,yy),(1,0),(356,yy+18))]:cut_mark(s,q,out,(0,-1),lab,xy,m)
 for cx,cy,r in[(60,55,5),(24,23,2),(85,24,2)]:
  c=T((cx,cy));sz=2*r+5;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 s.text(165,329,'A',4);s.text(250,279,'B',4);s.text(99,362,'O',4)
 s.text(430,405,'Номинальные положения от O, мм*',3.5,False)
 table(s,(430,470,510,550,590,630),414,[('Поз.','X','Y','Z','Угол'),('2 A','18','18','5','0°'),('2 B','90','18','5','90°'if m!='wrong_rotation'else'0°')])
 s.text(430,459,'O — нижний левый угол поз. 1.',3.5,False)
 s.text(430,469,'Ось X вправо, Y вверх, Z к наблюдателю.',3.5,False)
 s.text(430,479,'Угол от X против часовой стрелки.',3.5,False)
 s.text(430,489,'Поз. 2 — одно определение, 2 вхождения.',3.5,False)
 notes=['1. * Размеры для справок.','2. A и B — два положения поз. 2.','   Геометрическое прилегание без зазора','   — учебная номинальная схема.','3. Соединение, нагрузки и посадки','   не назначены; детали — отдельные листы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='3. Вкладыши соединить клеем.'
 for i,tx in enumerate(notes):s.text(652,433+9*i,tx,3.5,False)
 stamp(s,R['drawing_designation'],['Образец учебный','с двумя одинаковыми','угловыми вкладышами'],'А1');s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
NAMES=['Основание учебное','Вкладыш учебный']
def specification(path,m=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20,28,36,44,52,60,76,92,108]+list(range(116,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
 heading(33.6,'Документация');s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False);heading(57.6,'Детали')
 for i,y in enumerate((65.6,81.6)):
  if m=='missing_part'and i==1:continue
  s.text(23,y,'А2',2.7);s.text(36,y,str(i+1),3.4);s.text(42,y,R['definitions'][DEFS[i]]['designation'],3.3,False);s.text(112,y,NAMES[i],3.3,False);s.text(178,y,'1'if i==0 or m=='wrong_qty'else'2',3.4);s.text(184,y,'Учебный',2.4,False)
 if m=='extra_row':s.text(36,97.6,'3',3.4);s.text(42,97.6,R['definitions']['P2']['designation'],3.3,False);s.text(178,97.6,'1',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 # Explicit source name wraps to fit actual cells via passed multiline list supported by Form2 helper.
 form2(s,R['designation'],R['name'],m)
 if m=='field26':s.rect(20,5,90,19,.48)
 s.c.showPage();s.c.save()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([i,'Детали',R['definitions'][de]['designation'],R['definitions'][de]['name'],i]for i,de in enumerate(DEFS,1))
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Определение','Обозначение','Кол.'));w.writerows([1 if n=='BASE'else 2,n,DEF_BY_ID[n],R['definitions'][DEF_BY_ID[n]]['designation'],1]for n in IDS)
def detail_render(step,pdf,i,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);R0=R['definitions'][DEFS[i-1]];s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle(R0['designation']+' '+R0['name']);s.rect(20,5,589,415,.60)
 solid=cq.importers.importStep(str(step)).val();g=detail_views(solid,i)
 X,Y,H=[(120,80,8),(24,18,5)][i-1]
 # True full views and cut roles at actual 2:1 on both A2 linked detail documents.
 k=2 if i==1 else 5;fy=85 if i==1 else 120;ty=290 if i==1 else 260;dy=45 if i==1 else 65;F0=lambda q:(80+k*q[0],fy-k*q[1]);T0=lambda q:(80+k*q[0],ty-k*q[1]);A0=lambda q:(80+k*q[0],366-k*q[1]);B0=lambda q:(365+2*q[0],220-2*q[1])
 outline(s,g[0],F0);outline(s,g[1],T0);outline(s,g[2]['full'],A0);hatch(s,g[2],A0,1,4);lines(s,g[2]['section'],A0)
 XX=80+k*X
 s.text(80+k*X/2,330 if i==1 else 315,'А-А',7);s.hd(80,XX,dy,fy-k*H,fy-k*H,str(X)if m!='wrong_X'else str(X+1));s.vd(55,ty-k*Y,ty,80,80,str(Y));s.vd(XX+15,fy-k*H,fy,XX,XX,str(H))
 y0=24 if i==1 else 5
 for q,out,xy in[((66,ty-k*y0),(-1,0),(60,ty-k*y0+18)),((XX+14,ty-k*y0),(1,0),(XX+26,ty-k*y0+18))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 def leader(cx,cy,r,deg,R2,xend,lab):
  c=T0((cx,cy));a=math.radians(deg);v=(math.cos(a),-math.sin(a));q=(c[0]+r*v[0],c[1]+r*v[1]);el=(c[0]+R2*v[0],c[1]+R2*v[1]);s.leader(q,el,(xend,el[1]),lab)
 def cross(cx,cy,r):
  c=T0((cx,cy));sz=k*r+5;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c]);s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c])
 if i==1:
  outline(s,g[3]['full'],B0);hatch(s,g[3],B0,1,4);lines(s,g[3]['section'],B0);s.text(445,185,'Б-Б',7)
  for q,out,xy in[((250,117),(0,-1),(266,111)),((250,303),(0,1),(266,315))]:cut_mark(s,q,out,(-1,0),'Б',xy,m)
  cross(60,55,5);leader(60,55,10,40,30,270,'⌀10'if m!='wrong_feature'else'⌀11')
  # Actual section floor depth3, measured from upper face.
  s.vd(545,204,210,525,449,'3'if m!='wrong_depth'else'4')
  for x,y,t0,off in[(18,18,'A1',(-7,9)),(42,18,'A2',(8,9)),(42,26,'A3',(8,-6)),(28,26,'A4',(8,-6)),(28,36,'A5',(8,-6)),(18,36,'A6',(-8,-6)),(90,18,'B1',(8,9)),(90,42,'B2',(8,-6)),(82,42,'B3',(-8,-6)),(82,28,'B4',(-8,-6)),(72,28,'B5',(-8,-6)),(72,18,'B6',(-8,9))]:
   q=T0((x,y));s.text(q[0]+off[0],q[1]+off[1],t0,3.5)
  s.text(350,35,'Координаты вершин A и B, мм',3.5,False)
  table(s,(350,392,430,468,513,570),44,[('Точка','XA','YA','XB','YB'),('1','18','18','90','18'),('2','42','18','90','42'),('3','42','26','82','42'),('4','28','26','82','28'if m!='wrong_vertex'else'29'),('5','28','36','72','28'),('6','18','36','72','18')],dy=9)
  s.text(350,120,'A и B — два глухих кармана.',3.5,False);s.text(350,129,'Дно Z5; общий размер в Б-Б.',3.5,False);s.text(350,138,'Центр отверстия X60; Y55.',3.5,False)
  s.text(350,147,'Отверстие сквозное.',3.5,False)
 else:
  cross(6,5,2);leader(6,5,10,50,42,185,'⌀4'if m!='wrong_feature'else'⌀5')
  s.vd(225,341,351,200,120,'2'if m!='wrong_depth'else'3')
  s.text(350,35,'Координаты вершин, мм',3.5,False)
  table(s,(350,400,480,570),44,[('Точка','X','Y'),('1','0','0'),('2','24','0'),('3','24','8'),('4','10'if m!='wrong_vertex'else'11','8'),('5','10','18'),('6','0','18')])
  s.text(350,132,'Центр отверстия X6; Y5.',3.5,False);s.text(350,141,'Глухое с верхнего торца.',3.5,False)
  for x,y,t,off in[(0,0,'1',(-8,9)),(24,0,'2',(8,9)),(24,8,'3',(8,-6)),(10,8,'4',(9,-6)),(10,18,'5',(8,-6)),(0,18,'6',(-8,-6))]:
   q=T0((x,y));s.text(q[0]+off[0],q[1]+off[1],t,3.5)
 s.text(350,160,'X, Y от нижнего левого угла.',3.5,False)
 s.text(350,169,'Z от нижней плоскости, мм.',3.5,False)
 notes=['1. Материал, допуски и шероховатость','   не заданы.','2. Учебная деталировка. Не выпуск КД.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for j,t0 in enumerate(notes):s.text(405,321+9*j,t0,3.5,False)
 stamp(s,R0['designation'],[R0['name']],'А2','2:1'if i==1 else'5:1');s.c.showPage();s.c.save()
if __name__=='__main__':
 render(ROOT/'SPURV-0382.step',ROOT/'SPURV-0382.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
 for i in range(1,3):detail_render(ROOT/f'P{i}.step',ROOT/f'P{i}.pdf',i)
