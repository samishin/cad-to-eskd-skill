from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 125+2*q[0],77-2*q[1]
def T(q):return 125+2*q[0],245-2*q[1]
v,l,r,t=params()
def offset(f):return sum(f['origin'][i]*f['n'][i] for i in range(2))
def A(q):return 455+2*(q[0]-offset(l)),90-2*q[1]
def B(q):return 455+2*(q[0]-offset(r)),225-2*q[1]
def AA(q):return 455+2*q[0],90-2*q[1]
def BB(q):return 455+2*q[0],225-2*q[1]
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def section(s,g,fn,mut):
    if mut!='no_hatch':
        p=s.c.beginPath()
        for row in closed_loops(g['section']):
            row=[fn(x) for x in row];p.moveTo(*s.p(*row[0]))
            for v in row[1:]:p.lineTo(*s.p(*v))
            p.close()
        s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
        for k in range(0,1030,4):s.line((k,0),(k-420,420),L)
        s.c.restoreState()
    if mut=='removed_sections':
        for row in g['section']:
            for a,b in zip(row,row[1:]):
                if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
    else:outline(s,g['full'],fn)
def mark(s,q,d,label,mut,label_offset=(0,0)):
    x,y=q;dx,dy=d
    if mut=='wrong_cut':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-dx*12,y-dy*12),(x,y),L);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1);s.text(x-dx*18+label_offset[0],y-dy*18+label_offset[1],label,7)
def table(s,cols,y,rows,title):
    s.text((cols[0]+cols[-1])/2,y-6,title,4)
    for x in cols:s.line((x,y),(x,y+10*len(rows)),L)
    for i in range(len(rows)+1):s.line((cols[0],y+i*10),(cols[-1],y+i*10),L)
    for i,row in enumerate(rows):
        for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+i*10+7,t,3.5)
def station_mark(s,f,station,dist,marker,mut):
    _,normal,_=section_frame(f,station);p=T(xy(f,station,dist));d=(-normal[0],normal[1]);mark(s,p,d,marker,mut)
def angle(s,center,rad,up,mut=None):
    x,y=center;R=rad
    # Draw dimension arc in the free angle between actual tangent planes.
    if up:
        s.arc(x,y,R,90,90,.30);s.arrow(x,y-R,1,0);s.arrow(x-R,y,0,1);s.text(x-R*.71-3,y-R*.71-2,'90°' if mut!='wrong_angle' else '80°',3.5)
    else:
        s.arc(x,y,R,180,90,.30);s.arrow(x-R,y,0,-1);s.arrow(x,y+R,1,0);s.text(x-27,y+8,'90°' if mut!='wrong_angle' else '80°',3.5)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('СПУРВ.0318 Панель Z-образная');s.rect(20,5,589,415,.60)
    model=read(step);f,g,a,b=views(model);outline(s,f,F);outline(s,g,T);section(s,a,A,mut);section(s,b,B,mut)
    s.text(385,24,'А-А',7);s.text(385,159,'Б-Б',7)
    # Right and left oblique cut markers, actual planes normal to their distinct axes.
    for d in (-70,12):
        station_mark(s,l,16 if mut!='wrong_A_station' else 17,d,'А',mut)
        station_mark(s,r,r['L']-16 if mut!='wrong_B_station' else r['L']-17,d,'Б','wrong_cut' if mut=='wrong_cut_B' else None)
    # Plate corner addresses; the lower edge is the local +X reference.
    for q,el,end,tx in (((-30,-24),(48,306),(30,306),'П0'),((30,-24),(202,306),(225,306),'П1'),((18,24),(186,178),(210,178),'П2'),((-24,24),(52,178),(30,178),'П3')):
        tip=T(q)
        if mut=='wrong_corner_address' and tx=='П3':tip=T(v[0])
        s.leader(tip,el,end,tx,3.5)
    s.text(125,302,'+X',3.3);s.text(48,203,'+Y',3.3)
    # Open relief apex addresses, from independent local axes (not fictitious bend allowance).
    for ff,el,end,tx in ((l,(52,270),(30,270),'В1'),(r,(205,215),(230,215),'В2')):
        tip=T(notch(ff)[1])
        if mut=='wrong_relief_address':tip=T(xy(ff,(ff['relief'][0]+ff['relief'][1])/2))
        s.leader(tip,el,end,tx,3.5)
    # True normal-section radius and straight flange length, no projection-derived thickness.
    r4=(4/math.sqrt(2),6-4/math.sqrt(2));r6=(6/math.sqrt(2),-6+6/math.sqrt(2))
    tA=AA(r4) if mut!='wrong_radius_address' else AA((4,16))
    tB=BB(r6)
    s.leader(tA,(422,61),(399,61),'R4' if mut!='wrong_R4' else 'R5',3.5)
    s.leader(tB,(419,255),(394,255),'R6' if mut!='wrong_R6' else 'R7',3.5)
    s.vd(486,50,78,467,467,'14' if mut!='wrong_L14' else '15')
    s.vd(488,237,257,471,471,'10' if mut!='wrong_L10' else '11')
    # Thickness measured between actual inner/outer parallel flange planes in normal A-A.
    # Small space, outside arrows; number placed on extension of dimension line.
    s.line((463,50),(463,38),L);s.line((467,50),(467,38),L);s.line((458,40),(482,40),L)
    s.arrow(463,40,1,0);s.arrow(467,40,-1,0);s.dtext(476,38.4,'2' if mut!='wrong_thickness' else '3')
    angle(s,AA((4,2)),20,True,mut);angle(s,BB((6,0)),20,False,mut)
    # Coordinate construction of base corners and edge-relative relief stations.
    tbl=[('Узел','X','Y'),('П0','0','0'),('П1','60','0'),('П2','48','48'),('П3','6','48')]
    if mut=='wrong_corner_table':tbl[3]=('П2','47','48')
    table(s,[55,105,155,205],119,tbl,'Координаты углов, мм')
    tbl2=[('Гиб','Левый','Правый'),('Ось','П0-П3','П1-П2'),('От начала до гиба, мм','9','3'),('От конца до гиба, мм','3','9'),('Выемка','В1','В2'),('Отступы устья от ближ. края, мм','3 / 9','3 / 9'),('Глубина В1/В2, мм','5','5')]
    if mut=='wrong_relief_table':tbl2[6]=('Глубина В1/В2, мм','4','5')
    if mut=='swap_intervals':tbl2[2]=('От начала до гиба, мм','3','9')
    table(s,[25,185,260,340],320,tbl2,'Адресные параметры гибов и выемок')
    notes=['1. X, Y от П0, X по П0-П1; координаты в плоскости панели.','2. А-А от П0 16 мм по оси П0-П3; Б-Б от П2 16 мм по оси П2-П1.',
           '3. В1 от П0, В2 от П2; устья на краях, вершины посередине','    устьев, глубины по нормали к соответствующему краю в плоскости.','4. Материал, допуски, шероховатость, нагрузки, технология,','    развёртка, K-фактор и пружинение не заданы.','5. Не для производства. Учебное задание.']
    if mut=='false_developed':notes[5]='    Развёртка и K-фактор утверждены.'
    for i,q in enumerate(notes):s.text(27 if mut=='tt_left_position' else 405,(328 if mut=='tt_left_position' else 300)+i*8,q,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А2',designation='СПУРВ.0318',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0318.step',ROOT/'SPURV-0318.pdf')
