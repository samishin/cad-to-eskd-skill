import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (145+2*p[0],125-2*p[1])
def top(p):return (145+2*p[0],240-2*p[1])
def A(p):return (435+2*p[0],125-2*p[1])
def B(p):return (435+2*p[0],232-2*p[1])
def C(p):return (431+4*(p[0]+13),293-4*(p[1]-23))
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
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0102','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0102 - Фланец переходной');solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A)
 if mutation!='false_section':cut(s,b,B)
 else:cut(s,a,B)
 s.text(435,22,'А-А',7);s.text(435,158,'Б-Б',5 if mutation=='small_section' else 7);s.text(431,242,'В',7);s.text(450,242,'(4:1)',3.5)
 # Main front and plan. Diameters/position tied to actual cylinder/plane.
 s.vd(35,93,125,49,49,'16±0,1');s.vd(255,65,125,145,229,'30±0,1' if mutation!='height' else '31±0,1')
 s.leader(front((0,30)),(178,49),(205,49),'⌀26±0,1' if mutation!='boss_dia' else '⌀27±0,1')
 s.center((145,57),(145,131));s.center((119,57),(119,131))
 # Centre of base and actual bore centres; mark two parallel real secant planes.
 s.center((43,240),(235,240),anchors=[(145,240),(119,240)]);s.center((145,138),(145,344),anchors=[(145,240)])
 for c,r in [(top((-13,0)),18),(top((20,8)),10)]:
  if c!=top((-13,0)):s.center((c[0]-r-5,c[1]),(c[0]+r+5,c[1]),anchors=[c])
  s.center((c[0],c[1]-r-5),(c[0],c[1]+r+5),anchors=[c])
 # Use opening addresses on top face; table coordinates referred to base axis.
 u=math.sqrt(2);s.leader(top((-13-9/u,9/u)),(92,197),(69,197),'1' if mutation!='swapped' else '2');s.leader(top((20+5/u,8+5/u)),(211,199),(235,199),'2' if mutation!='swapped' else '1')
 for xx in (33,254):mark(s,xx,240,'А',(0,-1) if mutation!='reverse' else (0,1));mark(s,xx,224,'Б',(0,-1))
 s.leader(top((-48/u,-48/u)),(65,345),(91,345),'⌀96±0,2');s.hd(145,229,351,336,286.5,'42±0,1' if mutation!='flat_position' else '43±0,1')
 # Ring diameter and inner diameter in genuine axial section; base datum ring roughness.
 s.hd(355,515,37,83,83,'⌀80',dev=('+0,01','-0,03') if mutation!='wrong_tolerance' else ('+0,01','-0,3'));s.hd(371,499,52,83,83,'⌀64±0,1')
 s.vd(548,83,93,515,531,'5±0,1');s.center((435,56),(435,131));s.center((409,57),(409,131))
 s.leader(A((40,18.5)),(536,69),(564,69),'',arrow=True);s.rough(536,69,'1,6' if mutation!='ring_ra' else '3,2')
 # True full section B-B, displaced y=8; second hole now cut through its axis.
 s.center((475,191),(475,238));s.leader(B((25,8)),(523,242),(557,242),'⌀10±0,1' if mutation!='bore2_dia' else '⌀11±0,1')
 # Mark source region and a genuine clipped enlarged view of the same A-A cut, not a redrawn section.
 s.circle(*A((-13,23)),24,.22);s.leader(A((-13+12/u,23+12/u)),(441,62),(460,62),'В',7,arrow=False)
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(431,293),48*U);s.c.clipPath(path,stroke=0,fill=0);cut(s,a,C if mutation!='overscale' else lambda p:(431+4.4*(p[0]+13),293-4.4*(p[1]-23)));s.c.restoreState();s.circle(431,293,48,.22)
 s.center((431,251),(431,336))
 # The diameter values apply to the circular cylindrical walls, and depth to the real step.
 s.leader(C((-4,26)),(498,266),(547,266),'⌀18±0,1' if mutation!='bore1_counter' else '⌀19±0,1')
 s.leader(C((-7,16)),(498,324),(547,324),'⌀12H7' if mutation!='bore1_fit' else '⌀12H8')
 s.vd(451,265,297,467,467,'8±0,1' if mutation!='counter_depth' else '9±0,1')
 s.leader(C((-19,17)),(369,325),(338,325),'',arrow=True);s.rough(338,325,'1,6')
 # Table coordinates, in the unrotated top view.
 cols=[26,65,116,166,305];ys=[364,374,384,394]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Отв.','X±0,1','Y±0,1','Размеры'),('1','-13' if mutation!='boss_address' else '-12','0','см. В'),('2','20','8' if mutation!='second_address' else '9','см. Б-Б')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
 s.text(28,405,'X вправо, Y вверх от оси наружного кольца (вид сверху).',3.1,False)
 s.text(405,346,'1. Оси выступа и отверстия 1 совпадают.',3.1,False)
 s.text(405,352,'2. Неуказанные ±0,2 мм. Заусенцы удалить.',3.1,False)
 s.text(405,358,'3. Учебная геометрия. Не для производства.',3.1,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0102.step',ROOT/'SPURV-0102.pdf')
