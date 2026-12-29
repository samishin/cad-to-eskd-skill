import math,csv
from geometry import ROOT,R,IDS,DEFS,DEF_BY_ID,POSES,views,read_occurrences,closed_loops,validate_authority,detail_views
import cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(100+2*q[0],245-2*q[1]);T=lambda q:(100+2*q[0],350-2*q[1]);D=lambda q:(100+2*q[0],45-2*q[1]);A=lambda q:(435+2*q[0],130-2*q[1]);B=lambda q:(470+2*q[0],280-2*q[1])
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
 a,d=read_occurrences(step);f,t,b,ac,bc=views(a,d)
 outline(s,f,F);outline(s,t,T);outline(s,b,D);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,(lambda q:(470+3*q[0],280-3*q[1]))if m=='wrong_scale_B'else B,m,'B')
 s.text(535,83,'А-А',7);s.text(540,233,'Б-Б'if m!='wrong_caption'else'А-А',7)
 s.hd(100,300,380,300,300,'100*'if m!='wrong_length'else'101*');s.vd(55,210,350,180,180,'70*');s.vd(325,221,245,300,300,'12*')
 # Both central ownership surfaces shown independently at actual visible top/bottom positions.
 pos(s,T((25,35)),(122,252),(80,252),1 if m!='wrong_pos_A'else 2)
 pos(s,T((50,35))if m!='wrong_pos_address'else T((25,35)),(240,270),(270,270),2 if m!='wrong_pos_B'else 1)
 pos(s,D((50,-35)),(230,151),(270,151),1 if m!='wrong_pos_bottom'else 2)
 pos(s,D((50,-60)),(249,175),(286,175),2)
 for q,out,xy in[((86,280),(-1,0),(75,298)),((314,280),(1,0),(327,298))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((200,197),(0,-1),(217,201)),((200,363),(0,1),(217,375))]:cut_mark(s,(q[0]+(4 if m=='wrong_station'else 0),q[1]),out,(-1,0),'Б',xy,m)
 for fn,n in((T,1),(D,-1)):
  for cx,cy,r in[(15,35,3),(50,10,4)]:
   c=fn((cx,cy*n));sz=2*r+5;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 s.text(430,330,'Номинальные положения от O, мм*',3.5,False)
 table(s,(430,470,510,550,590,630),339,[('Поз.','X','Y','Z','Угол'),('1','0','25','0','0°'),('2','60','0','0','90°'if m!='wrong_rotation'else'0°')])
 s.text(430,385,'O — общий нижний левый угол',3.5,False);s.text(430,394,'габарита; X вправо, Y вверх,',3.5,False);s.text(430,403,'Z к наблюдателю на виде сверху.',3.5,False);s.text(430,412,'Углы от X против часовой стрелки.',3.5,False)
 notes=['1. * Размеры для справок.','2. Поз. 1 и 2 — раздельные планки.','   В пересечении верх — поз. 2,','   низ — поз. 1.','3. Геометрическое прилегание учебное;','   соединение, посадки и нагрузки','   не назначены.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='3. Планки соединить клеем.'
 for i,tx in enumerate(notes):s.text(652,420+9*i,tx,3.5,False)
 stamp(s,R['drawing_designation'],['Образец учебный','с двумя перекрещёнными','планками'],'А1');s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
NAMES=['Планка продольная учебная','Планка поперечная учебная']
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
  s.text(23,y,'А2',2.7);s.text(36,y,str(i+1),3.4);s.text(42,y,R['definitions'][DEFS[i]]['designation'],3.3,False);s.text(112,y,NAMES[i],3.3,False);s.text(178,y,'2'if m=='wrong_qty'and i==1 else'1',3.4);s.text(184,y,'Учебный',2.4,False)
 if m=='extra_row':s.text(36,97.6,'3',3.4);s.text(42,97.6,R['definitions']['P2']['designation'],3.3,False);s.text(178,97.6,'1',3.4)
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
 solid=cq.importers.importStep(str(step)).val();f,t,b,a=detail_views(solid,i)
 X=100 if i==1 else 70;st=40 if i==1 else 25;en=st+20;hx=15 if i==1 else 10;rad=3 if i==1 else 4
 F0=lambda q:(80+2*q[0],170-2*q[1]);T0=lambda q:(80+2*q[0],260-2*q[1]);D0=lambda q:(80+2*q[0],45-2*q[1]);A0=lambda q:(345+2*q[0],170-2*q[1])
 outline(s,f,F0);outline(s,t,T0);outline(s,b,D0);outline(s,a['full'],A0);hatch(s,a,A0,1,4);lines(s,a['section'],A0)
 XX=80+2*X
 s.text(345+X,110,'А-А',7)
 s.hd(80,XX,126,146,146,str(X)if m!='wrong_X'else str(X+1));s.vd(55,220,260,80,80,'20');s.vd(XX+15,146,170,XX,XX,'12')
 # Notch width and axial station, both true physical addresses on selected opening view.
 fn=T0 if i==1 else D0;yy=260 if i==1 else 85;dy=286 if i==1 else 110
 s.hd(80,80+2*st,dy,yy,yy,str(st)if m!='wrong_notch_station'else str(st+1))
 s.hd(80+2*st,80+2*en,dy,yy,yy,'20'if m!='wrong_notch_width'else'21')
 # True depth at actual section boundary; one notch opens at top, other bottom.
 if i==1:s.vd(445,146,158,465,465,'6'if m!='wrong_depth'else'7')
 else:s.vd(415,158,170,435,435,'6'if m!='wrong_depth'else'7')
 for q,out,xy in[((66,240),(-1,0),(60,258)),((XX+14,240),(1,0),(XX+26,258))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 c=T0((hx,10));sz=2*rad+5;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c]);s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c])
 c0=D0((hx,-10));s.center((c0[0]-sz,c0[1]),(c0[0]+sz,c0[1]),anchors=[c0]);s.center((c0[0],c0[1]-sz),(c0[0],c0[1]+sz),anchors=[c0])
 u=(math.sqrt(.5),-math.sqrt(.5));q=(c[0]+2*rad*u[0],c[1]+2*rad*u[1]);el=(c[0]+33*u[0],c[1]+33*u[1]);s.leader(q,el,(180,el[1]),('⌀6'if i==1 else'⌀8')if m!='wrong_feature'else'⌀9')
 s.text(350,220,'Координаты центра отверстия, мм',3.5,False)
 table(s,(350,400,445,490,570),229,[('Эл.','X','Y','Адрес'),('C',str(hx)if m!='wrong_addr'else str(hx+1),'10','Сквозное')])
 s.text(350,267,'Начало — нижний левый угол.',3.5,False);s.text(350,276,'X вправо, Y вверх на виде сверху.',3.5,False);s.text(350,285,'Z от нижней плоскости, мм.',3.5,False)
 s.text(350,300,'Выемка открыта '+('сверху.'if i==1 else'снизу.'),3.5,False)
 notes=['1. Материал, допуски и шероховатость','   не заданы.','2. Учебная деталировка. Не выпуск КД.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for j,t0 in enumerate(notes):s.text(405,321+9*j,t0,3.5,False)
 stamp(s,R0['designation'],['Планка '+('продольная'if i==1 else'поперечная'),'учебная'],'А2');s.c.showPage();s.c.save()
if __name__=='__main__':
 render(ROOT/'SPURV-0392.step',ROOT/'SPURV-0392.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
 for i in range(1,3):detail_render(ROOT/f'P{i}.step',ROOT/f'P{i}.pdf',i)
