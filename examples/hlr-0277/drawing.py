from geometry import ROOT,views,SCRIPTS,closed_loops,rprof
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
def T(p):return (110+2*p[0],340-2*p[1])
def F(p):return (110+2*p[0],117-2*p[1])
def A(p):return (110+2*p[0],460-2*p[1])
def B(p):return (515+2*p[0],360-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,mut=None):
 path=s.c.beginPath()
 for line in closed_loops(g['section']):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if mut!='no_hatch':
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,3):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 outline(s,g['full'],fn)
def mark(s,tip,d,label):
 x,y=tip;u,v=d;s.line((x-v*3,y+u*3),(x+v*3,y-u*3),.8)
 p=(x-u*10,y-v*10);s.line(p,tip,s.thin);s.arrow(*tip,u,v);s.text(p[0]-u*8,p[1]-v*8+1,label,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0277 — Панель рельефная')
 body=cq.importers.importStep(str(step)).val() if body is None else body;g,a,b,f=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,g,T)
 # ГОСТ 2.305: actual tangent transition projections are conditionally shown as thin lines.
 for ln in g['smooth']:
  d=[math.hypot(max(80-q[0],0,q[0]-110),q[1]-55) for q in ln]
  if all(abs(z-8)<.001 for z in d) or all(abs(z-16)<.001 for z in d):
   if mut!='no_transition':
    for u,v in zip(ln,ln[1:]):s.line(T(u),T(v),s.thin)
 section(s,a,A,mut);section(s,b,B,mut)
 s.text(260,388,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(605,310,'Б–Б',7)
 # Overall dimensions from actual top boundaries.
 s.hd(110,410,364,340,340,'150±0,2' if mut!='wrong_length' else '151±0,2')
 s.vd(78,160,340,110,110,'90±0,2')
 # Section markers outside part, direction labels physically refer to true planes.
 for x in (100,420):mark(s,(x,294),(0,-1),'А')
 for y in (150,350):mark(s,(300,y),(-1,0),'Б')
 # Actual opening address from left/bottom panel edges. Two open side reliefs are 1 mm each.
 s.leader(T((46,30)),(225,261),(242,261),'Я' if mut!='swap_address' else 'В')
 s.leader(T((126,55)),(405,210),(422,210),'В' if mut!='swap_address' else 'Я')
 # The two center marks refer to the end toroidal axis intersections.
 for xx in (80,110):
  x,y=T((xx,55));s.center((x-8,y),(x+8,y),anchors=[(x,y)]);s.center((x,y-8),(x,y+8),anchors=[(x,y)])
 # Straight length parallel to the actual tangent and a true angular dimension.
 angle=math.radians(30);c=(20,6);p=(23,6-6*math.cos(angle));q=(p[0]+16*math.cos(angle),p[1]+16*math.sin(angle))
 P,Q=A(p),A(q);u=(math.cos(angle),-math.sin(angle));n=(-math.sin(angle),-math.cos(angle))
 D=lambda z,k:(z[0]+k*n[0],z[1]+k*n[1])
 dp,dq=D(P,15),D(Q,15)
 for z,d in ((P,dp),(Q,dq)):s.line(z,D(d,2),s.thin)
 s.line(dp,dq,s.thin);s.arrow(*dp,-u[0],-u[1]);s.arrow(*dq,*u)
 mid=((dp[0]+dq[0])/2,(dp[1]+dq[1])/2);mid=D(mid,1.8)
 s.c.saveState();s.c.translate(*s.p(*mid));s.c.rotate(30);s.c.setFont('Drawing',3.5*U/__import__('sheet_style').CAP);s.c.drawCentredString(0,0,'16±0,1');s.c.restoreState()
 # Angular apex from intersection of straight upper face and top base plane.
 apex=A((p[0]-p[1]/math.tan(angle),0));rad=44
 e0=(apex[0]+rad,apex[1]);e1=(apex[0]+rad*math.cos(angle),apex[1]-rad*math.sin(angle))
 
 s.line(Q,(e1[0]+3*math.cos(angle),e1[1]-3*math.sin(angle)),s.thin)
 s.arc(*apex,rad,0,30,s.thin);s.arrow(*e0,0,1);s.arrow(*e1,-math.sin(angle),-math.cos(angle))
 s.text(apex[0]+rad+16,apex[1]-15,'30°±1°')
 # Radial arrow, tied to actual upper bend circle radius.
 tip=A((20+6*math.sin(angle/2),6-6*math.cos(angle/2)));ctr=A(c)
 v=((tip[0]-ctr[0])/12,(tip[1]-ctr[1])/12);bend=(tip[0]-24*v[0],tip[1]-24*v[1]);s.leader(tip,bend,(bend[0]-42,bend[1]),'R6±0,1')
 # Dimension normal gauge on undisturbed planar area, short arrows outside.
 x=88;ya,yb=460,463;s.line((110,ya),(x-2,ya),s.thin);s.line((110,yb),(x-2,yb),s.thin)
 s.line((x,ya-8),(x,yb+8),s.thin);s.arrow(x,ya,0,1);s.arrow(x,yb,0,-1);s.line((x,yb+8),(52,yb+8),s.thin);s.text(70,yb+6.4,'1,5±0,1')
 # Closed relief physical section at middle of two end centers.
 e,top,bot=rprof();k1=top[0][1];k2=top[1][1]
 tip=B((55+k1[0],k1[1]));ctr=B((63,1));v=((tip[0]-ctr[0])/10,(tip[1]-ctr[1])/10);bend=(tip[0]-32*v[0],tip[1]-32*v[1]);s.leader(tip,bend,(bend[0]+42,bend[1]),'R5±0,1')
 tip=B((55+k2[0],k2[1]));ctr=B((71,-5));v=((tip[0]-ctr[0])/10,(tip[1]-ctr[1])/10);bend=(tip[0]-30*v[0],tip[1]-30*v[1]);s.leader(tip,bend,(bend[0]+42,bend[1]),'R5±0,1' if mut!='wrong_radius' else 'R6±0,1')
 # Actual depth direction measured between planar top and floor, with outward arrows.
 x=742;ya,yb=360,368
 s.line((B((90,0))[0],ya),(x+2,ya),s.thin);s.line((B((63,-4))[0],yb),(x+2,yb),s.thin)
 s.line((x,ya-7),(x,yb+12),s.thin);s.arrow(x,ya,0,1);s.arrow(x,yb,0,-1);s.line((x,yb+12),(780,yb+12),s.thin);s.text(761,yb+10.4,'4±0,1')
 rough(s,B((55,-4)),(597,337),'3,2' if mut!='wrong_ra' else '1,6')
 # Grounded coordinates of features; not a standard hole table.
 s.text(660,65,'Координаты от левого и нижнего краёв',5)
 lines=[('Я. Окно: X=20±0,1; Y=14±0,1.'),('Длина 26±0,1; ширина 18±0,1.'),('Язычок: X корня=20±0,1; Y=15±0,1.'),('Ширина 16±0,1; закреплён только корень.'),('L — прямой участок по верхней стороне.'),('В. Центры концов: X=80±0,1; 110±0,1.'),('Общая координата Y=55±0,1.'),('R8±0,1 — радиусы концов плоского дна.'),('Рельеф замкнут, плоское дно без отверстий.')]
 if mut=='wrong_coordinate':lines[5]='В. Центры концов: X=80±0,1; 111±0,1.'
 for i,q in enumerate(lines):s.text(505,80+10*i,q,3.8,False)
 notes=['1. Толщина указана по нормали.', '2. Переходы рельефа касательны;', '    одинаковый профиль по периметру.', '3. Ra 3,2 — плоское дно рельефа.', '4. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(652,478+9*i,q,3.5,False)
 general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0277',name='Панель рельефная',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0277.step',ROOT/'SPURV-0277.pdf')
