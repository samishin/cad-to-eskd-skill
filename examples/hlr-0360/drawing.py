from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(60+2*q[0],96-2*q[1]);T=lambda q:(60+2*q[0],330-2*q[1]);A=lambda q:(450+2*q[0],96-2*q[1]);B=lambda q:(560+2*q[0],205-2*q[1]);C=lambda q:(600+2*q[0],315-2*q[1])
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
 s.line((q[0]-5*axis[0],q[1]-5*axis[1]),(q[0]+5*axis[0],q[1]+5*axis[1]),.8);s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(*xy,t,7)
def rough(s,face,el,tip,value,removal=False,method=None):
 # ГОСТ 2.309-73 рис. 2б,4: actual pointer, removal bar at h, method above shelf and Ra below.
 if method and not removal:raise ValueError('explicit authorized method requires its removal symbol')
 s.line(face,el,.30);s.line(el,tip,.30);v=(face[0]-el[0],face[1]-el[1]);d=math.hypot(*v);s.arrow(*face,v[0]/d,v[1]/d)
 x,y=tip;h=4;H=7.8;span=math.sqrt(3);a=(x-h/span,y-h);b=(x+H/span,y-H);s.line(a,tip,.30);s.line(tip,b,.30)
 if removal:s.line(a,(x+h/span,y-h),.30)
 end=(x+(38 if method else 28),y-H);s.line(b,end,.30);s.text(x+5,y-2.7,value,3.5,False)
 if method:s.text(x+5,y-H-1.6,method,3.5,False)
def cut_mark(s,q,out,d,t,xy,m):
 # ГОСТ2.305 §6.5: arrow at 2.5 mm from OUTER end; stroke length8 (2.5+5.5), 2.303 table1.
 if m=='reverse_'+t:d=(-d[0],-d[1])
 x,y=q;ox,oy=out;dx,dy=d
 oa,ia=(5,5)if m=='bad_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.5)
 s.line((x+oa*ox,y+oa*oy),(x-ia*ox,y-ia*oy),.8);s.line((x-13*dx,y-13*dy),q,.30);big(s,q,d);s.text(*xy,t,7)
def arc_axis(s,c,r,start,sweep):
 # Explicit real dash-dot arc pattern along same nominal circle; not solid contour.
 total=math.radians(sweep)*r;at=0;i=0;pat=(10,3,1,3)
 while at<total-1e-8:
  ln=min(pat[i%4],total-at)
  if i%2==0:s.arc(*c,r,start+math.degrees(at/r),math.degrees(ln/r),.30)
  at+=ln;i+=1
def removed(s,g,fn,m,label):
 if m=='false_full_'+label:outline(s,g['full'],fn)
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
def world(u,v):return (30+math.sqrt(3)/2*u-.5*v,25+.5*u+math.sqrt(3)/2*v)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid);outline(s,f,F);outline(s,t,T);section(s,a,A,m,'A');section(s,b,(lambda q:(560+3*q[0],205-3*q[1]))if m=='wrong_scale_B'else B,m,'B');section(s,c,C,m,'C')
 for x,y,lab in [(610,20,'А-А'),(590,130,'Б-Б'),(610,240,'В-В')]:s.text(x,y,lab if m!='wrong_caption'or lab!='В-В'else'Б-Б',7)
 s.text(665,20,'Y=12 мм',3.5);s.text(660,130,'u=45 мм',3.5);s.text(680,240,'u=76 мм',3.5);s.text(610,330,'В-В пересекает также P2 и P3.',3.5)
 s.hd(450,770,112,96,96,'160'if m!='wrong_L'else'161');s.vd(35,130,330,60,60,'100'if m!='wrong_W'else'101');s.vd(45,72,96,60,60,'12'if m!='wrong_H'else'13')
 # A cut face y12; two actual oblique planes u45/u76 through actual body boundaries.
 for q,out,xy in[((48,306),(-1,0),(46,292)),((392,306),(1,0),(399,292))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 cc=math.sqrt(3)/2;vup=(-.5,-cc);toward=(-cc,.5)
 for u,tag in[(45,'Б'),(76,'В')]:
  for y,out in[(0,(.5,cc)),(100,vup)]:
   v=(y-25-.5*u)/cc;q0=T(world(u,v));q=(q0[0]+12*out[0],q0[1]+12*out[1]);lab=(q[0]+16,q[1]+3)if y==100 else(q[0]+16,q[1]+13);cut_mark(s,q,out,toward,tag,lab,m)
 # Actual separate local means: angular dimension with physical reference rays and directed arc arrows.
 O=T((30,25));radius=45;end=(O[0]+radius*cc,O[1]-radius*.5);start=(O[0]+radius,O[1]);s.line(O,(O[0]+radius+10,O[1]),.30);s.line(O,(O[0]+(radius+10)*cc,O[1]-(radius+10)*.5),.30);s.arc(*O,radius,0,29 if m=='wrong_arc'else 30,.30);s.arrow(*start,0,1);s.arrow(*end,-.5,-cc);s.text(O[0]+58*math.cos(math.radians(15)),O[1]-58*math.sin(math.radians(15)),'30°'if m!='wrong_angle'else'29°',3.5)
 # Feature labels on true plan; radii attached independently to true semicircular ends.
 for x,y,lab in[(52.5,12,'P1'),(121.5,12,'P2'),(139,2.5,'P3')]:s.text(*T((x,y)),lab,4)
 for u,v,lab in[(20,5,'W1'),(50,15,'W2'),(47,6.5,'P4'),(76.5,2.5,'P5')]:s.text(*T(world(u,v)),lab,3.5)
 s.leader(T((36,12)),(110,294),(80,294),'R4 (2 места)'if m!='wrong_R4'else'R5 (2 места)');s.leader(T((138,12)),(340,280),(305,280),'R5 (2 места)'if m!='wrong_R5'else'R4 (2 места)')
 for x0,x1,g0,g1,r in[(140,190,157,173,8),(280,326,295,311,10)]:
  for x in(x0,x1):s.center((x,306-r-3),(x,306+r+3),anchors=[(x,306)],solid=m=='solid_axis')
  s.center((x0-r-3,306),(g0,306),anchors=[(x0,306)],solid=m=='solid_axis');s.center((g1,306),(x1+r+3,306),anchors=[(x1,306)],solid=m=='solid_axis')
 # Section A shows through and blind independent base capsules. Section B/C expose oblique feature depths and extra actual base cuts.
 s.text(*A((52.5,7)),'P1',4);s.text(*A((121.5,9.5)),'P2',4)
 s.text(*B((6.5,23)),'P4',3.5);s.text(*C((2.5,21)),'P5',3.5)
 # Coordinates and dimensions are assigned once; no redundant dimension chain and no inferred tolerance/roughness.
 cols=(45,75,120,165,210,270,325,380,445);y0=390;dy=11
 rows=[('Зона','Система','X / u','Y / v','Длина','Ширина','Выс./глуб.','Открытие'),('W1','X,Y','30','25','100','18','13','Выступ'),('W2','u,v','15','12','70','6','4','Ступень'),('P1','X,Y','40','12','25','По R4','Сквозное','По Z'),('P2','X,Y','110','12','23','По R5','5','Сверху'),('P3','X,Y','130','0','18','5','3','Y=0'),('P4','u,v','30','4','34','5','4','Сверху'),('P5','u,v','70','0','13','5','8','v=0')]
 if m=='wrong_P2_depth':rows[4]=('P2','X,Y','110','12','23','По R5','6','Сверху')
 if m=='wrong_P4_addr':rows[6]=('P4','u,v','31','4','34','5','4','Сверху')
 if m=='wrong_P5_open':rows[7]=('P5','u,v','70','0','13','5','8','Закрыто')
 if m=='wrong_W2':rows[2]=('W2','u,v','15','0','70','6','4','Ступень')
 s.text(45,380,'Координаты и размеры элементов, мм',3.5,False)
 for i in range(len(rows)+1):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.30)
 for xx in cols:s.line((xx,y0),(xx,y0+len(rows)*dy),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(45,490,'X,Y — от нижнего левого угла на виде сверху.',3.5,False);s.text(45,500,'u,v — от начала W1; u под 30° к X, v под 90° к u.',3.5,False);s.text(45,510,'P1/P2: X,Y первого центра; длина между центрами.',3.5,False);s.text(45,520,'Высота W1 от Z12, W2 от Z25; Z0 — низ тела.',3.5,False);s.text(45,530,'Глубины P2/P3 от Z12, P4/P5 от Z25.',3.5,False)
 s.text(45,540,'W1: X,Y — начало; длина по u, ширина по v.',3.5,False)
 notes=['1. W1, W2 — выступ и ступень.','2. P1 — сквозной паз; P2 — глухой.','3. P3 и P5 открыты на указанные грани.','4. Материал, допуски, шероховатость','   и технология не заданы.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='4. Все поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Планка угловая','учебная с площадками']):s.text(751,559+10*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0360.step',ROOT/'SPURV-0360.pdf')
