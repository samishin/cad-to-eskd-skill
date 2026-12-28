from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 155+2*q[0],100-2*q[1]
def T(q):return 155+2*q[0],260-2*q[1]
def B(q):return 435+2*q[0],230-2*q[1]
def A(q):return 435+2*q[0],100-2*q[1]
def D(q):return 460+5*q[0],395-5*q[1]
def C(q):return 690+2*q[0],230-2*q[1]
def E(q):return 690+5*q[0],395-5*q[1]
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
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0285 Диск профильный');s.rect(20,5,836,589,.60)
    model=read(step);f,t,a,b,c=views(model)
    outline(s,f,F);outline(s,t,T)
    section(s,a,A,mut);section(s,b,B,mut);section(s,c,C,mut)
    s.center((155,48),(155,110));s.center((435,48),(435,110))
    s.center((50,260),(260,260),anchors=[(155,260)]);s.center((155,155),(155,365),anchors=[(155,260)])
    s.hd(59,251,123,100,100,'⌀96' if mut!='wrong_dia' else '⌀95')
    s.hd(415,455,125,100,100,'⌀20')
    s.vd(325,84,100,369,339,'8')
    s.vd(545,76,100,531,531,'12')
    s.vd(558,72,100,491,531,'14')
    # Actual cutting planes in top: y=0, x=40, x=22.
    s.text(435,40,'А-А',7);s.text(435,164,'Б-Б',7);s.text(690,164,'В-В',7)
    for x in (51,259):mark(s,(x,260),(0,-1),'А',mut)
    for x,l in ((235,'Б'),(199,'В')):
        for y in (151,369):mark(s,(x,y),(-1,0),l,mut if mut=='wrong_cut' and l=='Б' else None)
    # Detail marker circles, true local section windows at X=40/X=22.
    s.circle(435,193,23,L);s.leader((458,193),(482,174),(505,174),'Г',7,False)
    s.circle(690,195,17,L);s.line((707,195),(733,174),L);s.line((733,174),(756,174),L);s.text(744.5,170,'Д',7)
    s.text(460,282,'Г',7);s.text(479,282,'(5:1)',3.5)
    s.text(690,282,'Д',7);s.text(709,282,'(5:1)',3.5)
    fragment(s,b,D,(-11,11,11,22),mut)
    fragment(s,c,E,(-8,13,8,21),mut)
    # Slope identifiers address the actual central sloped line at x_local=0.
    s.leader(D((0,18.5)),(500,287),(530,287),'К1',4,False)
    s.leader(E((0,17.5)),(730,286),(760,286),'К2',4,False)
    # Clean authorial profile data table; neither gear table nor nominal gearing.
    rows=[('Параметр','К1 (наружный)','К2 (внутренний)'),('Число выступов','8','6'),('Угловой шаг','45°','60°'),('Угловая ширина','24°','30°'),('Диаметры границ пояса, мм','68 / 90','34 / 54'),('Высота опорной поверхности, мм','12','14'),('Высота в середине склона, мм','18,5','17,5'),('Наклон к плоскости основания*','10,204°','15,642°'),('Направление в разрезе','Возрастание','Убывание')]
    if mut=='wrong_pitch':rows[2]=('Угловой шаг','40°','60°')
    if mut=='swap_slopes':rows[7]=('Наклон к плоскости основания*','15,642°','10,204°')
    if mut=='wrong_count':rows[1]=('Число выступов','6','6')
    table(s,[300,490,560,630],376,rows,'Геометрия авторских торцевых поясов')
    # Annular groove diameter witnesses from actual axial section.
    s.hd(379,491,141,84,84,'⌀56')
    s.hd(369,501,153,84,84,'⌀66')
    notes=['1. Авторский профиль, не нормативное зацепление.','2. Склоны К1, К2 — плоские.','3. * Углы для справок.','4. Материал, допуски, шероховатость,','    технология и рабочие свойства не заданы.','5. Не для производства. Учебное задание.']
    if mut=='wrong_scope':notes[0]='1. Нормативное зубчатое зацепление.'
    for i,q in enumerate(notes):s.text(648,446+i*10,q,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0285',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0285.step',ROOT/'SPURV-0285.pdf')
