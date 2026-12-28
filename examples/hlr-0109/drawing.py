import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (55+2*p[0],126-2*p[1])
def top(p):return (55+2*p[0],326-2*p[1])
def A(p):return (335+2*p[0],110-2*p[1])
def B(p):return (335+2*p[0],218-2*p[1])
def C(p):return (335+2*p[0],326-2*p[1])
def D(p):return (535+4*(p[0]-15),291-4*(p[1]-28))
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
def aligned(s,a,b,offset,t):
 dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m;n=(dy,-dx);q=(a[0]+offset*n[0],a[1]+offset*n[1]);r=(b[0]+offset*n[0],b[1]+offset*n[1])
 for p,v in ((a,q),(b,r)):s.line(p,(v[0]+2*n[0],v[1]+2*n[1]),.22)
 s.line(q,r,.22);s.arrow(*q,-dx,-dy);s.arrow(*r,dx,dy)
 s.c.saveState();s.c.translate(*s.p((q[0]+r[0])/2+1.6*n[0],(q[1]+r[1])/2+1.6*n[1]));s.c.rotate(math.degrees(math.atan2(-dy,dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0109','volume_ref':'STEP, мм³','density_ref':'Учебное значение 2780 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'2780','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0109 - Корпус приборный');solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A)
 if mutation!='false_section':cut(s,b,B)
 else:cut(s,a,B)
 cut(s,c,C)
 s.text(445,20,'А-А',7);s.text(445,134,'Б-Б',5 if mutation=='small_section' else 7);s.text(401,246,'В-В',7);s.text(535,246,'Г',7);s.text(554,246,'(4:1)',3.5)
 # Main front and plan: envelope, step, side hole address.
 s.hd(55,275,37,62,74,'110±0,2');s.hd(55,215,48,62,62,'80±0,1' if mutation!='step_x' else '81±0,1');s.vd(40,62,126,55,55,'32±0,2');s.vd(291,74,126,275,275,'26±0,1' if mutation!='step_height' else '27±0,1')
 u=math.sqrt(2);cx,cy=front((90,13));s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)]);s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)]);s.leader(front((90+3.5/u,13+3.5/u)),(255,87),(274,87),'3' if mutation!='swapped' else '2')
 s.vd(35,186,326,55,55,'70±0,2')
 for i,x,r in ((1,15,4.8),(2,65,5.5)):
  cx,cy=top((x,15));s.center((cx-15,cy),(cx+15,cy),anchors=[(cx,cy)]);s.center((cx,cy-15),(cx,cy+15),anchors=[(cx,cy)]);s.leader(top((x+r/u,15+r/u)),(cx+20,285 if i==1 else 281),(cx+36,285 if i==1 else 281),str(i))
 # Pocket mouth actual projected rectangle; width Y is 16. X-width is not substituted for true normal width.
 theta=math.pi/6;sn=math.sin(theta);co=math.cos(theta);x0=35-10/co;x1=35+10/co
 s.vd(173,240,272,55+2*x1,55+2*x1,'16±0,1' if mutation!='pocket_width_y' else '17±0,1');s.leader(top((x0,43)),(87,220),(64,220),'4');s.center((96,256),(156,256),anchors=[(125,256)]);s.center((125,230),(125,282),anchors=[(125,256)])
 for xx in (45,286):mark(s,xx,256,'А',(0,-1) if mutation!='reverse' else (0,1));mark(s,xx,296,'Б',(0,-1))
 for yy in (174,338):mark(s,235,yy,'В',(-1,0))
 # A: true incline depth and cross-section width, axis referenced to outer surface X35.
 pc=(45,32-20*co);s.center(A((29,32+6*co/sn)),A((48,pc[1]-3*co/sn)));s.line(A((35,32)),A((35,45)),.22)
 angular(s,A((35,32)),20,-90,-120,'30°±1°' if mutation!='angle' else '35°±1°')
 aligned(s,A((35,32)),A(pc),10,'20±0,1' if mutation!='depth' else '21±0,1')
 a0=(pc[0]-10*co,pc[1]-10*sn);a1=(pc[0]+10*co,pc[1]+10*sn)
 aligned(s,A(a0),A(a1),8,'20±0,1' if mutation!='pocket_width_normal' else '22±0,1')
 s.leader(A((pc[0]+3*co,pc[1]+3*sn)),(493,119),(519,119),'',arrow=True);s.rough(493,119,'3,2' if mutation!='pocket_ra' else '1,6')
 # B: through hole + separate blind hole; genuine flat blind floor, source detail G.
 s.center((365,147),(365,180));s.center((465,147),(465,225));s.leader(B((70,18)),(499,227),(532,227),'⌀10±0,1' if mutation!='bore2_dia' else '⌀11±0,1')
 s.leader(B((70.25,31.75)),(511,143),(556,143),'0,5±0,1×45°');s.circle(*B((15,28)),18,.22);s.leader(B((15+9/u,28+9/u)),(398,142),(411,142),'Г',7,arrow=False)
 # C: side blind hole Ø6 depth18 measured from front; separate chamfer at entrance.
 s.center((330,300),(378,300));s.hd(335,371,337,306,306,'18±0,1' if mutation!='bore3_depth' else '19±0,1');s.leader(C((10,16)),(387,259),(424,259),'⌀6±0,1');s.leader(C((.25,16.25)),(323,282),(300,282),'0,5±0,1×45°')
 # True enlarged clipped detail of B-B. Source is a circle, not artificially drawn chamfer or bore.
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(535,291),36*U);s.c.clipPath(path,stroke=0,fill=0);cut(s,b,D if mutation!='detail_scale' else lambda p:(535+4.4*(p[0]-15),291-4.4*(p[1]-28)));s.c.restoreState();s.circle(535,291,36,.22)
 s.center((535,258),(535,324));s.leader(D((19,27)),(563,308),(584,308),'⌀8±0,1' if mutation!='bore1_dia' else '⌀9±0,1');s.leader(D((19.4,31.6)),(564,260),(585,260),'0,8±0,1×45°' if mutation!='chamfer' else '1±0,1×45°')
 s.vd(493,275,315,515.8,519,'10±0,1' if mutation!='bore1_depth' else '11±0,1')
 # Address table, no inferred unspecified fits or material properties.
 cols=[26,65,116,168,306];ys=[346,356,366,376,386,396]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Отв.','X±0,1','Y/Z±0,1','Размеры'),('1','15','Y=15','см. Г'),('2','65','Y=15','см. Б-Б'),('3','90','Z=13' if mutation!='side_address' else 'Z=14','см. В-В'),('4','35','Y=35' if mutation!='pocket_address' else 'Y=36','см. А-А')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
 s.text(28,405,'X, Y от левого и нижнего краёв вида сверху. Z от основания.',3.1,False)
 s.text(405,343,'1. Глубина кармана вдоль оси от плоскости верха.',3.1,False)
 s.text(405,349,'2. Ra 3,2 — отверстия и поверхности кармана.',3.1,False)
 s.text(405,355,'3. Неуказанные ±0,2 мм, углы ±1°. Не для производства.',3.1,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0109.step',ROOT/'SPURV-0109.pdf')
