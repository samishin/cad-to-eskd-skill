"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (88+2*p[0],110-2*p[1])
def top(p):return (88+2*p[0],177-2*p[1])
def Bottom(p):return (88+2*p[0],269-2*p[1])
def A(p):return (364+2*p[0],110-2*p[1])
def B(p):return (421+2*p[0],207-2*p[1])
def C(p):return (503+2*p[0],285-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def cut(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    outline(s,g['full'],fn)
def mark(s,x,y,t,direction,horizontal,label):
    if horizontal:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,label)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+2,t,label)
def rough(s,x,y,val):
    s.rough(x,y,val);s.line((x-2.5,y-4),(x+2.3,y-4),.22)
def rough_lead(s,tip,end,val):
    x,y=end;b=(x+30,y) if tip[0]>x else (x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0162','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def general_ra(s,mutation=None):
    k=1 if mutation=='wrong_general_ra_scale' else 1.5
    w=.22 if mutation=='wrong_general_ra_width' else .22*k
    x,y=519,20
    def p(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8)),((4.5,7.8),(24,7.8))]:s.line(p(*a),p(*b),w)
    s.text(x+5*k,y-2.7*k,'Ra 6,3',3.5*k,False)
    s.text(563,17,'(',4.5);s.text(581,17,')',4.5)
    k=1.5 if mutation=='wrong_bracket_ra_scale' else 1
    x,y=570,20
    def q(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8))]:s.line(q(*a),q(*b),.22*k)
def section_only(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in closed_loops(g['section']):
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)

def view_arrow(s,x,y,t):
    length=5.5;w=length*math.tan(math.radians(17.5/2))
    s.line((x,y+12),(x,y),.22);s.poly([(x,y),(x-w,y+length),(x+w,y+length)],fill=1)
    s.text(x+7,y+6,t,7)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0162 - Планка желобчатая')
    solid=cq.importers.importStep(str(step)).val();f,t,bt,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,bt,Bottom)
    cut(s,a,A,mutation=='no_A_hatch')
    if mutation=='B_full_cut':cut(s,b,B)
    else:section_only(s,b,B,mutation=='no_B_hatch')
    cut(s,c,C,mutation=='no_C_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(446,53,'А-А',label);s.text(421,145,'Б-Б',label);s.text(503,226,'Г-Г',label);s.text(170,224,'В',label)
    s.hd(88,252,31,70,70,'82±0,2')
    s.hd(88,128,45,70,60,'20±0,1' if mutation!='wrong_g1_x' else '21±0,1')
    s.hd(88,186,58,70,60,'49±0,1' if mutation!='wrong_g2_x' else '48±0,1')
    s.vd(64,70,110,88,88,'20±0,2')
    s.vd(64,149,205,88,88,'28±0,2')
    # Main-center axes lead to cylinder centers (above upper face).
    for x,z in [(20,25),(49,26)]:
        q=front((x,z));s.center((q[0],q[1]-3),(q[0],front((x,20-(4 if x==20 else 6)))[1]+5),anchors=[q])
        s.center((q[0]-7,q[1]),(q[0]+7,q[1]),anchors=[q])
    # Groove radius arrows target the actual arc; no chord dimension needed.
    r1=A((20+9*math.sin(math.radians(33)),25-9*math.cos(math.radians(33))))
    r2=A((49+12*math.sin(math.radians(30)),26-12*math.cos(math.radians(30))))
    s.leader(r1,(424,60),(451,60),'R9±0,1' if mutation!='wrong_R1' else 'R10±0,1')
    s.leader(r2,(489,60),(514,60),'R12±0,1' if mutation!='wrong_R2' else 'R11±0,1')
    rough_lead(s,A((20-9*math.sin(.4),25-9*math.cos(.4))),(370,131),'1,6' if mutation!='wrong_Ra1' else '3,2')
    rough_lead(s,A((49-12*math.sin(.4),26-12*math.cos(.4))),(465,131),'3,2' if mutation!='wrong_Ra2' else '1,6')
    # External depth labels, not placed over the hatched section.
    for x,g,dx,ytext in [(20,4,404,45),(49,6,462,45)]:
        xx,yy=A((x,20-g));assert xx==dx
        s.line((dx-18,70),(dx+2,70),.22)
        s.line((dx,ytext),(dx,yy+5),.22);s.arrow(dx,70,0,1);s.arrow(dx,yy,0,-1)
        s.line((dx,ytext),(dx-25,ytext),.22);s.text(dx-12.5,ytext-2,('4±0,1' if mutation!='wrong_h1' else '5±0,1') if g==4 else ('6±0,1' if mutation!='wrong_h2' else '7±0,1'),3.5)
    # A-A longitudinal cutting plane; B-B removed transverse section through first groove.
    for x in (78,263):mark(s,x,177,'А',-1 if mutation!='reverse_A' else 1,True,label)
    for yy in (138,216):mark(s,128,yy,'Б',-1,False,label)
    for yy in (229,307):mark(s,232,yy,'Г',-1,False,label)
    view_arrow(s,240,112,'В')
    # Bottom pocket center and its inclined local axes. Angle in the bottom view is specified from X toward Y.
    theta=math.radians(30);c0=(72,0);d=(math.cos(theta),math.sin(theta));n=(-d[1],d[0])
    def P(u,v):return Bottom((c0[0]+u*d[0]+v*n[0],-(c0[1]+u*d[1]+v*n[1])))
    s.center((84,269),(256,269),anchors=[P(0,0)])
    s.center(P(-12,0),P(12,0),anchors=[P(0,0)])
    s.center(P(0,-6),P(0,6),anchors=[P(0,0)])
    s.leader(P(0,2.5),(277,279),(305,279),'К' if mutation!='wrong_slot_id' else 'Л',4)
    s.text(30,320,'Размеры кармана К, мм',3.5,False)
    cols=[30,71,112,151,192,237,281];ys=[325,338,351]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('X±0,1','Y±0,1','Длина','Ширина','Угол к X','Глубина'),('72','0','14±0,1','5±0,1','30°±1°','см. Г-Г')]
    if mutation=='wrong_slot_angle':rows[1]=('72','0','14±0,1','5±0,1','35°±1°','см. Г-Г')
    if mutation=='wrong_slot_length':rows[1]=('72','0','13±0,1','5±0,1','30°±1°','см. Г-Г')
    if mutation=='wrong_slot_center':rows[1]=('73','0','14±0,1','5±0,1','30°±1°','см. Г-Г')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+8,v,3.3)
    # C cut at x72 shows actual oblique slot width at this position, not nominal width.
    s.line((503+5/math.cos(math.radians(30)),277),(546,277),.22);s.line((531,285),(546,285),.22)
    s.line((545,272),(545,290),.22);s.arrow(545,277,0,1);s.arrow(545,285,0,-1)
    s.line((545,272),(569,272),.22);s.text(557,270,'4±0,1' if mutation!='wrong_slot_depth' else '5±0,1')
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. X вправо от левого торца, Y от оси вида В.'),(328,'   Y вниз на виде В; угол от +X к +Y.'),(334,'3. Желоба сквозные по ширине планки.'),(340,'4. Карман К прямоугольный с плоским дном.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Планка желобчатая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0162.step',ROOT/'SPURV-0162.pdf')
