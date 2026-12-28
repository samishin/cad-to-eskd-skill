import math,csv
from geometry import ROOT,R,IDS,DEFS,views,read_occurrences,closed_loops,validate_authority,detail_views
import cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(100+2*q[0],100-2*q[1]);T=lambda q:(100+2*q[0],275-2*q[1]);A=lambda q:(350+2*q[0],365-2*q[1]);B=lambda q:(540+2*q[0],140-2*q[1]);VV=lambda q:(540+2*q[0],260-2*q[1])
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
  if m=='unhatched_'+tag and n==IDS[1]:continue
  i=IDS.index(n);hatch(s,z,fn,1 if m=='same_hatch'else (1,-1,1)[i],(4,5,7)[i])
 if m!='missing_rear_'+tag:outline(s,g,fn)
 for n,z in sec.items():lines(s,z['section'],fn)
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
def stamp(s,des,name,fmt):
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=des,name='',material='',scale='2:1',page_format=fmt,revision='01',mass_display='',blank_organization=True,paper_mode=True);s.text=old
 for i,t in enumerate(name):s.text(s.w-90,s.h-39+8*i,t,3.5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 a,d=read_occurrences(step);f,t,ac,bc,vc=views(a,d)
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,(lambda q:(540+3*q[0],140-3*q[1]))if m=='wrong_scale_B'else B,m,'B');draw_cut(s,vc,VV,m,'V')
 s.text(225,316,'А-А',7);s.text(610,93,'Б-Б'if m!='wrong_caption'else'А-А',7);s.text(610,213,'В-В',7)
 s.hd(100,340,36,88,88,'120*'if m!='wrong_length'else'121*');s.vd(55,135,275,100,100,'70*');s.vd(380,70,100,330,340,'15*')
 pos(s,F((5,3)),(70,65),(45,65),1);pos(s,F((20,8.5)),(165,52),(188,52),2 if m!='wrong_pos'else 1);pos(s,F((90,13)),(294,51),(318,51),3)
 for q,out,xy in[((86,205),(-1,0),(81,189)),((354,205),(1,0),(366,189))]:cut_mark(s,q,out,(0,1),'А',xy,m)
 for xx,lab in[(220,'Б'),(284,'В')]:
  if m=='wrong_station'and lab=='В':xx+=4
  for q,out,xy in[((xx,122),(0,-1),(xx+17,115)),((xx,288),(0,1),(xx+17,303))]:cut_mark(s,q,out,(-1,0),lab,xy,m)
 for fn,c in[(T,T((60,35))),(T,T((92,35)))]:
  sz=25 if c[0]==220 else 13;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 s.text(199,226,'E',4);s.text(294,226,'F',4);s.text(105,282,'O',4);s.line((100,285),(146,285),.30);s.arrow(146,285,1,0);s.text(152,286,'X',4);s.line((93,275),(93,255),.30);s.arrow(93,255,0,-1);s.text(93,250,'Y',4)
 s.text(520,305,'Номинальные координаты положений от O, мм*',3.5,False)
 table(s,(520,562,604,646,688,804),316,[('Поз.','X','Y','Z','Положение'),('1','0','0','0','Нижняя'),('2','10','10','6','Средняя'),('3','5'if m!='wrong_coord'else'6','5','11','Верхняя')])
 s.text(520,372,'O — нижний левый угол поз. 1.',3.5,False)
 s.text(520,382,'Позиции — три отдельные детали.',3.5,False)
 s.text(520,392,'Геометрическое прилегание, не способ соединения.',3.5,False)
 notes=['1. * Размеры для справок.', '2. Три статически расположенные пластины.', '3. Центральные отверстия различной формы.', '   E — эллипс поз. 3, F — отдельное ⌀8.', '   F заканчивается на поз. 2.', '   Глухая полость поз. 1 перекрыта поз. 2.', '4. Соединение, нагрузки и герметичность','   не назначены; детали — отдельные листы.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[6]='4. Пластины соединить клеем.'
 if m=='wrong_chord':notes[3]='   На В-В нижнее отверстие ⌀12.'
 for i,tx in enumerate(notes):s.text(652,425+9*i,tx,3.5,False)
 stamp(s,R['drawing_designation'],['Пакет учебный из','трёх раздельных','пластин'],'А1');s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
NAMES=['Плита нижняя','Пластина средняя','Пластина верхняя']
def specification(path,m=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20,28,36,44,52,60,76,92,108]+list(range(116,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
 heading(33.6,'Документация');s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False);heading(57.6,'Детали')
 for i,y in enumerate((65.6,81.6,97.6)):
  if m=='missing_part'and i==1:continue
  s.text(23,y,'А2',2.7);s.text(36,y,str(i+1),3.4);s.text(42,y,R['definitions'][DEFS[i]]['designation'],3.3,False);s.text(112,y,NAMES[i],3.3,False);s.text(178,y,'2'if m=='wrong_qty'and i==1 else'1',3.4);s.text(184,y,'Учебный',2.4,False)
 if m=='extra_row':s.text(36,113.6,'4',3.4);s.text(42,113.6,R['definitions']['P2']['designation'],3.3,False);s.text(178,113.6,'1',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],m)
 if m=='field26':s.rect(20,5,90,19,.48)
 s.c.showPage();s.c.save()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([i,'Детали',R['definitions'][de]['designation'],R['definitions'][de]['name'],1]for i,de in enumerate(DEFS,1))
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Определение','Обозначение','Кол.'));w.writerows([i,n,de,R['definitions'][de]['designation'],1]for i,(n,de)in enumerate(zip(IDS,DEFS),1))
def detail_render(step,pdf,i,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);R0=R['definitions'][DEFS[i-1]];s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle(R0['designation']+' '+R0['name']);s.rect(20,5,589,415,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,a=detail_views(solid,i);F0=lambda q:(80+2*q[0],85-2*q[1]);T0=lambda q:(80+2*q[0],270-2*q[1]);A0=lambda q:(340+2*q[0],335-2*q[1]);outline(s,f,F0);outline(s,t,T0);outline(s,a['full'],A0);hatch(s,a,A0,1,4);lines(s,a['section'],A0)
 X,Y,H=[(120,70,6),(100,50,5),(110,60,4)][i-1];y0=Y/2;XX=80+2*X
 s.text(340-X,302,'А-А',7);s.hd(80,XX,45,85-2*H,85-2*H,str(X)if m!='wrong_X'else str(X+1));s.vd(55,270-2*Y,270,80,80,str(Y));s.vd(XX+15,85-2*H,85,XX,XX,str(H))
 for q,out,xy in[((66,270-2*y0),(-1,0),(62,254-2*y0)),((XX+14,270-2*y0),(1,0),(XX+27,254-2*y0))]:cut_mark(s,q,out,(0,1),'А',xy,m)
 def leader(cx,cy,r,deg,R2,xend,lab):
  c=T0((cx,cy));a=math.radians(deg);v=(math.cos(a),-math.sin(a));q=(c[0]+r*v[0],c[1]+r*v[1]);el=(c[0]+R2*v[0],c[1]+R2*v[1]);s.leader(q,el,(xend,el[1]),lab)
 def cross(cx,cy,rx,ry):
  c=T0((cx,cy));s.center((c[0]-2*rx-4,c[1]),(c[0]+2*rx+4,c[1]),anchors=[c]);s.center((c[0],c[1]-2*ry-4),(c[0],c[1]+2*ry+4),anchors=[c])
 if i==1:
  cross(60,35,9,9);cross(90,35,6,6);leader(60,35,18,145,42,128,'A ⌀18'if m!='wrong_feature'else'A ⌀19');leader(90,35,12,35,40,315,'B ⌀12')
  s.leader((160,329),(175,303),(205,303),'B, глуб. 3 мм'if m!='wrong_depth'else'B, глуб. 4 мм')
  rows=[('Эл.','X','Y','Адрес'),('A','60','35','Сквозное'),('B','90','35','Глухое')]
 elif i==2:
  c=T0((62,25));s.center((80,c[1]),(c[0]+20,c[1]),anchors=[c]);s.center((c[0],c[1]-20),(c[0],c[1]+20),anchors=[c]);leader(62,25,16,25,37,266,'R8'if m!='wrong_feature'else'R9')
  rows=[('Эл.','X','Y','Адрес'),('P','62','25','Центр R8')]
 elif i==3:
  cross(55,30,10,6);cross(87,30,4,4);s.hd(170,210,182,210,210,'20'if m!='wrong_feature'else'21');s.vd(227,198,222,190,190,'12');leader(87,30,8,-30,27,297,'F ⌀8')
  rows=[('Эл.','X','Y','Адрес'),('E','55','30','Центр эллипса'),('F','87','30','Сквозное')]
 s.text(355,60,'Координаты от O, мм',3.5,False);table(s,(355,392,430,468,570),70,rows)
 s.text(87,282,'O',4);s.text(355,129,'O — нижний левый угол вида сверху.',3.5,False)
 extra=['A — сквозное, B — глухое от верха.','Паз открыт на левый торец и по толщине.','Оба отверстия сквозные в этой детали.'][i-1]
 s.text(355,139,extra,3.5,False)
 notes=['1. Материал, допуски и шероховатость','   не заданы.','2. Учебная деталировка. Не выпуск КД.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for j,t0 in enumerate(notes):s.text(405,321+9*j,t0,3.5,False)
 stamp(s,R0['designation'],[R0['name']],'А2');s.c.showPage();s.c.save()
if __name__=='__main__':
 render(ROOT/'SPURV-0373.step',ROOT/'SPURV-0373.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
 for i in range(1,4):detail_render(ROOT/f'P{i}.step',ROOT/f'P{i}.pdf',i)
