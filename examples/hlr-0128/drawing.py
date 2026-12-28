import math,hashlib
from pathlib import Path
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (110+2*p[0],163-2*p[1])
def top(p):return (110+2*p[0],258-2*p[1])
def G(p):return (260+2*p[0],258-2*p[1])
def A(p):return (445+2*p[0],150-2*p[1])
def B(p):return (445+2*p[0],303-2*p[1])
def C(p):return (260+2*p[0],163-2*p[1])
def D(p):return (350+5*p[0],205-5*(p[1]-21.25))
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
def precise_volume(s):
 from OCP.BRepGProp import BRepGProp
 from OCP.GProp import GProp_GProps
 v=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,v,1e-9,True,False);return v.Mass()
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0128','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{precise_volume(s):.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
_RENDER_CACHE={}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0128 - Цанга разрезная');step=Path(step);key=(str(step.resolve()),hashlib.sha256(step.read_bytes()).hexdigest())
 if key not in _RENDER_CACHE:
  solid=cq.importers.importStep(str(step)).val();_RENDER_CACHE.clear();_RENDER_CACHE[key]=(solid,views(solid))
 solid,(f,t,g,a,b,c)=_RENDER_CACHE[key]
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,g,G);cut(s,a,A)
 if mutation!='false_section':cut(s,b,B)
 else:cut(s,a,B)
 outline(s,c,C if mutation!='aux_scale' else lambda p:(260+2.2*p[0],163-2.2*p[1]))
 s.text(445,18,'А-А',7);s.text(445,170,'Б-Б',5 if mutation=='small_section' else 7);s.text(260,25,'В',7);s.text(260,200,'Г',7);s.text(350,164,'Д',7);s.text(370,164,'(5:1)',3.5)
 # Main normal radial view: true cone ends and base length. Slots' lengths/widths are in addressed table.
 s.hd(62,158,25,43,43,'⌀48±0,1' if mutation!='outer_top' else '⌀50±0,1');s.vd(40,43,163,62,78,'60±0,2' if mutation!='height' else '61±0,2');s.hd(78,142,176,163,163,'⌀32±0,1' if mutation!='outer_bottom' else '⌀34±0,1')
 s.center((110,36),(110,170));s.center((260,36),(260,170))
 # Actual visible rounded ends in normal views. Source detailed group1 slot.
 s.leader(front((0,20)),(167,139),(190,139),'1' if mutation!='swap_groups' else '2');s.circle(*front((0,21.25)),14,.22);s.leader(front((7/math.sqrt(2),21.25+7/math.sqrt(2))),(153,94),(172,94),'Д',7,arrow=False)
 s.leader(C((0,36)),(312,78),(329,78),'2' if mutation!='swap_groups' else '1')
 # End views: physical top and bottom; exact slot-opening addresses and radial group orientations.
 for fn,cx in [(top,110),(G,260)]:
  s.center((cx-54,258),(cx+54,258),anchors=[(cx,258)]);s.center((cx,204),(cx,312),anchors=[(cx,258)])
 u=math.sqrt(2);rt=math.sqrt(3)/2
 # Open upper slots (group1) at 0/120/240 degrees in top view; open lower slots (group2) on Г.
 for j,ang in enumerate((0,120,240)):
  aa=math.radians(ang);rr=math.sqrt(24**2-1.25**2);p=(rr*math.sin(aa)+1.25*math.cos(aa),-rr*math.cos(aa)+1.25*math.sin(aa));q=top(p);v=(math.sin(aa),math.cos(aa));a0=(110+v[0]*57,258+v[1]*57);b0=(a0[0]+(16 if v[0]>=0 else -16),a0[1]);a0,b0=((146,308),(164,308)) if ang==0 else (((49,216),(28,216)) if ang==240 else (a0,b0));s.leader(q,a0,b0,'1')
 for j,ang in enumerate((60,180,300)):
  aa=math.radians(ang);rr=math.sqrt(16**2-1.5**2);p=(rr*math.sin(aa)+1.5*math.cos(aa),rr*math.cos(aa)-1.5*math.sin(aa));q=G(p);v=(math.sin(aa),-math.cos(aa));a0=(260+v[0]*55,258+v[1]*55);b0=(a0[0]+(15 if v[0]>=0 else -15),a0[1]);s.leader(q,a0,b0,'2')
 # Reference axis 0° on top view (toward the open group1 slot at bottom).
 s.text(117,313,'0°',3.5)
 # True angle paths: spacing of group1 is 120°, phase to group2 60°; numbers refer to top view.
 for ang in (0,60,120,240):
  aa=math.radians(ang);v=(math.sin(aa),math.cos(aa));s.center((110,258),(110+48*v[0],258+48*v[1]),anchors=[(110,258)])
 angular(s,(110,258),33,90,-30,'120°±1°' if mutation!='A_spacing' else '125°±1°');angular(s,(110,258),25,90,30,'60°±1°' if mutation!='phase' else '65°±1°')
 # True section traces and additional normal direction.
 for sg in (-1,1):mark(s,110,258+sg*59,'А',(1,0) if mutation!='reverse' else (-1,0));mark(s,110+sg*59*rt,258+sg*59*.5,'Б',(.5,-rt))
 tip=(110+78*rt,258+78*.5);s.line((tip[0]+12*rt,tip[1]+6),tip,.22);s.arrow(*tip,-rt,-.5);s.text(193,308,'В',7)
 s.line((184,194),(184,183),.22);s.arrow(184,183,0,-1);s.text(193,194,'Г',7)
 # A-A and B-B true axial cuts through opposed alternating slots. Bore is smooth, not threaded.
 s.center((445,25),(445,157));s.center((445,178),(445,310));s.leader(A((10,10)),(503,133),(544,133),'⌀20H7' if mutation!='fit' else '⌀20H8')
 s.leader(A((10.25,.25)),(506,154),(550,154),'2×0,5±0,1×45°' if mutation!='chamfer' else '2×0,7±0,1×45°')
 s.leader(B((10,46)),(505,211),(543,211),'',arrow=True);s.rough(505,211,'1,6' if mutation!='bore_ra' else '3,2')
 # Magnified genuine local view of the top-opening group1 end. Radius is derived from the width.
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(350,205),35*U);s.c.clipPath(path,stroke=0,fill=0);outline(s,f,D if mutation!='detail_scale' else lambda p:(350+5.5*p[0],205-5.5*(p[1]-21.25)));s.c.restoreState();s.circle(350,205,35,.22);s.leader(D((0,20)),(369,244),(391,244),'R1,25*')
 # Two groups of angular addresses, true axial lengths from respective open ends, widths in real radial plane.
 cols=[26,63,137,184,232,306];ys=[334,344,354,364]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Паз','Углы ±1°','b±0,1','L±0,1','Открытие'),('1','0; 120; 240°','2,5' if mutation!='A_width' else '3','40' if mutation!='A_length' else '41','Сверху'),('2','60; 180; 300°' if mutation!='B_address' else '65; 180; 300°','3' if mutation!='B_width' else '3,5','36' if mutation!='B_length' else '37','Снизу')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
 s.text(28,377,'По три паза; углы против часовой стрелки на виде сверху.',3.1,False)
 s.text(28,385,'b — ширина, L — длина от открытого торца до конца.',3.1,False)
 s.text(405,334,'1. Пазы сквозные по стенке; концы полукруглые.',3.0,False)
 s.text(405,340,'2. Ra 3,2 — пазы. * Размер для справок.',3.0,False)
 s.text(405,346,'3. Неуказанные ±0,2 мм, углы ±1°.',3.0,False)
 s.text(405,352,'4. Заусенцы удалить. Учебная геометрия.',3.0,False)
 s.text(405,358,'5. Не для производства.',3.0,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0128.step',ROOT/'SPURV-0128.pdf')
