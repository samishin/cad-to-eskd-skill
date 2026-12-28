from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 100+2*q[0],110-2*q[1]
def Lf(q):return 410+2*q[0],105-2*q[1]
def Rf(q):return 650+2*q[0],105-2*q[1]
def A(q):return 100+2*q[0],310-2*q[1]
def D(q):return 530+5*(q[0]-44),430-5*q[1]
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
def fragment(s,g,fn,box,mut):
    # Clip hatch to actual section material and explicitly displayed local window.
    x0,z0,x1,z1=box;path=s.c.beginPath();q=[fn(v) for v in [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]];path.moveTo(*s.p(*q[0]))
    for v in q[1:]:path.lineTo(*s.p(*v))
    path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
    if mut!='detail_missing':
        loops=s.c.beginPath()
        for row in closed_loops(g['section']):
            row=[fn(x) for x in row];loops.moveTo(*s.p(*row[0]))
            for a in row[1:]:loops.lineTo(*s.p(*a))
            loops.close()
        s.c.saveState();s.c.clipPath(loops,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),L)
        s.c.restoreState()
        for row in g['section']:
            for a,b in zip(row,row[1:]):
                q=clipseg(a,b,box)
                if q:s.line(fn(q[0]),fn(q[1]),.6)
    s.c.restoreState()
    # Thin local break line across the window lower boundary; the solid continues.
    q=[]
    for i in range(41):
        x=x0+(x1-x0)*i/40
        px,py=fn((x,z0));q.append((px,py+.7*math.sin(4*math.pi*i/40)))
    for a,b in zip(q,q[1:]):s.line(a,b,L)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0292 Ролик полый');s.rect(20,5,836,589,.60)
    model=read(step);f,l,r,a=views(model)
    outline(s,f,F);outline(s,l,Lf);outline(s,r,Rf);section(s,a,A,mut)
    s.center((90,110),(286,110));s.center((90,310),(286,310))
    for cx in (410,650):
        s.center((cx-68,105),(cx+68,105),anchors=[(cx,105)]);s.center((cx,37),(cx,173),anchors=[(cx,105)])
    s.hd(100,276,188,162,162,'88' if mut!='wrong_length' else '89')
    s.hd(100,124,202,162,162,'12')
    s.hd(252,276,202,162,162,'12')
    s.hd(100,156,25,58,50,'28')
    s.hd(156,220,38,50,50,'32' if mut!='wrong_ellipse_width' else '30')
    s.vd(76,58,162,100,100,'⌀52')
    s.vd(300,50,170,252,252,'⌀60')
    s.vd(302,258,362,276,276,'⌀52')
    s.vd(76,290,330,100,100,'⌀20')
    s.hd(100,128,390,350,350,'14' if mut!='wrong_left_depth' else '15')
    s.hd(240,276,390,354,354,'18' if mut!='wrong_right_depth' else '19')
    for xx in (340,480):mark(s,(xx,105),(0,1),'А',mut)
    s.text(188,214,'А-А',7)
    for i,fn,rad,angle,el,end,lab in [(0,Lf,15,math.pi/4,(480,50),(505,50),'⌀30'),(1,Lf,20,-math.pi/4,(480,160),(505,160),'⌀40'),(2,Rf,16,3*math.pi/4,(585,50),(560,50),'⌀32'),(3,Rf,22,5*math.pi/4,(585,160),(560,160),'⌀44')]:
        pt=fn((rad*math.cos(angle),rad*math.sin(angle)))
        if mut=='swap_diameters' and i==0:lab='⌀32'
        s.leader(pt,el,end,lab,3.5)
    # Authentic enlarged fragment of the upper meridional relief.
    s.circle(188,253,36,L);s.leader((224,253),(245,236),(266,236),'Б',7,False)
    s.text(530,248,'Б',7);s.text(549,248,'(5:1)',3.5)
    fragment(s,a,D,(26,22.5,62,31.5),mut)
    s.center((450,280),(610,280),anchors=[(530,280)])
    s.center((530,270),(530,324),anchors=[(530,280)])
    s.hd(450,610,264,280,280,'32*')
    s.vd(642,280,310,530,530,'6' if mut!='wrong_ellipse_depth' else '5')
    rows=[('Параметр меридионального эллипса','мм'),('Большая полуось a (вдоль оси ролика)','16'),('Малая полуось b (радиально)','6'),('Минимальный наружный диаметр*','48')]
    if mut=='false_circle':rows[0]=('Круговой радиус','мм')
    table(s,[420,755,815],340,rows,'Геометрия наружной выемки')
    notes=['1. * Размеры для справок.','2. Наружная выемка — поверхность вращения','    эллиптической дуги, не круговой радиус.',
           '3. Кольцевые торцевые проточки глухие,','    между собой и проходом не сообщаются.',
           '4. Материал, посадки, допуски, шероховатость','    и рабочие требования не установлены.','5. Не для производства. Учебное задание.']
    if mut=='wrong_scope':notes[3]='3. Проточки соединены между собой.'
    for i,q in enumerate(notes):s.text(650,430+i*10,q,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0292',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0292.step',ROOT/'SPURV-0292.pdf')
