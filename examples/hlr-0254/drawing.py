from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
K=2;L=.30
def F(q):return 230+2*q[0],150-2*q[1]
def T(q):return 230+2*q[0],320-2*q[1]
def D(q):return 550+2*q[0],150-2*q[1]
def A(q):return 620+2*q[0],150-2*q[1]
def B(q):return 620+2*q[0],335-2*q[1]
FUN=(F,T,D,A,B)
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
        for k in range(0,1450,4):s.line((k,0),(k-594,594),L)
        s.c.restoreState()
    outline(s,g['full'],fn)
def mark(s,q,d,label,mut):
    x,y=q;dx,dy=d
    if mut=='wrong_cut' and label=='А':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-dx*12,y-dy*12),(x,y),L);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1);s.text(x-dx*18,y-dy*18,label,7)
def cell_table(s,cols,y,rows,title):
    s.text((cols[0]+cols[-1])/2,y-5,title,4)
    for x in cols:s.line((x,y),(x,y+9*len(rows)),L)
    for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),L)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,v,3.5)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0254 Корпус Г-образный');s.rect(20,5,836,589,.60)
    model=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(model)
    for g,fn in zip((f,t,d),(F,T,D)):outline(s,g,fn)
    section(s,a,A,mut);section(s,b,B,mut)
    s.hd(230,410,171,150,150,'90' if mut!='wrong_length' else '91')
    s.hd(230,334,35,54,54,'52')
    s.vd(215,54,150,230,230,'48')
    s.vd(420,90,150,410,410,'30')
    s.hd(230,410,350,320,320,'90*') if mut=='duplicate_dim' else None
    s.vd(207,200,320,230,230,'60')
    s.hd(488,524,35,90,90,'18');s.vd(566,78,102,506,506,'12' if mut!='wrong_ellipse_height' else '13')
    s.center((480,90),(532,90),anchors=[(506,90)]);s.center((506,70),(506,110),anchors=[(506,90)])
    # Ellipse centre from y=0 side; 22 is a direct centre dimension.
    s.hd(506,550,190,90,150,'22' if mut!='wrong_location' else '23')
    s.vd(606,90,150,620,620,'30')
    if mut!='missing_cut_mark':
        for q in ((222,276),(418,276)):mark(s,q,(0,-1),'А',mut)
        for q in ((280,192),(280,328)):mark(s,q,(-1,0),'Б',mut)
    s.text(710,17,'А-А',7);s.text(680,217,'Б-Б',7)
    s.hd(620,704,179,102,102,'42' if mut!='wrong_ellipse_depth' else '43')
    s.vd(755,239,309,721.5384615385,721.5384615385,'35' if mut!='wrong_triangle_depth' else '36')
    # Exact coordinate vertices on plan with separate leader labels.
    for q,bend,end,label in [(P[0],(251,241),(240,241),'В1'),(P[1],(318,235),(334,235),'В2'),(P[2],(278,198),(302,198),'В3')]:
        s.leader(T(q),bend,end,'В2' if mut=='swap_vertex' and label=='В1' else label)
    rows=[('Верш.','X, мм','Y, мм'),('В1','14','40'),('В2','35','40'),('В3','22','54')]
    if mut=='wrong_table':rows[-1]=('В3','23','54')
    cell_table(s,[245,285,325,365],421,rows,'Координаты треугольной полости')
    # Coordinate origin at plan corner (X0,Y0) without adding arbitrary datum labels.
    s.line((230,320),(230,370),L);s.line((230,370),(265,370),L);s.arrow(265,370,1,0);s.text(272,372,'X',3.5)
    s.line((230,320),(180,320),L);s.line((180,320),(180,285),L);s.arrow(180,285,0,-1);s.text(180,279,'Y',3.5)
    s.text(225,326,'0',3.5)
    notes=['1. Координаты X, Y от кромок основания (вид сверху).','    Z от нижнего торца основания.','2. Полости глухие, между собой не сообщаются.','3. Материал, шероховатость и предельные','    отклонения не заданы. Не для производства.']
    if mut=='wrong_note':notes[1]='    Z от верхнего торца основания.'
    for i,q in enumerate(notes):s.text(652,490+i*7,q,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0254',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0254.step',ROOT/'SPURV-0254.pdf')
