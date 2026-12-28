import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (120+2.5*p[0],88-2.5*p[1])
def top(p):return (120+2.5*p[0],236-2.5*p[1])
def A(p):return (432+2.5*p[0],108-2.5*p[1])
def B(p):return (435+2.5*p[0],215-2.5*p[1])
def C(p):return (395+5*(p[0]-12),295-5*(p[1]-10))
def D(p):return (515+5*(p[0]-46),291-5*(p[1]-8))
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
 for row in g['smooth']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.22)
def cut(s,g,fn):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  pts=[fn(p) for p in row];path.moveTo(*s.p(*pts[0]));[path.lineTo(*s.p(*p)) for p in pts[1:]];path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 dx,dy=direction;s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.65);s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx+5*dy,y-12*dy-3*dx,t,7)
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0111','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def fillet_point(center,tangent):
 # Arc midpoint of actual prescribed fillet, from tangent to circle and straight side.
 x,y=center;R=28;d=math.hypot(x,y);p=(R*x/d-x,R*y/d-y);q=(tangent[0]-x,tangent[1]-y);m=(p[0]+q[0],p[1]+q[1]);n=math.hypot(*m);r=math.hypot(*q);return (x+r*m[0]/n,y+r*m[1]/n)
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0111 - Фланец монтажный');solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A)
 if mutation!='false_section':cut(s,b,B)
 else:cut(s,a,B)
 s.text(445,40,'А-А',7);s.text(440,161,'Б-Б',5 if mutation=='small_section' else 7);s.text(395,254,'В',7);s.text(415,254,'(5:1)',3.5);s.text(515,246,'Г',7);s.text(535,246,'(5:1)',3.5)
 # Main front and plan. Thickness plus all outer radii and ear orientation coordinates.
 s.vd(35,58,88,50,50,'12±0,1' if mutation!='thickness' else '13±0,1');u=math.sqrt(2)
 s.center((44,236),(263,236),anchors=[(120,236),(235,236)]);s.center((120,102),(120,313),anchors=[(120,236)])
 for c,r in [(top((46,0)),15),(top((-10,43)),12.5)]:
  if c!=top((46,0)):s.center((c[0]-r-5,c[1]),(c[0]+r+5,c[1]),anchors=[c])
  s.center((c[0],c[1]-r-5),(c[0],c[1]+r+5),anchors=[c])
 s.leader(top((46, -6)),(251,261),(274,261),'1' if mutation!='swap_holes' else '2');s.leader(top((-10-5/u,43+5/u)),(66,122),(44,122),'2' if mutation!='swap_holes' else '1')
 s.leader(top((-28/u,-28/u)),(46,318),(71,318),'R28±0,1' if mutation!='disc_radius' else 'R29±0,1')
 s.leader(top((46+9/u,9/u)),(272,199),(302,199),'R9±0,1' if mutation!='ear1_radius' else 'R10±0,1');s.leader(top((-10+8/u,43+8/u)),(148,116),(181,116),'R8±0,1' if mutation!='ear2_radius' else 'R9±0,1')
 c1=(math.sqrt(31**2-12**2),12);pt1=fillet_point(c1,(c1[0],9));c2=(-20.5,math.sqrt(30.5**2-20.5**2));pt2=fillet_point(c2,(-18,c2[1]));s.leader(top(pt1),(215,185),(249,185),'2×R3±0,1' if mutation!='ear1_root' else '2×R4±0,1');s.leader(top(pt2),(58,158),(29,158),'2×R2,5±0,1' if mutation!='ear2_root' else '2×R3,5±0,1')
 for xx in (31,273):mark(s,xx,236,'А',(0,-1) if mutation!='reverse' else (0,1))
 for yy in (98,316):mark(s,95,yy,'Б',(-1,0))
 # True full section A through central fit and the counterbore of ear 1.
 s.center((432,72),(432,114));s.center((547,72),(547,114));s.leader(A((-12,6)),(387,118),(350,118),'⌀24H7' if mutation!='center_fit' else '⌀24H8')
 # Source detail for the actual central chamfer and counterbore.
 s.circle(*A((12,10)),17.5,.22);s.leader(A((12+7/u,10+7/u)),(475,50),(489,50),'В',7,arrow=False)
 s.circle(*A((46,8)),21.25,.22);s.leader(A((46-8.5/u,8+8.5/u)),(520,50),(505,50),'Г',7,arrow=False)
 # True section B displaced X=-10, crosses second ear and chord of the centre bore.
 s.center((542.5,179),(542.5,221));s.leader(B((47.5,6)),(555,228),(584,228),'⌀9±0,1' if mutation!='ear2_dia' else '⌀10±0,1');s.leader(B((47.75,11.75)),(538,174),(583,174),'0,5±0,1×45°' if mutation!='ear2_chamfer' else '0,7±0,1×45°')
 # Two actual, enlarged clipped details. C=centre chamfer, D=counterbore depth/diameters.
 for fn,cx,cy,r in [(C,395,295,35),(D,515,291,42.5)]:
  s.c.saveState();path=s.c.beginPath();path.circle(*s.p(cx,cy),r*U);s.c.clipPath(path,stroke=0,fill=0);cut(s,a,fn if mutation!='detail_scale' or cx==395 else lambda p:(515+5.5*(p[0]-46),291-5.5*(p[1]-8)));s.c.restoreState();s.circle(cx,cy,r,.22)
 s.leader(C((12.5,11.5)),(430,270),(463,270),'2×1±0,1×45°' if mutation!='center_chamfer' else '2×1,2±0,1×45°');s.leader(C((12,8)),(354,321),(326,321),'',arrow=True);s.rough(326,321,'1,6' if mutation!='center_ra' else '3,2')
 s.center((515,253),(515,329));s.leader(D((52,10)),(565,272),(585,272),'⌀12±0,1' if mutation!='ear1_counter' else '⌀13±0,1');s.leader(D((49.5,4)),(565,320),(585,320),'⌀7±0,1' if mutation!='ear1_dia' else '⌀8±0,1');s.vd(467,271,291,485,485,'4±0,1' if mutation!='counter_depth' else '5±0,1')
 # Distinct centres in the top plane, shared by holes and ear end radii; ear axes defined explicitly.
 cols=[26,65,123,181,306];ys=[346,356,366,376]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Отв.','X±0,1','Y±0,1','Размеры'),('1','46' if mutation!='ear1_address' else '47','0','см. Г'),('2','-10','43' if mutation!='ear2_address' else '44','см. Б-Б')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
 s.text(28,388,'X вправо, Y вверх от оси центрального отверстия.',3.1,False)
 s.text(405,340,'1. Центры концов ушей совпадают с осями отв. 1 и 2.',3.0,False)
 s.text(405,346,'2. Ось уха 1 вдоль X, ось уха 2 вдоль Y.',3.0,False)
 s.text(405,352,'3. Ra 3,2 — отверстия 1 и 2. Заусенцы удалить.',3.0,False)
 s.text(405,358,'4. Неуказанные ±0,2 мм, углы ±1°. Не для производства.',3.0,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2,5:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0111.step',ROOT/'SPURV-0111.pdf')
