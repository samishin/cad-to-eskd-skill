from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
F=lambda q:(75+2*q[0],135-2*q[1])
T=lambda q:(75+2*q[0],310-2*q[1])
G=lambda q:(350+2*q[0],470-2*q[1])
A=lambda q:(420+2*q[0],190-2*q[1])
B=lambda q:(820+2*q[0],265-2*q[1])
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def hatch(s,g,fn):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
  for q in pp[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
 s.c.restoreState()
def cut(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:hatch(s,g,fn)
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;u=(x-5.5*dx,y-5.5*dy);s.poly([q,(u[0]-.85*dy,u[1]+.85*dx),(u[0]+.85*dy,u[1]-.85*dx)],fill=1)
def mark(s,q,d,u,label,m):
 if m=='reverse_'+label:d=(-d[0],-d[1])
 sg=(1 if q[1]>250 else -1) if label=='А' else (-1 if q[0]>478 else 1)
 draw_tick(s,q,(sg*u[0],sg*u[1]),5,m,first=(label=='А' and q[1]>250),width=.8,first_vector=(-u[0],-u[1]))
 s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(q[0]-20*d[0]+4*u[0],q[1]-20*d[1]+4*u[1]+2,label,7)
def arc_axis(s,c,r,a,b,m=None):
 from centerlines import center_segments
 L=r*math.radians(b-a)
 if m=='solid_arc':s.arc(*c,r,a,b-a,.30);return
 for p,q in center_segments((0,0),(L,0)):
  s.arc(*c,r,a+math.degrees(p[0]/r),math.degrees((q[0]-p[0])/r),.30)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,g,a,b=views(solid)
 outline(s,f,F);outline(s,t,T);outline(s,g,G);cut(s,a,A,m,'A');cut(s,b,B,m,'B')
 s.text(480,108,'А-А',7);s.text(681,215,'Б-Б',7);s.text(460,325,'Г',7)
 s.hd(75,275,155,135,135,'100' if m!='length_text' else '101')
 s.hd(75,163,78,99,99,'44' if m!='flat_text' else '45')
 s.vd(55,99,135,75,75,'18' if m!='low_text' else '19')
 s.vd(300,43,99,275,163,'28' if m!='rise_text' else '29')
 s.vd(55,190,310,75,75,'60' if m!='width_text' else '61')
 # First curved centre path and true opening transition.
 s.center((70,280),(105,280),anchors=[(75,280),(105,280)])
 arc_axis(s,T((15,30)),30,-90,0,m)
 if m!='missing_centres':
  c=T((15,30));s.center((c[0]-7,c[1]),(c[0]+7,c[1]),anchors=[c]);s.center((c[0],c[1]-7),(c[0],c[1]+7),anchors=[c])
 s.leader(T((15+19/math.sqrt(2),30-19/math.sqrt(2))),(167,285),(202,285),'P1' if m!='swap_labels' else 'P2')
 for q in [T((8,-8)),T((8,68))]:mark(s,q,(-1,0),(0,1),'А',m)
 # A actual circular normal section radius measured at bottom cut.
 s.leader((450-8/math.sqrt(2),154+8/math.sqrt(2)),(470,134),(501,134),'R4' if m!='R1_text' else 'R5')
 # Normal auxiliary view G of the slope. Arrow actual normal to face in the front projection.
 p=F((80,36));d=(1/math.sqrt(5),2/math.sqrt(5));tip=(p[0]-14*d[0],p[1]-14*d[1]);tail=(tip[0]-13*d[0],tip[1]-13*d[1]);s.line(tail,tip,.30);big(s,tip,d if m!='reverse_G' else (-d[0],-d[1]));s.text(tail[0]-6,tail[1]-3,'Г',7)
 o,u,v,n=frame();cu=o.dot(u)+25;ctr=G((cu,35));arc_axis(s,ctr,24,180,270,m)
 if m!='missing_centres':
  s.center((ctr[0]-7,ctr[1]),(ctr[0]+7,ctr[1]),anchors=[ctr]);s.center((ctr[0],ctr[1]-7),(ctr[0],ctr[1]+7),anchors=[ctr])
 # Actual coordinate origin of inclined face is left/top edge; P2 leader to an actual edge.
 q=G((cu-15/math.sqrt(2),35-15/math.sqrt(2)));s.leader(q,(529,435),(566,435),'P2' if m!='swap_labels' else 'P1')
 p2=G((cu-12/math.sqrt(2),35-12/math.sqrt(2)));r=(-1/math.sqrt(2),1/math.sqrt(2));dr=(1/math.sqrt(2),1/math.sqrt(2))
 for sg in (-1,1):
  q=(p2[0]+sg*110*r[0],p2[1]+sg*110*r[1]);mark(s,q,dr,r,'Б',m)
 # B actual normal section radius from genuine circular bottom, separate address.
 p=V(*b['origin']);rr=V(*b['xdir']);c=B((p.dot(rr),p.dot(n)));q=(c[0]-6/math.sqrt(2),c[1]+6/math.sqrt(2));el=(c[0]+30,c[1]-30);s.leader(q,el,(el[0]+34,el[1]),'R3' if m!='R2_text' else 'R4')
 # Nominal path coordinates, arc lengths not redundantly dimensioned.
 xs=[60,102,150,198,246,294];ys=[374,390,406,422]
 for yy in ys:s.line((xs[0],yy),(xs[-1],yy),.60 if yy in(ys[0],ys[-1]) else .30)
 for xx in xs:s.line((xx,ys[0]),(xx,ys[-1]),.60 if xx in(xs[0],xs[-1]) else .30)
 rows=[['Дорожка','X или U','Y или V','R оси','Углы'],['P1','15','30','15','-90°...0°'],['P2','25','35','12','180°...270°']]
 if m=='wrong_table':rows[2][3]='13'
 if m=='swap_table':rows[1],rows[2]=rows[2],rows[1]
 for ii,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((xs[j]+xs[j+1])/2,ys[ii]+10,tx,3.5)
 s.text(60,364,'Координаты центров и радиусы осей, мм',3.5,False)
 notes=['1. P1: X вправо, Y вверх на виде сверху;','   начало — левый нижний угол вида.','2. P2: U вправо, V вверх на виде Г;','   начало — нижний левый угол наклонной грани.','3. Углы от +X или +U против часовой стрелки.','4. P1: от X=0 до X=15 мм по касательной','   к дуге; конец при 0° глухой.','5. P2: оба конца глухие, плоские.','6. Материал, Ra, допуски и технология не заданы.','7. Учебный лист. Не для производства.']
 if m=='wrong_end_note':notes[7]='5. P2: оба конца открытые.'
 for i,tx in enumerate(notes):s.text(652,435+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0315.step',ROOT/'SPURV-0315.pdf')
