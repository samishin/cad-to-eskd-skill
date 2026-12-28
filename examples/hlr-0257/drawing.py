from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 150+2*q[0],180-2*q[1]
def T(q):return 150+2*q[0],350-2*q[1]
def A(q):return 410+2*q[0],180-2*q[1]
def B(q):return 660+2*q[0],180-2*q[1]
def D(q):return 410+5*(q[0]-15),350-5*(q[1]-60)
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
    if mut=='wrong_cut' and label=='Б':dx,dy=-dx,-dy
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
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0257 Корпус-колокол');s.rect(20,5,836,589,.60)
    model=cq.importers.importStep(str(step)).val();f,t,a,b=views(model);outline(s,f,F);outline(s,t,T);section(s,a,A,mut);section(s,b,B,mut)
    s.center((150,40),(150,190));s.center((410,40),(410,154));s.center((410,165),(410,190));s.center((660,40),(660,190))
    s.center((40,350),(260,350),anchors=[(150,350)]);s.center((150,240),(150,460),anchors=[(150,350)])
    s.circle(150,350,88,.30,[7,1.3,1,1.3])
    s.hd(70,230,200,180,180,'⌀80');s.hd(50,250,227,132,132,'⌀100' if mut!='wrong_dia' else '⌀101')
    s.hd(114,186,35,50,50,'⌀36')
    s.vd(35,132,180,50,70,'24');s.vd(265,50,180,186,230,'65');s.vd(280,122,132,250,250,'5')
    s.hd(334,486,35,122,122,'⌀76')
    s.hd(338,482,211,180,180,'⌀72')
    s.hd(342,478,162,136,136,'⌀68' if mut!='wrong_inner' else '⌀69')
    s.hd(378,442,16,60,60,'⌀32')
    s.vd(525,136,180,478,482,'22')
    s.hd(630,690,35,50,50,'⌀30')
    s.vd(777,60,180,692,732,'60')
    s.text(415,27,'А-А',7);s.text(660,17,'Б-Б',7)
    for (x,y) in ((39,350),(261,350)):mark(s,(x,y),(0,-1),'А',mut)
    c=math.sqrt(.5)
    for sign in (-1,1):mark(s,(150+sign*111*c,350-sign*111*c),(-c,-c),'Б',mut)
    s.leader((156,262),(205,239),(275,239),'4 отв. ⌀6 на ⌀88' if mut!='wrong_holes' else '4 отв. ⌀7 на ⌀88',3.5)
    # Actual enlarged removed section, clipped to local upper wall; no fabricated radial profile.
    s.c.setLineWidth(L*U);s.c.roundRect(*s.p(684,70),24*U,24*U,4*U,stroke=1,fill=0)
    s.leader((705,49),(720,35),(737,35),'В',7,False)
    s.text(425,304,'В',7);s.text(443,304,'(5:1)',3.5)
    if mut!='detail_missing':
        for row in b['section']:
            for q,r in zip(row,row[1:]):
                z=clipseg(q,r,(13,57,25,66))
                if z:s.line(D(z[0]),D(z[1]),.6)
        # Actual truncated material interval at z=57: outer and inner analytical intersections.
        lo=34+(16-34)*(57-29)/(60-29);hi=38+(18-38)*(57-29)/(65-29)
        p0,p1=D((lo,57)),D((hi,57));w=[]
        for i in range(41):
            u=i/40;w.append((p0[0]+u*(p1[0]-p0[0]),p0[1]+.7*math.sin(4*math.pi*u)))
        # Clip hatch to actual section envelope and actual local wavy boundary.
        p=s.c.beginPath();poly=w+[D((18,65)),D((15,65)),D((15,60)),D((16,60))]
        p.moveTo(*s.p(*poly[0]))
        for pt in poly[1:]:p.lineTo(*s.p(*pt))
        p.close();s.c.saveState();s.c.clipPath(p,stroke=0,fill=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),L)
        s.c.restoreState()
        for q,r in zip(w,w[1:]):s.line(q,r,L)
    notes=['1. Материал, шероховатость и предельные','    отклонения не заданы.','2. Отверстия на делительной окружности равномерно,','    через 90°.','3. Не для производства. Учебное задание.']
    if mut=='wrong_pitch':notes[3]='    через 60°.'
    for i,q in enumerate(notes):s.text(652,490+i*7,q,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0257',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0257.step',ROOT/'SPURV-0257.pdf')
