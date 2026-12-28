import math
from geometry import ROOT,R,views,closed_loops,trig,radial,tangent
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (65+2*p[0],125-2*p[1])
def top(p):return (65+2*p[0],308-2*p[1])
def A(p):return (365+2*p[0],100-2*p[1])
def B(p):return (365+2*p[0],211-2*p[1])
def C(p):return (550+p[0],329-p[1])
def D(p):return (421+p[0],325-p[1])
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
 for k in range(0,1015,3):s.line((k,0),(k-420,420),.22)
 s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 dx,dy=direction;s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.65);s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx+5*dy,y-12*dy-3*dx,t,7)
def angular(s,center,r,start,end,label):
 cx,cy=center;a,b=map(math.radians,(start,end));direction=1 if end>start else -1;s.arc(cx,cy,r,-start,-(end-start),.22)
 for angle,sg in ((a,-direction),(b,direction)):
  p=(cx+r*math.cos(angle),cy+r*math.sin(angle));s.arrow(*p,-sg*math.sin(angle),sg*math.cos(angle))
 mid=(a+b)/2;s.text(cx+(r+7)*math.cos(mid),cy+(r+7)*math.sin(mid)+1.4,label,3.5)
def aligned(s,a,b,offset,t):
 dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m;n=(dy,-dx);q=(a[0]+offset*n[0],a[1]+offset*n[1]);r=(b[0]+offset*n[0],b[1]+offset*n[1])
 for p,v in ((a,q),(b,r)):s.line(p,(v[0]+2*n[0],v[1]+2*n[1]),.22)
 s.line(q,r,.22);s.arrow(*q,-dx,-dy);s.arrow(*r,dx,dy)
 s.c.saveState();s.c.translate(*s.p((q[0]+r[0])/2+1.6*n[0],(q[1]+r[1])/2+1.6*n[1]));s.c.rotate(math.degrees(math.atan2(-dy,dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0105','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0105 - Кронштейн угловой');solid=cq.importers.importStep(str(step)).val();f,t,a,b,c,d=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A)
 if mutation!='false_section':cut(s,b,B)
 else:outline(s,b['full'],B)
 outline(s,c,C if mutation!='aux_scale' else lambda p:(550+1.1*p[0],329-1.1*p[1]));outline(s,d,D)
 s.text(445,27,'А-А',7);s.text(440,151,'Б-Б',5 if mutation=='small_section' else 7);s.text(501,252,'В',7);s.text(517,252,'(1:1)',3.5);s.text(378,286,'Г',7);s.text(395,286,'(1:1)',3.5)
 # Main views: base tangent dimensions, hole 1, open slot, both bend spans.
 s.hd(65,265,54,125,125,'100±0,2' if mutation!='length' else '101±0,2')
 s.vd(40,188,308,65,65,'60±0,2' if mutation!='width' else '61±0,2')
 cx,cy=top((20,50));s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)]);s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)]);u=math.sqrt(2)
 s.leader(top((20+3.5/u,50+3.5/u)),(132,177),(151,177),'1' if mutation!='swap_hole' else '2')
 cx,cy=top((88,25));s.center((cx-16,cy),(cx+20,cy),anchors=[(cx,cy)]);s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)])
 s.leader(top((88-5/u,25-5/u)),(213,282),(184,282),'R5±0,1' if mutation!='notch_radius' else 'R6±0,1')
 # Mark real secant direction A at y=23 and B at x=70.
 for xx in (30,278):mark(s,xx,262,'А',(0,-1) if mutation!='reverse' else (0,1))
 for yy in (139,319):mark(s,205,yy,'Б',(-1,0))
 # Bend start/end in positive coordinate system, via explicit physical line endpoints and table.
 s.hd(65,155,67,125,87.55,'45±0,1');s.hd(155,249,67,87.55,87.55,'47±0,1' if mutation!='span' else '48±0,1')
 s.vd(50,228,298,55,55,'35±0,1');s.vd(50,298,308,55,65,'5±0,1')
 # Orthogonal section A through vertical flange hole: R3, 18 length, 90 included angle, real thickness.
 s.leader(A((-3/math.sqrt(2),5-3/math.sqrt(2))),(344,112),(320,112),'R3±0,1' if mutation!='left_radius' else 'R4±0,1')
 s.vd(341,54,90,355,355,'18±0,2');s.center((348,72),(363,72))
 angular(s,A((-3,2)),20,0,-90,'90°±1°')
 # Short thickness dimension outside arrows and clear text.
 xx=577;y1,y2=96,100;s.line((565,y1),(579,y1),.22);s.line((565,y2),(579,y2),.22);s.line((577,90),(577,106),.22);s.arrow(xx,y1,0,1);s.arrow(xx,y2,0,-1);s.dtext(575,85,'2±0,1' if mutation!='thickness' else '3±0,1',True)
 # Direction Г looking at the left flange normal, in actual A section.
 s.line((324,72),(335,72),.22);s.arrow(335,72,1,0);s.text(322,67,'Г',7)
 # B with true inclined flange hole; 135° internal between tangent planes.
 si,co=trig(45);p=radial((60,6),6,45);q=tangent(p,45,22);aligned(s,B(p),B(q),-13,'22±0,2' if mutation!='back_length' else '23±0,2')
 yi=60+4*si-(6-4*co-2)/math.tan(math.radians(45));angular(s,B((yi,2)),24,180,315,'135°±1°' if mutation!='back_angle' else '130°±1°')
 s.leader(B(radial((60,6),4,22.5)),(474,224),(447,224),'R4±0,1' if mutation!='back_radius' else 'R5±0,1')
 y,z=tangent(radial((60,6),4,45),45,12);n=(si,-co);inn=B((y,z));out=B((y+2*si,z-2*co));s.center((inn[0]-8*si,inn[1]-8*co),(out[0]+8*si,out[1]+8*co))
 # View В looks normal to inclined flange from exterior.
 tip=(531,175);dx,dy=(-si,-co);s.line((tip[0]-11*dx,tip[1]-11*dy),tip,.22);s.arrow(*tip,dx,dy);s.text(545,177,'В',7)
 # Additional actual normal views show true holes and not a projected ellipse.
 proj=(y*co+z*si);cx,cy=C((-70,proj));s.center((cx-9,cy),(cx+9,cy),anchors=[(cx,cy)]);s.center((cx,cy-9),(cx,cy+9),anchors=[(cx,cy)]);s.leader((cx+4/u,cy-4/u),(520,264),(545,264),'2')
 cx,cy=D((-23,14));s.center((cx-8,cy),(cx+8,cy),anchors=[(cx,cy)]);s.center((cx,cy-8),(cx,cy+8),anchors=[(cx,cy)]);s.leader((cx+3/u,cy-3/u),(419,300),(438,300),'3')
 # Coordinates and true diameters for openings, independent from shape projections.
 cols=[26,64,114,176,232,306];ys=[346,356,366,376,386,396]
 for xx in cols:s.line((xx,ys[0]),(xx,ys[-1]),.22)
 for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.22)
 rows=[('Отв.','Коорд. 1','Коорд. 2','Размер','Поверхность'),('1','X=20','Y=50','⌀7±0,1','Основание'),('2','X=70','s=12' if mutation!='back_address' else 's=13','⌀8±0,1' if mutation!='hole_dia' else '⌀9±0,1','Отгиб В'),('3','Y=23','s=9' if mutation!='left_address' else 's=10','⌀6±0,1','Отгиб Г'),('Паз','X=88','Y=25' if mutation!='notch_address' else 'Y=26','см. вид','Основание')]
 for j,row in enumerate(rows):
  for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.1)
 s.text(28,405,'X, Y, s: допуск ±0,1 мм. Отсчёт см. ТТ.',3.1,False)
 s.text(405,335,'1. X, Y от левого и нижнего краёв основания.',3.0,False)
 s.text(405,341,'    s вдоль прямой полки от касания внутреннего гиба.',3.0,False)
 s.text(405,347,'2. Ra 3,2 — отверстия и кромки паза.',3.0,False)
 s.text(405,353,'3. Неуказанные ±0,2 мм, углы ±1°. Заусенцы удалить.',3.0,False)
 s.text(405,358,'4. Развёртка не назначена. Не для производства.',3.0,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0105.step',ROOT/'SPURV-0105.pdf')
