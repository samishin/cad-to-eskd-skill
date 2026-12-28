from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(75+2*q[0],105-2*q[1]);T=lambda q:(75+2*q[0],340-2*q[1]);D=lambda q:(430+2*q[0],140-2*q[1]);A=lambda q:(330+2*q[0],465-2*q[1]);B=lambda q:(730+2*q[0],465-2*q[1]);C=lambda q:(700+2*q[0],100-2*q[1])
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
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,c=views(solid);outline(s,f,F);outline(s,t,T);outline(s,d,D)
 removed(s,a,(lambda q:(330+3*q[0],465-3*q[1]))if m=='wrong_scale_A'else A,m,'A');removed(s,b,B,m,'B');section(s,c,C,m,'C')
 for x,y,lab in [(205,402,'А-А'),(605,402,'Б-Б'),(624,17,'В-В'),(455,124,'Г')]:s.text(x,y,lab if m!='wrong_caption'or lab!='Б-Б'else'А-А',7)
 s.hd(75,327,133,105,105,'126±0,2'if m!='wrong_L'else'127±0,2');s.vd(65,53,105,75,75,'26±0,1'if m!='wrong_H'else'27±0,1');s.vd(712,140,316,682,682,'88±0,2'if m!='wrong_W'else'89±0,2')
 # View Г is true opposite-end view from underneath.
 q=(347,113);s.line((347,125),q,.30);big(s,q,(0,1)if m=='reverse_Г'else(0,-1));s.text(360,120,'Г',7)
 r=math.sqrt(.5)
 for corner,out,direction,tag,labeldelta in [((75,340),(-r,r),(r,r),'А',(-10,22)),((251,164),(r,-r),(r,r),'А',(13,-13)),((327,164),(r,-r),(-r,-r),'Б',(12,-13)),((151,340),(-r,r),(-r,-r),'Б',(-9,22)),((199,164),(0,-1),(1,0),'В',(-20,-2)),((199,372),(0,1),(1,0),'В',(-20,4))]:
  q=(corner[0]+12*out[0],corner[1]+12*out[1]);cut_mark(s,q,out,direction,tag,(q[0]+labeldelta[0],q[1]+labeldelta[1]),m)
 # True distinct mean path axes: dash-dot along angular sweep, physical radial dimension points on mean arc.
 c0,c1=T((0,0)),T((126,88));arc_axis(s,c0,52,0,90);arc_axis(s,c1,64,180,90)
 if m=='axis_solid':s.arc(*c0,52,0,90,.30)
 def point(c,rr,deg):t=math.radians(deg);return(c[0]+rr*math.cos(t),c[1]-rr*math.sin(t))
 q0=point(c0,52,25);e0=point(c0,90,25);q1=point(c1,64,200);e1=point(c1,94,200)
 s.leader(q0,e0,(205,e0[1]),'R26±0,1'if m!='wrong_A_path'else'R32±0,1');s.leader(q1,e1,(185,e1[1]),'R32±0,1'if m!='wrong_B_path'else'R26±0,1')
 # Actual mean centre directions from each corner, short axes at geometrical corners; no faux shared centre.
 for c in(c0,c1):
  s.center((c[0]-7,c[1]),(c[0]+7,c[1]),anchors=[c]);s.center((c[0],c[1]-7),(c[0],c[1]+7),anchors=[c])
 # Removed sections normal profiles: directly sized A width and depth, B wall height and true semicircular R.
 s.hd(270,286,395,413,413,'8±0,1'if m!='wrong_A_width'else'9±0,1');s.vd(279,413,433,286,286,'10±0,1'if m!='wrong_A_depth'else'11±0,1')
 s.vd(785,413,429,676,676,'8±0,1'if m!='wrong_B_wall'else'9±0,1')
 q=(666+5*math.sqrt(2),429+5*math.sqrt(2));el=(630,393);s.leader(q,el,(590,393),'R5±0,1'if m!='wrong_B_bottom'else'R4±0,1')
 # Three local assigned roughness surfaces, no method or global Ra.
 av,bv,pv='Ra 3,2','Ra 1,6','Ra 3,2'
 if m=='swap_Ra':av,bv=bv,av
 rough(s,A((-23,16))if m!='A_wrong_pointer'else A((-23,26)),(300,387),(325,387),av,m=='false_removal')
 rough(s,B((-32,13))if m!='B_wrong_pointer'else B((-32,18)),(700,386),(720,386),bv)
 rough(s,C((-42,-4))if m!='P_wrong_pointer'else C((-42,0)),(600,120),(610,120),pv)
 if m=='general_Ra':rough(s,(785,40),(790,40),(798,40),'Ra 3,2')
 # Tongue extension and axial heights, and lower pad height in actual full cut. Other coordinate sizes table.
 s.hd(700,732,25,60,76,'16'if m!='wrong_extension'else'17')
 s.line((592,100),(577,100),.30);s.line((592,108),(577,108),.30);s.line((579,94),(579,114),.30);s.arrow(579,100,0,1);s.arrow(579,108,0,-1);s.text(563,115,'4±0,1'if m!='wrong_pad_height'else'5±0,1',3.5)
 # A compact address table, no duplicated closed dimension chains. Heights are coordinates referred to Z0.
 cols=(45,100,155,210,265,320,410);y0=490;dy=11
 rows=[('Элемент','X начала','Y начала','Длина X','Ширина Y','Уровень Z'),('Язычок','54','-16','16','см.В-В','6 / 12 / 20'),('Площадка','47','30','35','24','см.В-В')]
 if m=='wrong_table':rows[1]=('Язычок','55','-16','16','см.В-В','6 / 12 / 20')
 s.text(45,484,'Координаты от угла А на виде сверху, мм',3.5,False)
 for i in range(len(rows)+1):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.30)
 for xx in cols:s.line((xx,y0),(xx,y0+len(rows)*dy),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(45,535,'A: угол (0; 0); B: угол (126; 88). Дуги по 90°.',3.5,False);s.text(45,545,'R26 и R32 — средние радиусы каналов.',3.5,False);s.text(45,555,'Z0 — нижняя плоскость основного тела.',3.5,False);s.text(45,565,'Уровни язычка: низ / верх конца / верх корня.',3.5,False)
 notes=['1. Каналы A, B раздельны, открыты','   сверху и на двух торцах каждый.','2. Ra только на указанных поверхностях.','3. Неуказанные Ra и допуски не заданы.','4. Материал, технология и назначение','   не определены.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,480+8*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Образец держателя','декоративных','световодов']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0358.step',ROOT/'SPURV-0358.pdf')
