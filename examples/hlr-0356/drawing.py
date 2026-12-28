from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(60+2*q[0],90-2*q[1]);T=lambda q:(60+2*q[0],330-2*q[1]);D=lambda q:(440+2*q[0],130-2*q[1]);A=lambda q:(360+2*q[0],416-2*q[1]);B=lambda q:(700+2*q[0],90-2*q[1]);C=lambda q:(440+2*q[0],416-2*q[1])
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;v=(x-5.5*dx,y-5.5*dy);s.poly([q,(v[0]-.85*dy,v[1]+.85*dx),(v[0]+.85*dy,v[1]-.85*dx)],fill=1)
def mark(s,q,d,axis,t,xy,m):
 if m=='reverse_'+t:d=(-d[0],-d[1])
 outer,inner=(5,5) if m=='old_terminal_tick' else (5.7,2.5) if m=='wrong_outside_tick' else (2.5,3.5) if m=='short_terminal_tick' else (2.5,5.7);s.line((q[0]+outer*axis[0],q[1]+outer*axis[1]),(q[0]-inner*axis[0],q[1]-inner*axis[1]),.8);s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(*xy,t,7)
def rough(s,face,el,tip,value,removal=False,method=None):
 # ГОСТ 2.309-73 рис. 2б,4: actual pointer, removal bar at h, method above shelf and Ra below.
 if method and not removal:raise ValueError('explicit authorized method requires its removal symbol')
 s.line(face,el,.30);s.line(el,tip,.30);v=(face[0]-el[0],face[1]-el[1]);d=math.hypot(*v);s.arrow(*face,v[0]/d,v[1]/d)
 x,y=tip;h=4;H=7.8;span=math.sqrt(3);a=(x-h/span,y-h);b=(x+H/span,y-H);s.line(a,tip,.30);s.line(tip,b,.30)
 if removal:s.line(a,(x+h/span,y-h),.30)
 end=(x+(38 if method else 28),y-H);s.line(b,end,.30);s.text(x+5,y-2.7,value,3.5,False)
 if method:s.text(x+5,y-H-1.6,method,3.5,False)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,c=views(solid)
 outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,(lambda q:(360+3*q[0],416-3*q[1]))if m=='wrong_scale_A'else A,m,'A');section(s,b,B,m,'B');section(s,c,C,m,'C')
 for x,y,lab in [(590,110,'Г'),(210,346,'А-А'),(596,22,'Б-Б'),(544,362,'В-В')]:s.text(x,y,lab if m!='wrong_caption'or lab!='В-В'else'Б-Б',7)
 # Main view + top projection. Bottom view is separately named Г with true opposite direction.
 s.hd(60,360,107,90,90,'150±0,2'if m!='wrong_L'else'151±0,2');s.vd(402,122,330,360,360,'104±0,2'if m!='wrong_W'else'105±0,2');s.vd(385,46,90,360,360,'22±0,1'if m!='wrong_H'else'23±0,1')
 for q,xy in [((48,190),(36,175)),((372,190),(384,175))]:mark(s,q,(0,1),(-1,0) if q[0]==48 else (1,0),'А',xy,m)
 for y in (118,350):
  mark(s,(660,y),(1,0),(0,-1) if y==118 else (0,1),'Б',(640,y-4),m);mark(s,(594,y),(-1,0),(0,-1) if y==118 else (0,1),'В',(615,y-4),m)
 q=(390,98);s.line((390,110),q,.30);big(s,q,(0,1)if m=='reverse_Г'else(0,-1));s.text(407,107,'Г',7)
 # Explicit addressed feature tags, geometry and dimensions are tied to the table; no repeated closed dimension chain.
 for x,y,lab in [(26,25,'P1'),(115,69,'P2'),(37,77,'P3'),(77,47,'О')]:s.text(*T((x,y)),lab,5)
 for x,y,lab in [(36,25,'C1'),(36,74,'C2'),(119,25,'C3'),(115,78,'C4'),(77,47,'О')]:s.text(*D((x,-y)),lab,5)
 # The radius label attaches to a true corner on the underside opening, and the width is table-controlled.
 rt=math.sqrt(2);s.leader(D((81+3/rt,-56-3/rt)),(640,266),(685,266),'R3 (4 места)'if m!='wrong_R_label'else'R2 (4 места)')
 # Roughness on three actual top-plane edges with separate face identity. Methods not supplied, signs without removal bar.
 rv=['Ra 1,6','Ra 3,2','Ra 0,8'];rv=rv[::-1]if m=='swap_Ra'else rv
 rough(s,F((18,26))if m!='P1_wrong_pointer'else F((18,22)),(120,20),(145,20),rv[0],m=='false_removal')
 rough(s,A((-115,26))if m!='P2_wrong_pointer'else A((-115,22)),(115,343),(130,343),rv[1])
 rough(s,A((-35,30))if m!='P3_wrong_pointer'else A((-35,22)),(305,345),(320,345),rv[2])
 if m=='general_Ra':rough(s,(785,40),(790,40),(798,40),'Ra 3,2')
 # Table: dimensions directly specified by face-coordinate address, no unconfirmed tolerances.
 x=(45,75,120,165,210,255,310,410);y0=445;dy=11
 rows=[('Зона','X','Y','Длина X','Ширина Y','Глуб./выс.','Открытие'),('C1','8','8','57','35','14','Снизу'),('C2','8','53','57','43','10','Снизу'),('C3','89','8','61','35','12','Снизу, X150'),('C4','89','53','53','51','16','Снизу, Y104'),('P1','14','16','24','18','4±0,1','Сверху'),('P2','103','60','24','18','4±0,1','Сверху'),('P3','22','66','30','22','8±0,1','Сверху'),('О','70','35','14±0,1','24','Сквозное','Снизу, сверху')]
 if m=='swap_C_depth':rows[1],rows[2]=('C1','8','8','57','35','10','Снизу'),('C2','8','53','57','43','14','Снизу')
 if m=='wrong_C3_open':rows[3]=('C3','89','8','61','35','12','Снизу')
 if m=='wrong_pad_height':rows[7]=('P3','22','66','30','22','4±0,1','Сверху')
 if m=='wrong_window_tol':rows[8]=('О','70','35','14±0,2','24','Сквозное','Снизу, сверху')
 s.text(45,435,'Координаты от нижнего левого угла детали, мм',3.5,False)
 for i in range(len(rows)+1):s.line((x[0],y0+dy*i),(x[-1],y0+dy*i),.30)
 for xx in x:s.line((xx,y0),(xx,y0+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(45,555,'X вправо, Y вверх на виде сверху; Y вниз на виде Г.',3.5,False);s.text(45,565,'Глубины C от Z0; высоты P от Z22. Размеры в мм.',3.5,False)
 notes=['1. C1–C4 — нижние карманы.','2. P1–P3 — верхние площадки; Ra только','   на указанных торцах.','3. Неуказанные Ra и допуски не заданы.','4. Материал, технология и назначение','   не определены.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Платформа наземного','учебного оптического','стенда']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0356.step',ROOT/'SPURV-0356.pdf')
