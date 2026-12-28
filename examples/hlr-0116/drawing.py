import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (115+2*p[0],128-2*p[1])
def top(p):return (115+2*p[0],211-2*p[1])
def G(p):return (275+2*p[0],211-2*p[1])
def A(p):return (435+2*p[0],128-2*p[1])
def B(p):return (395+p[0],226-p[1])
def C(p):return (515+p[0],226-p[1])
def D(p):return (440+5*(p[0]-16),291-5*(p[1]-44))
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
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0116','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0116 - Втулка коническая');solid=cq.importers.importStep(str(step)).val();f,t,g,a,b,c=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,g,G);cut(s,a,A);cut(s,b,B)
 if mutation!='false_section':cut(s,c,C)
 else:cut(s,b,C)
 s.text(435,18,'А-А',7);s.text(395,163,'Б-Б',5 if mutation=='small_section' else 7);s.text(420,163,'(1:1)',3.5);s.text(515,163,'В-В',7);s.text(540,163,'(1:1)',3.5);s.text(275,137,'Г',7);s.text(440,248,'Д',7);s.text(458,248,'(5:1)',3.5)
 # Main external profile. Ø60 and Ø64 refer to actual underlying cylindrical/conical surfaces, not slot-truncated silhouette width.
 s.hd(75,155,20,32,32,'⌀40±0,1' if mutation!='cone_top' else '⌀42±0,1');s.vd(33,32,128,75,51,'48±0,2' if mutation!='height' else '49±0,2');s.vd(195,112,128,175,179,'8±0,1')
 s.leader(front((30,8)),(207,101),(237,101),'⌀60±0,1' if mutation!='cone_bottom' else '⌀62±0,1');s.center((115,26),(115,135))
 # True top view showing the noncentral bore, and true bottom additional view Г.
 for fn,cx in [(top,115),(G,275)]:
  s.center((cx-70,211),(cx+70,211),anchors=[(cx,211)]);s.center((cx,141),(cx,281),anchors=[(cx,211)])
 u=math.sqrt(2);cx,cy=top((16,5));s.center((cx-8,cy),(cx+8,cy),anchors=[(cx,cy)]);s.center((cx,cy-8),(cx,cy+8),anchors=[(cx,cy)]);s.leader(top((16+2/u,5+2/u)),(162,185),(183,185),'3' if mutation!='hole_id' else '1')
 for xx in (42,188):mark(s,xx,201,'Б',(0,-1))
 s.line((188,145),(188,134),.22);s.arrow(188,134,0,-1);s.text(195,144,'Г',7)
 # Slot identities, actual angle between radial axes in bottom view.
 s.leader(G((24,-3)),(329,241),(349,241),'1' if mutation!='swap_slots' else '2');theta=math.radians(120);rad=(math.cos(theta),math.sin(theta));local=(26*rad[0],-26*rad[1]);s.leader(G(local),(230,288),(210,288),'2' if mutation!='swap_slots' else '1')
 s.leader(G((-32/u,32/u)),(217,150),(240,150),'⌀64±0,1' if mutation!='flange_dia' else '⌀66±0,1')
 s.center((275-35*rad[0],211-35*rad[1]),(275+70*rad[0],211+70*rad[1]),anchors=[(275,211)])
 angular(s,(275,211),44,0,120,'120°±1°' if mutation!='slot_angle' else '125°±1°')
 for xx in (201,349):mark(s,xx,211,'А',(0,1) if mutation!='reverse' else (0,-1))
 # C section through actual radial slot2. In bottom coordinates, direction points along original +local Y.
 for sg in (-1,1):mark(s,275+sg*74*rad[0],211+sg*74*rad[1],'В',(-rad[1],rad[0]))
 # True axial section A-A: central stepped bore, chamfers, slot1 floor.
 s.center((435,25),(435,135));s.vd(350,32,64,407,409,'16±0,1' if mutation!='bore_step' else '17±0,1')
 s.leader(A((9,18)),(508,99),(547,99),'⌀18H7' if mutation!='fit' else '⌀18H8');s.leader(A((13,40)),(507,47),(546,47),'⌀26±0,1' if mutation!='bore_top' else '⌀27±0,1')
 s.leader(A((-13.5,47.5)),(366,24),(328,24),'2×1±0,1×45°' if mutation!='center_chamfer' else '2×1,2±0,1×45°')
 s.leader(A((-9,15)),(378,143),(350,143),'',arrow=True);s.rough(350,143,'1,6' if mutation!='bore_ra' else '3,2')
 s.vd(516,112,128,483,483,'8±0,1' if mutation!='slot1_depth' else '7±0,1')
 # B true blind-bore section with separate detail, not a reconstruction of nominal hole.
 s.center((395,174),(395,232));s.circle(*B((16,44)),5.5,.22);s.leader(B((16+5.5/u,44+5.5/u)),(429,172),(448,172),'Д',7,arrow=False)
 s.center((411,175),(411,190))
 # C true rotated radial section of second slot, depth along Z.
 s.center((515,174),(515,232));s.line((541,221),(560,221),.22);s.line((541,226),(560,226),.22);s.line((558,216),(558,231),.22);s.arrow(558,221,0,1);s.arrow(558,226,0,-1);s.dtext(556,210,'5±0,1' if mutation!='slot2_depth' else '6±0,1',True)
 # Real enlarged area of B-B at 5:1, all visible features clipped to exact circular region.
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(440,291),27.5*U);s.c.clipPath(path,stroke=0,fill=0);cut(s,b,D if mutation!='detail_scale' else lambda p:(440+5.5*(p[0]-16),291-5.5*(p[1]-44)));s.c.restoreState();s.circle(440,291,27.5,.22)
 s.center((440,265),(440,317));s.vd(405,271,311,430,432,'8±0,1' if mutation!='hole_depth' else '9±0,1');s.leader(D((17.6,43)),(484,301),(522,301),'⌀3,2±0,1' if mutation!='hole_dia' else '⌀3,6±0,1');s.leader(D((17.8,47.8)),(481,262),(525,262),'0,4±0,1×45°' if mutation!='hole_chamfer' else '0,6±0,1×45°')
 # Table: slot inner radial plane distance and width, axial depths in sections. Hole coordinates in top view.
 cols=[26,65,123,181,306];ys=[306,316,326,336,346]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Паз','r±0,1','b±0,1','Глубина'),('1','24' if mutation!='slot1_r' else '25','6' if mutation!='slot1_w' else '7','см. А-А'),('2','26' if mutation!='slot2_r' else '27','5' if mutation!='slot2_w' else '6','см. В-В')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
 # second small table shares x positions but explicitly different feature/coordinate header.
 s.line((cols[0],346),(cols[-1],346),.22);s.line((cols[0],356),(cols[-1],356),.22)
 for xx in cols:s.line((xx,346),(xx,356),.22)
 for xx,v in zip([(cols[i]+cols[i+1])/2 for i in range(4)],['Отв.','X±0,1','Y±0,1','Размеры']):s.text(xx,343,v,3.2)
 for xx,v in zip([(cols[i]+cols[i+1])/2 for i in range(4)],['3','16' if mutation!='hole_x' else '17','5' if mutation!='hole_y' else '6','см. Д']):s.text(xx,353,v,3.2)
 s.text(28,367,'r — от оси до внутренней стенки паза; b — ширина паза.',3.1,False)
 s.text(28,375,'X вправо, Y вверх от оси втулки на виде сверху.',3.1,False)
 s.text(405,340,'1. Пазы открыты к периферии на торце основания.',3.0,False)
 s.text(405,346,'2. Ra 3,2 — пазы и отверстие 3. Заусенцы удалить.',3.0,False)
 s.text(405,352,'3. Неуказанные ±0,2 мм, углы ±1°.',3.0,False)
 s.text(405,358,'4. Учебная геометрия. Не для производства.',3.0,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0116.step',ROOT/'SPURV-0116.pdf')
