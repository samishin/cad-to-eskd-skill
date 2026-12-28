"""One-sheet folded nominal A2, 2:1, independent true auxiliary view 1:1."""
import math
from geometry import ROOT,R,views,closed_loops,trig,radial,tstep
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass

def front(p):return (40+2*p[0],110-2*p[1])
def top(p):return (40+2*p[0],305-2*p[1])
def A(p):return (370+2*p[0],125-2*p[1])
def B(p):return (370+2*p[0],230-2*p[1])
def G(p):return (375+p[0],306-p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
 for row in g['smooth']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.22)
def cut(s,g,fn,only=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  pts=[fn(p) for p in row];path.moveTo(*s.p(*pts[0]))
  for p in pts[1:]:path.lineTo(*s.p(*p))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,3):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 if only:
  for row in loops:
   for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 dx,dy=direction;s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.65);s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx+5*dy,y-12*dy-3*dx,t,7)
def angular(s,center,r,start,end,label):
 # start/end are physical screen angles (Y down); arc drawing API uses PDF Y up.
 cx,cy=center;a,b=map(math.radians,(start,end));direction=1 if end>start else -1
 s.arc(cx,cy,r,-start,-(end-start),.22)
 for angle,sg in ((a,-direction),(b,direction)):
  p=(cx+r*math.cos(angle),cy+r*math.sin(angle));s.arrow(*p,-sg*math.sin(angle),sg*math.cos(angle))
 mid=(a+b)/2;s.text(cx+(r+7)*math.cos(mid),cy+(r+7)*math.sin(mid)+1.4,label,3.5)
def aligned(s,a,b,offset,t):
 dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy);dx/=length;dy/=length;n=(dy,-dx);q=(a[0]+offset*n[0],a[1]+offset*n[1]);r=(b[0]+offset*n[0],b[1]+offset*n[1])
 for p,v in ((a,q),(b,r)):s.line(p,(v[0]+2*n[0],v[1]+2*n[1]),.22)
 s.line(q,r,.22);s.arrow(*q,-dx,-dy);s.arrow(*r,dx,dy)
 s.c.saveState();s.c.translate(*s.p((q[0]+r[0])/2+1.6*n[0],(q[1]+r[1])/2+1.6*n[1]));s.c.rotate(math.degrees(math.atan2(-dy,dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def vshort(s,x,a,b,xa,xb,t):
 for y,q in [(a,xa),(b,xb)]:s.line((q,y),(x+(-2 if x<q else 2),y),.22)
 s.line((x,a-6),(x,b+6),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.6,a-8,t,True)
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0094','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0094 - Крышка кабельного канала');solid=cq.importers.importStep(str(step)).val();f,t,a,b,g=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A,mutation=='removed_A');cut(s,b,B,mutation=='removed_B');outline(s,g,(lambda p:(375+1.1*p[0],306-1.1*p[1])) if mutation=='wrong_aux_scale' else G)
 s.text(440,29,'А-А',7);s.text(440,145,'Б-Б' if mutation!='caption' else 'В-В',5 if mutation=='small_section' else 7);s.text(436,260,'Г',7);s.text(455,260,'(1:1)',3.5)
 X=lambda x:40+2*x;Z=lambda z:110-2*z;T=lambda y:305-2*y;Y=lambda y:370+2*y;AZ=lambda z:125-2*z;BZ=lambda z:230-2*z
 # Main view of true left flange. Body length is not total lug length.
 s.hd(X(0),X(120),35,Z(30),Z(30),'120±0,2')
 for x in (30,90):
  cx,cy=front((x,16));s.center((cx-22,cy),(cx+22,cy),anchors=[(cx,cy)]);s.center((cx,cy-9),(cx,cy+9),anchors=[(cx,cy)])
  s.leader(front((x,19)),(cx+11,58),(cx+24,58),'2' if mutation!='wrong_slot_address' or x==90 else '1')
 # Top view: true upper-plane slot plus integral lug and its own hole.
 cx,cy=top((44,30));s.center((cx-26,cy),(cx+26,cy),anchors=[(cx,cy)]);s.center((cx,cy-12),(cx,cy+12),anchors=[(cx,cy)])
 s.leader(top((44,34)),(141,218),(158,218),'1')
 s.leader(top((44,26)),(165,264),(193,264),'',arrow=True);s.rough(165,264,'3,2' if mutation!='wrong_ra' else '1,6')
 cx,cy=top((132,30));s.center((cx-10,cy),(cx+10,cy),anchors=[(cx,cy)]);s.center((cx,cy-10),(cx,cy+10),anchors=[(cx,cy)])
 u=math.sqrt(2);s.leader(top((132+3/u,30+3/u)),(324,225),(342,225),'4')
 s.hd(X(120),X(138),276,T(24),T(30),'18±0,1' if mutation!='wrong_lug_size' else '19±0,1')
 s.vd(329,T(36),T(24),X(132),X(132),'12±0,1')
 # The radius is derived by semicircular profile and width; only reference indicated in TT.
 for x,tit in ((10,'А'),(75,'Б')):
  for yy in (142,327):mark(s,X(x),yy,tit,(-1,0) if mutation!='reverse_cut' or tit=='Б' else (1,0))
 # A-A through solid sheet away from the apertures, actual cylindrical bends.
 s.hd(Y(0),Y(60),50,AZ(30),AZ(30),'60±0,1')
 s.vd(345,AZ(24),AZ(8),Y(-6),Y(-6),'16±0,2')
 vshort(s,398,AZ(30),AZ(28),Y(20),Y(20),'2±0,1' if mutation!='wrong_thickness' else '3±0,1')
 s.leader(A(radial((0,24),4,-45)),(348,53),(318,53),'2×R4±0,1' if mutation!='wrong_radius' else '2×R5±0,1')
 # Included angles between physical inner tangent faces, not an angle inferred from external extents.
 angular(s,A((-4,28)),24,0,90,'90°±1°')
 yi=60+4*math.sin(math.radians(60))-(2/math.sin(math.radians(60)))*math.cos(math.radians(60))
 angular(s,A((yi,28)),24,180,60,'120°±1°' if mutation!='wrong_angle' else '115°±1°')
 # B-B goes through the slot on the sloped flange and actual cylindrical bend.
 p=radial((60,24),6,60);q=tstep(p,60,20);aligned(s,B(p),B(q),13,'20±0,2' if mutation!='right_dim' else '21±0,2')
 # Arrow G looks along external flange normal toward its own face. Exact auxiliary projection below.
 sin,cos=trig(60);tx,ty=533,196;dx,dy=(-sin,cos) if mutation!='wrong_aux_direction' else (sin,-cos)
 if mutation=='old_aux_arrow':
  s.line((tx-10*dx,ty-10*dy),(tx,ty),.25);s.arrow(tx,ty,dx,dy)
 else:
  # ГОСТ 2.305-2008 §5.8, fig.14. Head and free shaft at least 5 mm.
  head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tx-head*dx,ty-head*dy
  s.line((tx-10.75*dx,ty-10.75*dy),(tx,ty),.25)
  s.poly([(tx,ty),(bx-half*dy,by+half*dx),(bx+half*dy,by-half*dx)],fill=1)
 s.text(tx+15,ty-6,'Г',7)
 # G view normal to the right flange: slot 3 true size and shape, actual occlusion.
 n=(0,sin,cos);inner=radial((60,24),4,60);y,z=tstep(inner,60,10);proj=cos*y-sin*z;cx,cy=G((75,proj));s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)]);s.center((cx,cy-7),(cx,cy+7),anchors=[(cx,cy)])
 s.leader(G((75,proj+2.5)),(462,278),(483,278),'3')
 # Address table. X from end, Y and s defined by tangencies; all slot sizes are true dimensions.
 cols=[26,65,123,207,260,345];ys=[346,354,362,370,378,386]
 for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
 rows=[('Отв.','X±0,1','Поперечное положение ±0,1','Размер ±0,1','Плоскость'),('1','44','Y=30','22×8','Основание'),('2 (2 шт.)','30; 90','14 от верха','16×6','Левый отгиб'),('3','75','s=10' if mutation!='slot_s' else 's=11','18×5' if mutation!='slot_width' else '18×6','Правый отгиб'),('4','132','Y=30','⌀6','Проушина')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+5.7,val,3.0 if i!=2 or j!=0 else 2.8)
 s.text(404,337,'1. X от левого торца; Y от касания левого гиба; s от касания правого вдоль полки.',3.1,False)
 s.text(404,343,'2. Концы пазов — полуокружности. Конец проушины R6*, центр совпадает с осью отв. 4. * Размер для справок.',3.1,False)
 s.text(404,349,'3. Ra 3,2 — отверстия и кромки пазов. Неуказанные ±0,2 мм, углы ±1°. Заусенцы удалить.',3.1,False)
 s.text(404,355,'4. Развёртка и технология гибки не назначены. Учебное задание. Не для производства.',3.1,False)
 s.rough(526,26,'6,3');s.text(556,24,'(',4.5);s.text(571,24,')',4.5);s.line((560,20),(562,25),.22);s.line((562,25),(568,16),.22)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name='Крышка кабельного канала',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0094.step',ROOT/'SPURV-0094.pdf')
