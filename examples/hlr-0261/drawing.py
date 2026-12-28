from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 220+2*q[0],260-2*q[1]
def T(q):return 220+2*q[0],420-2*q[1]
def B(q):return 220+2*q[0],100-2*q[1]
def A(q):return 500+2*q[0],260-2*q[1]
def D(q):return 690+5*(q[0]-30),145-5*q[1]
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
    if mut=='wrong_cut':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-dx*12,y-dy*12),(x,y),L);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1);s.text(x-dx*18,y-dy*18,label,7)
def clipseg(a,b,box):
    lo,hi=0.,1.;dx=b[0]-a[0];dy=b[1]-a[1]
    for p,q in [(-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])]:
        if abs(p)<1e-12:
            if q<0:return None
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
            if lo>hi:return None
    if hi-lo<1e-8:return None
    return (a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy)
def table(s,cols,y,rows,title):
    s.text((cols[0]+cols[-1])/2,y-5,title,4)
    for x in cols:s.line((x,y),(x,y+10*len(rows)),L)
    for i in range(len(rows)+1):s.line((cols[0],y+10*i),(cols[-1],y+10*i),L)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+7+10*i,v,3.5)
def pol(r,th):
    t=math.radians(th);return 220+r*math.cos(t),100-r*math.sin(t)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0261 Кольцо коническое');s.rect(20,5,836,589,.60)
    model=cq.importers.importStep(str(step)).val();f,t,b,a=views(model);outline(s,f,F);outline(s,t,T);outline(s,b,B);section(s,a,A,mut)
    s.center((220,190),(220,292));s.center((500,190),(500,292))
    for cx,cy in ((220,100),(220,420)):
        s.center((cx-85,cy),(cx+85,cy),anchors=[(cx,cy)]);s.center((cx,cy-85),(cx,cy+85),anchors=[(cx,cy)])
    s.hd(144,296,300,260,260,'⌀76' if mut!='wrong_dia' else '⌀78')
    s.hd(446.8,553.2,190,212,212,'⌀53,2')
    s.hd(448,552,310,276,276,'⌀52')
    s.hd(470,530,327,276,276,'⌀30')
    s.vd(320,212,260,273.2,296,'24');s.vd(332,260,276,272,272,'8')
    s.text(500,171,'А-А',7)
    for q in ((135,420),(305,420)):mark(s,q,(0,-1),'А',mut)
    # Angular dimension from actual two radial flank boundaries, lower end.
    for th in (-5,5):s.line(pol(76,th),pol(103,th),L)
    s.arc(220,100,96,-5,10,L)
    for th,sign in ((-5,-1),(5,1)):
        a0=math.radians(th);s.arrow(*pol(96,th),-sign*math.sin(a0),-sign*math.cos(a0))
    s.dtext(324,100,'10°' if mut!='wrong_angle' else '11°',True)
    # Local detail of the authentic outer contour of one sector, no standard gear convention.
    s.c.setLineWidth(L*U);s.c.roundRect(*s.p(274,113),26*U,26*U,4*U,stroke=1,fill=0)
    s.leader((300,90),(326,66),(348,66),'Б',7,False)
    s.text(702,96,'Б',7);s.text(722,96,'(5:1)',3.5)
    if mut!='detail_missing':
        for row in b['sharp']+b['silhouette']:
            for q,r in zip(row,row[1:]):
                z=clipseg(q,r,(28,-7,40,7))
                if z:s.line(D(z[0]),D(z[1]),.6)
    rows=[('Торец','⌀ впадин, мм','⌀ вершин*, мм'),('Нижний','60','76'),('Верхний','42','53,2')]
    if mut=='swap_table':rows[1],rows[2]=('Нижний','42','76'),('Верхний','60','53,2')
    table(s,[430,495,565,635],382,rows,'Диаметры авторского контура')
    s.text(432,419,'* Справочные, размеры на изображениях.',3.5,False)
    rows2=[('Число секторов','12'),('Угловой шаг','30°'),('Сектор вершины*','10°'),('Сектор впадины*','20°')]
    if mut=='wrong_pitch':rows2[1]=('Угловой шаг','32°')
    table(s,[660,770,815],382,rows2,'Параметры профиля (авторские)')
    s.text(662,429,'* Справочные углы.',3.5,False)
    notes=['1. Авторский конический многозубый профиль.','    Не нормативное зубчатое зацепление.','2. Материал, шероховатость, допуски и','    функциональные требования не заданы.','3. Не для производства. Учебное задание.']
    if mut=='wrong_scope':notes[1]='    Нормативное зубчатое зацепление.'
    for i,q in enumerate(notes):s.text(652,490+i*7,q,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0261',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0261.step',ROOT/'SPURV-0261.pdf')
