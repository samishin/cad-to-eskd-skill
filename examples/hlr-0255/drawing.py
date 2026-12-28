from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from section_geometry import closed_loops
F=lambda q:(180+2*q[0],155-2*q[1]);T=lambda q:(180+2*q[0],320-2*q[1]);A=lambda q:(490+2*q[0],155-2*q[1]);B=lambda q:(490+2*q[0],320-2*q[1]);C=lambda q:(720+2*q[0],155-2*q[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def cut(s,g,fn,m,tag):
 if m!='no_'+tag+'_hatch':
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
   for q in p[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 outline(s,g['full'],fn)
def mark(s,x,y,t,d,m,tag):
 if m=='missing_cut_'+tag:return
 dx,dy=d
 if m=='reverse_A' and tag=='A':dx,dy=-dx,-dy
 draw_tick(s,(x,y),((-1 if x<180 else 1,0) if tag in ('A','B') else (0,-1 if y<320 else 1)),4,m,first=(x,y)==(57,336),width=.8,first_vector=(-dy,dx));s.line((x-12*dx,y-12*dy),(x,y),s.thin);s.arrow(x,y,dx,dy)
 if dx:s.text(x-20*dx,y-3,t,7)
 else:s.text(x,y-19*dy,t,7)
def rough(s,a,b,v):
 s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d);draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0255 Корпус с тремя расточками');s.rect(20,5,836,589,.60)
 if m=='old_width':s.thin=.22
 solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid);outline(s,f,F);outline(s,t,T);cut(s,a,A,m,'A');cut(s,b,B,m,'B');cut(s,c,C,m,'C')
 s.text(490,62,'Б-Б' if m=='wrong_label' else 'А-А',7);s.text(490,227,'Б-Б',7);s.text(720,62,'В-В',7)
 s.hd(70,290,179,155,155,'110' if m!='wrong_length' else '111')
 s.vd(38,83,155,70,70,'36' if m!='wrong_height' else '37')
 s.hd(70,96,167,155,135,'13' if m!='wrong_window_x' else '14')
 s.hd(96,194,71,111,111,'49' if m!='wrong_window_width' else '50')
 s.vd(214,111,135,194,194,'12' if m!='wrong_window_height' else '13')
 s.vd(226,135,155,194,290,'10' if m!='wrong_window_z' else '11')
 s.vd(35,246,394,70,70,'74' if m!='wrong_width' else '75')
 s.vd(628,328,394,504,600,'33' if m!='wrong_window_depth' else '34')
 s.vd(810,83,119,758,758,'18' if m!='wrong_blind_depth' else '19')
 for xx in (57,303):mark(s,xx,336,'А',(0,-1),m,'A');mark(s,xx,115,'Б',(0,1),m,'B')
 for yy in (233,407):mark(s,240,yy,'В',(-1,0),m,'C')
 for fn in (T,B):
  for x,y in ((-32,-8),(-4,-8),(30,13)):
   xx,yy=fn((x,y));s.center((xx-9,yy),(xx+9,yy),anchors=[(xx,yy)]);s.center((xx,yy-9),(xx,yy+9),anchors=[(xx,yy)])
 for tip,el,end,lab in [((116-14/math.sqrt(2),336-14/math.sqrt(2)),(97,303),(83,303),'1'),((172+18/math.sqrt(2),336-18/math.sqrt(2)),(190,302),(208,302),'2'),((240+12/math.sqrt(2),294-12/math.sqrt(2)),(267,273),(282,273),'3')]:
  s.leader(tip,el,end,'2' if m=='swap_hole_label' and lab=='1' else lab)
 s.line((70,399),(70,418),s.thin);s.line((65,394),(45,394),s.thin)
 s.line((70,414),(92,414),s.thin);s.arrow(92,414,1,0);s.text(97,415.5,'X',3.5)
 s.line((50,394),(50,372),s.thin);s.arrow(50,372,0,-1);s.text(50,367,'Y',3.5);s.text(59,403,'0',3.5)
 rough(s,A((-39,30)),(397,70),'1,6' if m!='wrong_Ra1' else '3,2')
 rough(s,A((5,30)),(522,70),'3,2' if m!='wrong_Ra2' else '1,6')
 rough(s,C((7,29)),(749,68),'0,8' if m!='wrong_Ra3' else '3,2')
 rough(s,B((-42,-20)),(430,420),'3,2' if m!='wrong_RaW' else '1,6')
 cols=[70,96,140,183,226,290];y=464
 rows=[('№','⌀, мм','X, мм','Y, мм','Отверстие'),('1','14±0,1','23','29','Сквозное'),('2','18±0,1','51','29','Сквозное'),('3','12±0,05','85','50','Глухое')]
 if m=='swap_table_centers':rows[1],rows[2]=('1','14±0,1','51','29','Сквозное'),('2','18±0,1','23','29','Сквозное')
 if m=='wrong_table_d':rows[3]=('3','13±0,05','85','50','Глухое')
 s.text(180,459,'Координаты отверстий',4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),s.thin)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),s.thin)
 for i,row in enumerate(rows):
  for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,v,3.5)
 notes=['1. X, Y от кромок основания (вид сверху).','2. Боковое окно сообщается с отверстиями 1 и 2.','    Отверстие 3 глухое, с окном не сообщается.','3. Ra 3,2 окна — для его плоских поверхностей.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
 if m=='wrong_connectivity':notes[2]='    Отверстие 3 сообщается с окном.'
 for i,x in enumerate(notes):s.text(652,466+8*i,x,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='02',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0255.step',ROOT/'SPURV-0255.pdf')
