from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import center_segments
F=lambda q:(80+2*q[0],160-2*q[1]);T=lambda q:(80+2*q[0],320-2*q[1]);G=lambda q:(390+2*q[0],160-2*q[1])
A=lambda q:(510+5*q[0],245-5*q[1]);B=lambda q:(510+2*q[0],350-2*(q[1]+23.52885682970026));C=lambda q:(510+2*q[0],500-2*(q[1]+52.810889132455344))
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
  x,y=(c[0]+18*sg*e[0],c[1]+18*sg*e[1])
  s.line((x-5*e[0],y-5*e[1]),(x+5*e[0],y+5*e[1]),.8)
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
def cutmark(s,point,theta,label,m=None):
 a=math.radians(theta);u=(-math.sin(a),-math.cos(a));d=(-math.cos(a),math.sin(a))
 if m=='reverse_'+label:d=(-d[0],-d[1])
 for sign in (-1,1):
  q=(point[0]+sign*13*u[0],point[1]+sign*13*u[1]);draw_tick(s,q,(sign*u[0],sign*u[1]),5,m,first=(theta==0 and sign==-1),width=.8,first_vector=(-u[0],-u[1]));s.line((q[0]-13*d[0],q[1]-13*d[1]),q,.30);bigarrow(s,*q,*d)
  s.text(q[0]+4,q[1]+12,label,7) if label=='Б' and sign==-1 else s.text(q[0]-20*d[0]+sign*3*u[0],q[1]-20*d[1]+sign*3*u[1]+2,label,7)
def sectionfull(s,g,fn,m,label):
 if m!='section_only_'+label:outline(s,g['full'],fn)
 section(s,g,fn,m!='missing_hatch_'+label)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,g,a,b,c=views(solid)
 outline(s,f,F);outline(s,t,T);outline(s,g,G)
 sectionfull(s,a,A,m,'A');sectionfull(s,b,B,m,'B');sectionfull(s,c,C,m,'C')
 s.text(510,208,'А-А (5:1)',7);s.text(510,280,'Б-Б',7);s.text(510,380,'В-В',7);s.text(470,80,'Г',7)
 # Actual centre line of the constant-thickness strip in formed state; no developed flat pattern.
 p2,t2,n2=frame(60);end=p2+t2*26;q2=F((p2.x,p2.z));qe=F((end.x,end.z))
 s.center(F((-2,0)),F((35,0)),anchors=[]);arc_axis(s,F((35,45)),90,-90,-30,m);s.center(q2,F((end.x+1.5,end.z+1.5*math.sqrt(3))),anchors=[])
 s.hd(80,150,205,160,160,'35' if m!='wrong_length1' else '36');aligned(s,q2,qe,30,'26' if m!='wrong_length2' else '27')
 angle(s,F((35,45)),-90,-30,58,'60°' if m!='wrong_angle' else '58°',-62,53)
 tip=pol(F((35,45)),90,-48);el=pol(F((35,45)),125,-48);s.leader(tip,el,(290,el[1]),'R45' if m!='wrong_radius' else 'R46')
 # Normal thickness and original width from actual section A. B independently depicts step, C disconnected slot as full cut.
 s.hd(435,585,267,245,245,'30' if m!='wrong_width' else '31');s.vd(602,236.25,253.75,585,585,'3,5' if m!='wrong_thickness' else '3,8')
 # S1 in true top view, open rounded end. Dimensions from entrance and side edges.
 s.hd(80,104,371,338,330,'12' if m!='wrong_S1_depth' else '13')
 s.vd(45,322,338,80,80,'8' if m!='wrong_S1_width' else '9');s.vd(45,338,350,80,80,'6')
 tip=T((8+4/math.sqrt(2),-5+4/math.sqrt(2)));s.leader(tip,(120,306),(145,306),'R4' if m!='wrong_root' else 'R5')
 s.text(92,382,'Паз S1',3.5);s.text(80,404,'Плоскости разрезов:',3.5,False);s.text(80,414,'А-А — 20 мм от начала прямого участка 1.',3.5,False);s.text(80,424,'Б-Б — 30° от начала дуги.',3.5,False);s.text(80,434,'В-В — 22 мм от начала прямого участка 2.',3.5,False)
 # Step in positive-width edge; angular stations separately fixed by authority text, not fictitious flat dimensions.
 step_x=35+45*math.sin(math.radians(31));s.vd(226,290,300,225,T((step_x,10))[0],'5' if m!='wrong_step' else '6')
 s.leader(T((step_x,10)),(220,273),(255,273),'W1')
 # True auxiliary view G is normal to last straight surface; depth measured along actual tangent, not shortened top projection.
 L=p2.dot(t2)+26;xe=G((L,0))[0];xs=G((L-9,0))[0]
 s.hd(xs,xe,205,148,154,'9' if m!='wrong_S2_depth' else '10');s.vd(575,142,154,xe,xe,'6' if m!='wrong_S2_width' else '7');s.vd(575,130,142,xe,xe,'6')
 s.text((xs+xe)/2,218,'Паз S2',3.5)
 # True secant planes and view direction from side, no arbitrary fake cut plane.
 cutmark(s,F((20,0)),0,'А',m)
 pp,tt,nn=frame(30);cutmark(s,F((pp.x,pp.z)),30,'Б',m)
 pc=p2+t2*22;cutmark(s,F((pc.x,pc.z)),60,'В',m)
 pv=p2+t2*9;point=F((pv.x,pv.z));d=(math.sin(math.radians(60)),math.cos(math.radians(60)));tip=(point[0]-22*d[0],point[1]-22*d[1]);tail=(tip[0]-13*d[0],tip[1]-13*d[1]);s.line(tail,tip,.30);bigarrow(s,*tip,*d);s.text(tail[0]-7,tail[1]-3,'Г',7)
 notes=['1. Размеры заданы для сформированного состояния.','2. R45 и длины прямых участков — по середине','   толщины; переходы касательные.','3. W1: уступ верхней кромки вида сверху (+Y),','   от 22° до 40° от начала дуги.','4. S1 — открытый паз с круглым дном;','   S2 — открытый прямоугольный паз.','5. Материал, Ra, допуски и технология не заданы.','6. Назначение, упругость и развёртка не заданы.','7. Учебный лист. Не для производства.']
 if m=='wrong_step_angle':notes[4]='   от 23° до 40° от начала дуги.'
 for i,tx in enumerate(notes):s.text(652,435+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0308.step',ROOT/'SPURV-0308.pdf')
