import math
from geometry import ROOT,R,views,closed_loops,polar
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from centerlines import center_segments

def front(p):return (145+2*p[0],85-2*p[1])
def top(p):return (145+2*p[0],230-2*p[1])
def A(p):return (435+2*p[0],85-2*p[1])
def B(p):return (435+2*p[0],155-2*p[1])
def C(p):return (435+2*p[0],225-2*p[1])
def D(p):return (435+4*(p[0]+30),290-4*(p[1]-8))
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
def angular(s,center,r,start,end,label):
 cx,cy=center;a,b=map(math.radians,(start,end));direction=1 if end>start else -1;s.arc(cx,cy,r,-start,-(end-start),.22)
 for angle,sg in ((a,-direction),(b,direction)):
  p=(cx+r*math.cos(angle),cy+r*math.sin(angle));s.arrow(*p,-sg*math.sin(angle),sg*math.cos(angle))
 mid=(a+b)/2;s.text(cx+(r+8)*math.cos(mid),cy+(r+8)*math.sin(mid)+1.4,label,3.5)
def curved_center(s,r,start,span):
 rr=2*r;L=rr*math.radians(span)
 for a,b in center_segments((0,0),(L,0)):
  s.arc(145,230,rr,start+math.degrees(a[0]/rr),math.degrees((b[0]-a[0])/rr),.2)
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0123','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0123 - Плита поворотная');solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A);cut(s,b,B)
 if mutation!='false_section':cut(s,c,C)
 else:cut(s,a,C)
 s.text(445,48,'А-А',7);s.text(445,118,'Б-Б',5 if mutation=='small_section' else 7);s.text(445,188,'В-В',7);s.text(435,248,'Г',7);s.text(455,248,'(4:1)',3.5)
 # Main front and plan: thickness, outside parent diameter and local flat.
 s.vd(28,61,85,35,35,'12±0,1' if mutation!='thickness' else '13±0,1');s.center((145,56),(145,92))
 u=math.sqrt(2);s.leader(top((0,55)),(180,103),(215,103),'⌀110±0,2' if mutation!='outer_dia' else '⌀112±0,2');s.hd(145,241,349,340,283.7,'48±0,1' if mutation!='flat_position' else '49±0,1')
 s.center((29,230),(252,230),anchors=[(145,230)]);s.center((145,114),(145,346),anchors=[(145,230)])
 for j,(r,start,span) in enumerate([(28,20,80),(40,195,60)],1):
  if mutation!='missing_slot_axis' or j!=1:curved_center(s,r,start,span)
  for angle in (start,start+span):
   x,y=polar(r+7,angle);cx,cy=top((x,y));s.center((145,230),(cx,cy),anchors=[top(polar(r,angle))])
 # Four true angle dimension paths. Opening and start angles are distinct and independently addressable.
 angular(s,(145,230),36,0,-25 if mutation=='wrong_angle_curve' else -20,'20°±1°' if mutation!='slot1_start' else '25°±1°');angular(s,(145,230),30,-20,-100,'80°±1°' if mutation!='slot1_span' else '85°±1°')
 angular(s,(145,230),43,180,165,'15°±1°' if mutation!='slot2_start' else '20°±1°');angular(s,(145,230),55,165,105,'60°±1°' if mutation!='slot2_span' else '65°±1°')
 # Slots numbered 1/2, counterbored mount holes 3/4. Tips point to real cylindrical walls.
 s.leader(top(polar(31,60)),(220,146),(246,146),'1' if mutation!='swap_slots' else '2');s.leader(top(polar(44,225)),(65,321),(38,321),'2' if mutation!='swap_slots' else '1')
 for x,y,r in [(-30,20,6),(24,-28,7)]:
  cx,cy=top((x,y));s.center((cx-2*r-5,cy),(cx+2*r+5,cy),anchors=[(cx,cy)]);s.center((cx,cy-2*r-5),(cx,cy+2*r+5),anchors=[(cx,cy)])
 s.leader(top((-30-6/u,20+6/u)),(57,163),(37,163),'3' if mutation!='swap_holes' else '4');s.leader(top((24+7/u,-28-7/u)),(230,307),(257,307),'4' if mutation!='swap_holes' else '3')
 # Real cutting directions. В-В is a cut through the actual rotated B-Rep, not a projected cartoon.
 for xx in (30,266):mark(s,xx,190,'А',(0,-1) if mutation!='reverse' else (0,1));mark(s,xx,286,'Б',(0,-1))
 for sg in (-1,1):mark(s,145+sg*118*.5,230-sg*118*math.sqrt(3)/2,'В',(-math.sqrt(3)/2,-.5))
 # A and B true counterbore sections; separate source circle/detail for hole 3.
 s.center((375,55),(375,91));s.circle(*A((-30,8)),18,.22);s.leader(A((-30-9/u,8+9/u)),(348,48),(330,48),'Г',7,arrow=False)
 s.center((483,125),(483,161));s.leader(B((31,10)),(531,114),(566,114),'⌀14±0,1' if mutation!='hole2_counter' else '⌀15±0,1');s.leader(B((28.5,3)),(531,166),(566,166),'⌀9±0,1' if mutation!='hole2_dia' else '⌀10±0,1')
 s.vd(575,131,141,497,497,'5±0,1' if mutation!='hole2_depth' else '6±0,1')
 # C section through actual radial plane and bearing bore, both chamfers present.
 s.center((435,195),(435,231));s.leader(C((10,6)),(495,238),(535,238),'⌀20H7' if mutation!='center_fit' else '⌀20H8');s.leader(C((10.5,11.5)),(496,193),(538,193),'2×1±0,1×45°' if mutation!='center_chamfer' else '2×1,2±0,1×45°');s.leader(C((-10,6)),(379,239),(353,239),'',arrow=True);s.rough(353,239,'1,6' if mutation!='center_ra' else '3,2')
 # Genuine enlarged circular crop of A-A. Exact stepped hole 3 and axial depth.
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(435,290),36*U);s.c.clipPath(path,stroke=0,fill=0);cut(s,a,D if mutation!='detail_scale' else lambda p:(435+4.4*(p[0]+30),290-4.4*(p[1]-8)));s.c.restoreState();s.circle(435,290,36,.22)
 s.center((435,256),(435,324));s.vd(389,274,290,411,411,'4±0,1' if mutation!='hole1_depth' else '5±0,1');s.leader(D((-24,10)),(484,271),(525,271),'⌀12±0,1' if mutation!='hole1_counter' else '⌀13±0,1');s.leader(D((-26.5,4)),(484,312),(525,312),'⌀7±0,1' if mutation!='hole1_dia' else '⌀8±0,1')
 # Slot radii are centreline radii, width perpendicular to centreline; starts/spans on plan.
 cols=[26,65,123,181,306];ys=[360,368,376,384,392,400,408]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Паз','R±0,1','b±0,1','Форма'),('1','28' if mutation!='slot1_radius' else '29','6' if mutation!='slot1_width' else '7','Полукруглые концы'),('2','40' if mutation!='slot2_radius' else '41','8' if mutation!='slot2_width' else '9','Полукруглые концы'),('Отв.','X±0,1','Y±0,1','Размеры'),('3','-30' if mutation!='hole1_x' else '-31','20','см. Г'),('4','24','-28' if mutation!='hole2_y' else '-29','см. Б-Б')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+5.7,v,3.0)
 s.text(405,334,'1. R — радиус оси паза, b — ширина поперёк оси.',3.0,False)
 s.text(405,340,'2. X вправо, Y вверх от оси центрального отверстия.',3.0,False)
 s.text(405,346,'3. Ra 3,2 — пазы и отверстия 3 и 4.',3.0,False)
 s.text(405,352,'4. Неуказанные ±0,2 мм, углы ±1°. Заусенцы удалить.',3.0,False)
 s.text(405,358,'5. Учебная геометрия. Не для производства.',3.0,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0123.step',ROOT/'SPURV-0123.pdf')
