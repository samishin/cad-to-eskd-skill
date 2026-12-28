from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import center_segments
F=lambda q:(85+2*q[0],105-2*q[1]);T=lambda q:(85+2*q[0],380-2*q[1])
A=lambda q:(410+2*q[0],150-2*q[1]);B=lambda q:(410+2*q[0],280-2*q[1]);C=lambda q:(410+2*q[0],410-2*q[1])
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
import json
R=json.loads((ROOT/'requirements.json').read_text())
def mark(s,center,axis,label,m=None):
 if axis=='x':
  for y in (168,392):
   x=center;draw_tick(s,(x,y),(0,-1 if y<280 else 1),5,m,first=(x,y)==(115,168),width=.8);s.line((x+12,y),(x,y),.30);bigarrow(s,x,y,-1,0);s.text(x+17,y+2,label,7)
 else:
  for x in (74,296):
   y=center;draw_tick(s,(x,y),(-1 if x<180 else 1,0),5,m,width=.8);s.line((x,y+12),(x,y),.30);bigarrow(s,x,y,0,-1);s.text(x-8 if x<100 else x+8,y+12,label,7)
def table(s,rows,x,y,w):
 for i in range(len(rows)+1):s.line((x,y+9*i),(x+w,y+9*i),.30)
 for xx in (x,x+32,x+w):s.line((xx,y),(xx,y+9*len(rows)),.30)
 for i,(l,r) in enumerate(rows):s.text(x+16,y+6+9*i,l,3.5);s.text(x+36,y+6+9*i,r,3.5,False)
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();top,front,a,b,c=views(solid)
 outline(s,top,T);outline(s,front,F)
 for g,fn,lab,yy in ((a,A,'А-А',70),(b,B,'Б-Б',200),(c,C,'В-В',330)):
  if m!='missing_rear' or lab!='Б-Б':outline(s,g['full'],fn)
  section(s,g,fn,m!='missing_hatch' or lab!='А-А');s.text(510,yy,lab,7)
 # Actual projection of groove centre in XY and local vertical plane YZ.
 s.center(T((0,22)),T((30,22)))
 arc_axis(s,T((30,42)),40,-90,0,m)
 s.center(T((50,42)),T((50,76)),anchors=[T((50,55)),T((50,65))])
 # B is through x=50: centre trajectory from the real straight segment to the cavity wall.
 s.center(B((42,25)),B((55,25)))
 arc_axis(s,B((55,5)),40,60,90,m)
 s.center(B((65,5+10*math.sqrt(3))),B((76,5+10*math.sqrt(3)-11/math.sqrt(3))))
 # Overall stock and entrance location, no duplicated dimensional requirement.
 s.hd(85,285,126,105,105,'100±0,2');s.vd(311,180,380,285,285,'100±0,2');s.vd(64,45,105,85,85,'30±0,1')
 s.hd(85,145,410,336,336,'30±0,1' if m!='wrong_length' else '31±0,1')
 s.vd(51,336,380,85,85,'22±0,1' if m!='wrong_location' else '23±0,1')
 s.vd(208,270,296,185,185,'13±0,1')
 # R1 arrow to projected actual axis, nominal arc 90° in authorial requirements.
 tip=pol(T((30,42)),40,-45);s.leader(tip,(210,361),(258,361),'R20±0,1' if m!='wrong_r1' else 'R21±0,1')
 # B true second arc, axis R20. Leaders approach from above centre, not fake contour.
 tip=pol(B((55,5)),40,75);s.leader(tip,(520+68/math.tan(math.radians(75)),202),(605,202),'R20±0,1' if m!='wrong_r2' else 'R21±0,1')
 # Centre height on A: centre at z25, dimension from base. Radius on actual bottom contour.
 s.vd(395,100,150,454,410,'25±0,1');s.center((454,100),(460,100),solid=True)
 s.leader(A((22,21)),(454,77),(490,77),'R4±0,05' if m!='wrong_bottom' else 'R5±0,05')
 # Stepped pocket bottoms in B, dimension height from base. Isolated pocket height in C.
 s.vd(622,264,280,582,610,'8±0,1');s.vd(636,256,280,590,610,'12±0,1')
 s.vd(624,374,410,590,610,'18±0,1' if m!='wrong_pocket' else '17±0,1')
 # True section locations; normal observer selected in geometry.
 mark(s,115,'x','А',m);mark(s,185,'x','Б',m);mark(s,252,'y','В',m)
 # Reference rows assign unambiguous bounded pocket locations on the same XY origin.
 rows=[('Область','Границы от левого и нижнего края, мм'),('П1','X=39–61; Y=76–86'),('П2','X=39–61; Y=86–94'),('П3','X=70–90; Y=55–75')]
 if m=='swap_pockets':rows[1],rows[3]=rows[3],rows[1]
 s.text(40,444,'Координаты выборок (вид сверху)',5,False);table(s,rows,40,451,305)
 s.text(40,495,'Отклонения границ X, Y: ±0,1 мм.',3.5,False)
 s.text(40,505,'П1 и П2 — смежные ступени общей полости.',3.5,False)
 s.text(40,515,'П3 — отдельная выборка, прохода к пазу нет.',3.5,False)
 # Identifiers on actual top openings with sufficient blank area.
 s.text(*T((50,81)),'П1',3.5);s.text(*T((50,90)),'П2',3.5);s.text(*T((80,65)),'П3',3.5)
 notes=['1. R20 — радиусы оси круглого дна.','2. Поворот 1 в XY на 90°±1°.','   Поворот 2 в YZ вниз на 30°±1°.','3. Участки оси касательны; после поворота 2','   прямой участок до полости П1.','4. R4 задан в нормальном сечении паза.','5. X вправо, Y вверх на виде сверху; Z от низа.','6. Ra, материал и технология не заданы.','7. Учебный лист. Не для производства.']
 if m=='wrong_angle':notes[2]='   Поворот 2 в YZ вниз на 35°±1°.'
 for i,tx in enumerate(notes):s.text(652,444+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation='СПУРВ.0294',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0294.step',ROOT/'SPURV-0294.pdf')
