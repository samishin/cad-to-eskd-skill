"""One-sheet A2 projected from the actual STEP, three full orthogonal cuts."""
import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (53+2*p[0],135-2*p[1])
def top(p):return (53+2*p[0],330-2*p[1])
def A(p):return (335+2*p[0],135-2*p[1])
def B(p):return (335+2*p[0],243-2*p[1])
def C(p):return (335+2*p[0],333-2*p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,only=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  pts=[fn(p) for p in row];path.moveTo(*s.p(*pts[0]))
  for p in pts[1:]:path.lineTo(*s.p(*p))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 if only:
  for row in loops:
   for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction,shift=0):
 dx,dy=direction;s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.65);s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx+5*dy+shift,y-12*dy-3*dx,t,7)
def vshort(s,x,a,b,xa,xb,t):
 for y,q in [(a,xa),(b,xb)]:s.line((q,y),(x+(-2 if x<q else 2),y),.22)
 s.line((x,a-6),(x,b+6),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.dtext(x-1.6,a-8,t,True)
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0088','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0088 - Корпус направляющей');solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A,mutation=='removed_A');cut(s,b,B,mutation=='removed_B');cut(s,c,C,mutation=='removed_C')
 s.text(445,52,'А-А',7);s.text(403,165,'Б-Б',7);s.text(403,258,'В-В' if mutation!='caption' else 'Г-Г',5 if mutation=='small_section_letters' else 7)
 X=lambda x:53+2*x;Z=lambda z:135-2*z;T=lambda y:330-2*y;AX=lambda x:335+2*x;Y=lambda y:335+2*y;BZ=lambda z:243-2*z;CZ=lambda z:333-2*z
 # Front view: unique visible openings and their addresses in table.
 s.hd(X(0),X(110),44,Z(34),Z(34),'110±0,2');s.vd(33,Z(34),Z(0),X(0),X(0),'34±0,2')
 for x,z,dia in [(55,19,6),(95,13,9)]:
  cx,cy=front((x,z));s.center((cx-dia-5,cy),(cx+dia+5,cy),anchors=[(cx,cy)]);s.center((cx,cy-dia-5),(cx,cy+dia+5),anchors=[(cx,cy)])
 u=math.sqrt(2)
 s.leader(front((55+3/u,19+3/u)),(178,81),(193,81),'1' if mutation!='swapped_addresses' else '2')
 s.leader(front((95+4.5/u,13+4.5/u)),(257,89),(271,89),'2' if mutation!='swapped_addresses' else '1')
 # Plan: all four independent step widths/offsets and stopped groove length and width.
 s.vd(30,T(68),T(0),X(0),X(0),'68±0,2')
 for y0,y1,val in [(58,50,'8±0,1'),(50,18,'32±0,1'),(18,10,'8±0,1'),(10,0,'10±0,1')]:
  s.vd(42,T(y0),T(y1),X(0),X(0),val)
 s.hd(X(0),X(20),349,T(0),T(34),'20±0,1');s.hd(X(20),X(90),349,T(34),T(34),'70±0,1' if mutation!='groove_len' else '71±0,1')
 s.vd(286,T(34),T(0),X(90),X(110),'34±0,1')
 s.center((X(20)-6,T(34)),(X(90)+6,T(34)))
 s.vd(157,T(39),T(29),X(52),X(52),'10±0,1')
 s.leader(top((85+5/u,34+5/u)),(247,240),(270,240),'2×R5*')
 # Cut marks actual top view, plane A at y34; B at x55 and V at x95.
 for xx in (48,278):mark(s,xx,T(34),'А',(0,1) if mutation=='reverse_A' else (0,-1),shift=9 if xx==278 else 5)
 for x,tit in ((55,'Б'),(95,'В')):
  for yy in (184,336):mark(s,X(x),yy,tit,(-1,0))
 # A-A through the centre of the closed-ended groove; actual far contours retained.
 s.vd(566,Z(22),Z(16),AX(90),AX(90),'6±0,1' if mutation!='groove_depth' else '5±0,1')
 s.leader(A((36,16)),(435,83),(462,83),'',arrow=True);s.rough(435,83,'3,2' if mutation!='groove_ra' else '1,6')
 s.leader(A((7,22)),(327,73),(300,73),'',arrow=True);s.rough(300,73,'1,6')
 # Base plane datum; parallelism of actual guide floor relative to it.
 s.poly([(517,135),(515.3,138.1),(518.7,138.1)] if mutation=='old_datum_orientation' else [(517,138.1),(515.3,135),(518.7,135)],fill=1);s.line((517,138.1),(517,144),.22);s.rect(513,144,521,151,.24);s.text(517,149.5,'А',3.5)
 s.rect(344,58,373,65,.24);s.line((351,58),(351,65));s.line((366,58),(366,65));s.line((346,63),(348,60),.24);s.line((348.5,63),(350.5,60),.24);s.text(358.5,63.35,'0,05',3.3);s.text(369.5,63.35,'А',3.3)
 s.line((358.5,65),(358,79),.22);s.line((358,79),(355,91),.22);q=(-3,12);m=math.hypot(*q);s.arrow(355,91,q[0]/m,q[1]/m)
 # B-B actual axis of bore 1; the cylindrical passage opens into the groove.
 s.center((Y(0)-7,BZ(19)),(Y(29)+6,BZ(19)))
 vshort(s,363,BZ(34),BZ(29),Y(10),Y(10),'5±0,1')
 s.vd(385,BZ(34),BZ(22),Y(18),Y(18),'12±0,1')
 vshort(s,443,BZ(34),BZ(26),Y(58),Y(58),'8±0,1' if mutation!='step_depth' else '9±0,1')
 s.leader(B((9,21.5)),(310,181),(284,181),'⌀5±0,1' if mutation!='comm_dia' else '⌀6±0,1')
 s.leader(B((.25,21.75)),(317,226),(283,226),'0,5±0,1×45°')
 # V-V shows the second axis, actual blind cylindrical wall and conical bottom.
 s.center((Y(0)-7,CZ(13)),(Y(20.40344)+6,CZ(13)))
 s.hd(Y(0),Y(18),346,CZ(9),CZ(9),'18±0,1' if mutation!='blind_depth' else '19±0,1')
 s.leader(C((8,17)),(311,283),(284,283),'⌀8±0,1')
 # All dimensions of both holes are uniquely referenced by table and diameters in their cuts.
 cols=[26,65,123,181,239,296];ys=[363,373,383,393]
 for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
 rows=[('Отв.','X±0,1','Z±0,1','Размеры','Окончание'),('1','55','19','см. Б-Б','В канавку'),('2','95','13' if mutation!='coord' else '14','см. В-В','Глухое' if mutation!='blind_as_open' else 'В канавку')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
 s.text(28,404,'X от левого торца, Z от нижней плоскости. Оси отверстий вдоль Y.',3.1,False)
 # TT located in available right strip; notes grounded in the authored task.
 s.text(480,174,'1. Отверстие 1 до выхода',3.2,False);s.text(480,181,'    в канавку (Б-Б).',3.2,False)
 s.text(480,190,'2. Отверстие 2: угол конуса',3.2,False);s.text(480,197,'    118°±1°. Глубина до конуса.',3.2,False)
 s.text(480,206,'3. Фаска 0,5×45° — на входах',3.2,False);s.text(480,213,'    отверстий 1 и 2.',3.2,False)
 s.text(480,222,'4. Ra 3,2: стенки и дно канавки,',3.2,False);s.text(480,229,'    стенки ступеней, полки 5 и 8,',3.2,False);s.text(480,236,'    отверстия 1 и 2.',3.2,False)
 s.text(480,245,'5. * Размеры для справок.',3.2,False)
 s.text(480,254,'6. Неуказанные отклонения:',3.2,False);s.text(480,261,'    линейных ±0,2 мм, углов ±1°.',3.2,False)
 s.text(480,270,'7. Заусенцы удалить.',3.2,False)
 s.text(480,279,'8. Учебное задание.',3.2,False);s.text(480,286,'    Не для производства.',3.2,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name='Корпус направляющей',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0088.step',ROOT/'SPURV-0088.pdf')
