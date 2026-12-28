from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 100+2*q[0],100-2*q[1]
def T(q):return 100+2*q[0],250-2*q[1]
def A(q):return 460+2*q[0],110-2*q[1]
def B(q):return 700+2*q[0],110-2*q[1]
def C(q):return 460+2*q[0],275-2*q[1]
def D(q):return 650+5*(q[0]+30),315-5*q[1]
def E(q):return 750+5*(q[0]-30),440-5*q[1]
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
    for row in g['section']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def mark(s,q,d,label,mut,label_at=None):
    x,y=q;dx,dy=d
    if mut=='wrong_cut':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-dx*12,y-dy*12),(x,y),L);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1);s.text(*(label_at if label_at is not None else (x-dx*18,y-dy*18)),label,7)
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
    # Thin break across the continuing flat panel only, at crop side.
    yy=x1 if x1<0 else x0;q=[]
    for i in range(17):
        z=2*i/16;px,py=fn((yy,z));q.append((px+.45*math.sin(2*math.pi*i/16),py))
    for a,b in zip(q,q[1:]):s.line(a,b,L)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0297 Панель с кромками');s.rect(20,5,836,589,.60)
    model=read(step);f,t,a,b,c=views(model)
    outline(s,f,F);outline(s,t,T)
    section(s,a,A,mut);section(s,b,B,mut);section(s,c,C,mut)
    s.text(460,48,'А-А',7);s.text(700,48,'Б-Б',7);s.text(460,215,'В-В',7)
    s.vd(320,68,100,300,300,'16*')
    s.hd(100,300,350,322,322,'100' if mut!='wrong_length' else '101')
    s.hd(100,180,145,174,202,'40' if mut!='wrong_notch_position' else '41')
    s.hd(180,216,155,202,202,'18' if mut!='wrong_notch_width' else '19')
    s.hd(400,520,300,275,275,'60')
    s.hd(640,748,145,110,110,'54' if mut!='wrong_notch_depth' else '55')
    # Three actual transverse station labels, all viewed toward negative X.
    for x,label in ((140,'А'),(200,'Б'),(260,'В')):
        for y in (166,334):
            mark(s,(x,y),(-1,0),label,'wrong_cut' if mut=='wrong_cut' and label=='Б' else None,(228,166) if x==200 and y==166 else None)
    # Authentic enlarged left/right curl portions from station A-A, not a development.
    s.circle(400,98,18,L);s.leader((400,80),(374,60),(350,60),'Г',7,False)
    s.circle(520,94,22,L);s.line((520,72),(545,60),L);s.line((545,60),(570,60),L);s.text(557.5,56,'Д',7)
    s.text(650,238,'Г',7);s.text(669,238,'(5:1)',3.5)
    s.text(750,338,'Д',7);s.text(769,338,'(5:1)',3.5)
    fragment(s,a,D,(-37,-.5,-21,13),mut)
    fragment(s,a,E,(20,-.5,39,17),mut)
    s.leader(D((-34,6)),(650,285),(670,285),'R4' if mut!='wrong_radius' else 'R5',3.5)
    s.leader(E((36,8)),(750,400),(727,400),'R6',3.5)
    s.vd(704,305,315,695,695,'2' if mut!='wrong_thickness' else '3')
    # Authorial geometry table, no bend allowances or process claim.
    rows=[('Параметр','Кромка Г','Кромка Д'),('Внутренний радиус, мм','4','6'),('Наружный радиус*, мм','6','8'),('Угол дуги цилиндрической части','240°','230°'),('Зазор от торца к плоскости*, мм','6','9,857'),('Кромка','Непрерывная','С вырезом')]
    if mut=='wrong_angle':rows[3]=('Угол дуги цилиндрической части','240°','240°')
    if mut=='wrong_gap':rows[4]=('Зазор от торца к плоскости*, мм','6','0')
    table(s,[80,350,430,510],430,rows,'Геометрия открытых кромок')
    notes=['1. * Размеры для справок.','2. А-А, Б-Б, В-В — вынесенные сечения.',
           '3. Вырез на кромке Д глубиной 6 мм.','4. Материал, допуски, шероховатость,',
           '    технология, развертка и нагрузки не заданы.','5. Не для производства. Учебное задание.']
    if mut=='wrong_scope':notes[4]='    Развертка и технология утверждены.'
    for i,q in enumerate(notes):s.text(650,460+i*10,q,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0297',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0297.step',ROOT/'SPURV-0297.pdf')
