from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import center_segments
F=lambda q:(400+2*q[0],140-2*q[1]);D=lambda q:(100+2*q[0],140-2*q[1]);T=lambda q:(400+2*q[0],390-2*q[1])
A=lambda q:(680+5*q[0],210-5*q[1]);B=lambda q:(680+5*q[0],330-5*q[1])
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,hatch=True):
 if hatch:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 lines(s,g['section'],fn)
def pol(c,r,a):return (c[0]+r*math.cos(math.radians(a)),c[1]-r*math.sin(math.radians(a)))
def arc_axis(s,c,r,a,b,m=None):
 # Arc-length dash-dot pattern; same physical stroke/gap lengths as straight axes, not a solid outline.
 L=r*math.radians(b-a)
 if m=='solid_axis_arc':s.arc(*c,r,a,b-a,.30);return
 for p,q in center_segments((0,0),(L,0)):
  s.arc(*c,r,a+math.degrees(p[0]/r),math.degrees((q[0]-p[0])/r),.30)
def rottext(s,x,y,t,angle):
 s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(angle);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def angle(s,c,a,b,r,label,lab_angle,lab_radius,outer=None):
 if outer is None:
  s.line(c,pol(c,r+3,a),s.thin);s.line(c,pol(c,r+3,b),s.thin)
 else:
  s.line(pol(c,outer,a),pol(c,r+3,a),s.thin) # second ray already supplied by aligned end dimension
 s.arc(*c,r,a,b-a,s.thin)
 for th,sgn in ((a,-1),(b,1)):
  t=math.radians(th);s.arrow(*pol(c,r,th),-sgn*math.sin(t),-sgn*math.cos(t))
 rottext(s,*pol(c,lab_radius,lab_angle),label,lab_angle+90)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def mark_oblique(s,c,th,label,lab_pts,m=None):
 e=(math.sin(math.radians(th)),math.cos(math.radians(th)));d=(-math.cos(math.radians(th)),math.sin(math.radians(th)))
 if m=='reverse_B' and th==30:d=(-d[0],-d[1])
 for sg,lp in zip((-1,1),lab_pts):
  dist=18 if m in ('terminal_old','relocation_missing_shift') else 19
  x,y=(c[0]+dist*sg*e[0],c[1]+dist*sg*e[1])
  draw_tick(s,(x,y),(sg*e[0],sg*e[1]),5,m,width=.8,first_vector=(-e[0],-e[1]))
  s.line((x-13*d[0],y-13*d[1]),(x,y),.30);bigarrow(s,x,y,*d);s.text(*lp,label,7)
def aligned(s,q,r,offset,label):
 L=math.dist(q,r);u=((r[0]-q[0])/L,(r[1]-q[1])/L);n=(-u[1],u[0])
 a=(q[0]+offset*n[0],q[1]+offset*n[1]);b=(r[0]+offset*n[0],r[1]+offset*n[1])
 s.line(q,(a[0]+2*n[0],a[1]+2*n[1]),.30);s.line(r,(b[0]+2*n[0],b[1]+2*n[1]),.30)
 s.line(a,b,.30);s.arrow(*a,-u[0],-u[1]);s.arrow(*b,*u)
 mid=((a[0]+b[0])/2-1.6*n[0],(a[1]+b[1])/2-1.6*n[1]);rottext(s,*mid,label,math.degrees(math.atan2(-u[1],u[0])))
def rough(s,a,b,v):
 s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d)
 draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 if m=='thin_old':s.thin=.22
 solid=cq.importers.importStep(str(step)).val();f,d,t,a,b,c=views(solid)
 outline(s,f,F);outline(s,d,D);outline(s,t,T)
 if m=='wrong_normal_section':
  a=normal_section(solid,(15,0,0),(math.cos(math.radians(15)),0,math.sin(math.radians(15))),(0,1,0))
 section(s,a,A,m!='missing_hatch_A')
 if m in ('duplicate_section','duplicate_section_no_label'):
  section(s,b,B,True)
  if m=='duplicate_section':s.text(680,288,'Б-Б (5:1)',7)
 # Actual projected centerlines; only true radii in their true bend plane, no fictional radius in F.
 s.center(F((-3,0)),F((60,0)),anchors=[F((35,0))])
 s.center(F((60,0)),F((60,41)),anchors=[])
 s.center(D((-9,0)),D((70,0)),anchors=[D((25,0))])
 arc_axis(s,D((70,18)),36,-90,-30,m)
 p4=(85.5884572681199,9);p5=(100.5884572681199,34.9807621135332)
 s.center(D(p4),D((p5[0]+1.5,p5[1]+3*math.sqrt(3)/2)),anchors=[])
 s.center(T((-3,0)),T((35,0)),anchors=[])
 arc_axis(s,T((35,25)),50,-90,0,m)
 s.center(T((60,25)),T((60,p5[0]+8)),anchors=[T((60,70)),T((60,p4[0]))])
 for fn in (A,):
  x,y=fn((0,0));s.center((x-34,y),(x+34,y),anchors=[(x,y)]);s.center((x,y-34),(x,y+34),anchors=[(x,y)])
 # Actual normal plane A-A through straight 1.
 for yy0,sg in ((122,-1),(158,1)):
  yy=yy0 if m in ('terminal_old','relocation_missing_shift') else yy0+sg
  xx=431 if m=='relocation_wrong_station' and sg==-1 else 430
  draw_tick(s,(xx,yy),(0,sg),5,m,first=(sg==-1),width=.8,first_vector=(0,-1));s.line((xx+13,yy),(xx,yy),.30);bigarrow(s,xx,yy,-1,0);s.text(451,yy0+2,'А',7)
 oB=D((79,18*(1-math.sqrt(3)/2)));oC=D((p4[0]+7.5,p4[1]+15*math.sqrt(3)/2))
 mark_oblique(s,oB,30,'Б' if m=='wrong_section_label' else 'А',[(247,105),(283,174)],m)
 mark_oblique(s,oC,60,'А',[(264,72),(312,103)],m)
 s.text(680,151,'А-А (5:1)',7)
 # All specified straight lengths and bend radii are centerline measures.
 s.hd(400,470,420,390,390,'35±0,2' if m!='wrong_length1' else '36±0,2')
 s.vd(550,250,340,520,520,'45±0,2' if m!='wrong_length2' else '46±0,2')
 aligned(s,D(p4),D(p5),35,'30±0,2' if m!='wrong_length3' else '31±0,2')
 c1=T((35,25));tip=pol(c1,50,-45);s.leader(tip,(523.033008588991,393.033008588991),(560,393.033008588991),'R25±0,2' if m!='wrong_radius1' else 'R26±0,2')
 c2=D((70,18));tip2=pol(c2,36,-78);e=(c2[0]-22*math.cos(math.radians(-78)),c2[1]+22*math.sin(math.radians(-78)))
 s.leader(tip2,e,(e[0]-35,e[1]),'R18±0,2' if m!='wrong_radius2' else 'R19±0,2')
 angle(s,c1,-90,0,30,'90°±1°' if m!='wrong_angle1' else '89°±1°',-65,24)
 angle(s,c2,-90,-30,65,'60°±1°' if m!='wrong_angle2' else '61°±1°',-67,70,outer=36)
 # Genuine circular normal section, outer diameter and normal wall thickness.
 s.hd(650,710,255,210,210,'⌀12±0,1' if m!='wrong_d' else '⌀13±0,1')
 s.hd(700,710,164,210,210,'2±0,1' if m!='wrong_t' else '2,5±0,1',short=True)
 s.text(680,271,'⌀8 мм*' if m!='wrong_inner' else '⌀9 мм*',3.5)
 # Identical plain ends: one true end-face edge gets the assigned Ra, §3 ГОСТ 2.411.
 rough(s,F((0,3)),(369,102),'3,2' if m!='wrong_end_ra' else '1,6')
 # Audit/reference station coordinates, derived from the explicit drawing dimensions.
 x=[45,75,132,189,246,350];y0=280;dy=11
 s.text(x[0],270,'Контрольные координаты оси, мм*',5,False)
 for row in range(8):s.line((x[0],y0+row*dy),(x[-1],y0+row*dy),.30)
 for xx in x:s.line((xx,y0),(xx,y0+7*dy),.30)
 data=[('Точка','X','Y','Z','Положение'),('0','0','0','0','Начало трубы'),('1','35','0','0','Начало гиба 1'),('2','60','25','0','Конец гиба 1'),('3','60','70','0','Начало гиба 2'),('4','60','85,588','9','Конец гиба 2'),('5','60','100,588','34,981','Конец трубы')]
 if m=='wrong_station_coord':data[5]=('4','60','86,588','9','Конец гиба 2')
 if m=='swap_station':data[4],data[5]=data[5],data[4]
 for i,row in enumerate(data):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+7+dy*i,tx,3.5)
 s.text(45,376,'Три одинаковых сечения А-А:',3.5,False)
 s.text(45,385,'15 мм от начала прямого участка 1.',3.5,False)
 s.text(45,394,'30° от начала гиба 2.',3.5,False)
 s.text(45,403,'15 мм от начала прямого участка 3.',3.5,False)
 s.text(45,412,'Система правая; 0 — центр начального торца.',3.5,False)
 s.text(45,421,'X — вдоль участка 1, Y — вдоль 2; Z = X×Y.',3.5,False)
 notes=['1. R и длины прямых участков — по оси.',
 '2. Гиб 1 в плоскости XY, гиб 2 в плоскости',
 '   YZ при X=60 мм*. Угол между',
 '   плоскостями гибов 90°±1°.',
 '3. Толщина стенки задана по нормали.',
 '4. Торцы одинаковые, плоские, Ra 3,2.',
 '   Остальные поверхности не нормированы.',
 '5. * Размеры для справок; координаты округлены.',
 '6. Материал, технология и развёртка не заданы.',
 '7. Учебный лист. Не для производства.']
 if m=='wrong_planes_note':notes[3]='   плоскостями гибов 80°±1°.'
 if m=='wrong_thickness_note':notes[4]='3. Толщина стенки задана по вертикали.'
 for i,tx in enumerate(notes):s.text(652,444+8*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0286.step',ROOT/'SPURV-0286.pdf')
