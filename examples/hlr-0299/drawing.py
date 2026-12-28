from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 180+2*q[0],165-2*q[1]
def T(q):return 180+2*q[0],300-2*q[1]
def A(q):return 460+2*q[0],110-2*q[1]
def B(q):return 460+2*q[0],240-2*q[1]
def C(q):return 705+2*q[0],240-2*q[1]
def D(q):return 460+5*(q[0]+19),420-5*q[1]
def E(q):return 705+5*(q[0]-26),420-5*q[1]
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
    # Thin break lines at two continuing material regions: flat and wall.
    x0,z0,x1,z1=box
    for q0,q1,vertical in [((x1,0),(x1,2),True),((x0+1,z1),(x0+3,z1),False)]:
        if not vertical:q0,q1=((-24,z1),(-22,z1)) if x0<0 else ((20,z1),(22,z1))
        q=[]
        for i in range(17):
            t=i/16;px,py=fn((q0[0]+t*(q1[0]-q0[0]),q0[1]+t*(q1[1]-q0[1])))
            v=.45*math.sin(2*math.pi*t);q.append((px+v,py) if vertical else (px,py+v))
        for a,b in zip(q,q[1:]):s.line(a,b,L)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0299 Панель с воротниками');s.rect(20,5,836,589,.60)
    model=read(step);f,t,a,b,c=views(model)
    outline(s,f,F);outline(s,t,T)
    section(s,a,A,mut);section(s,b,B,mut);section(s,c,C,mut)
    s.text(460,58,'А-А',7);s.text(460,188,'Б-Б',7);s.text(705,188,'В-В',7)
    for cx,cy,dx,dy in ((116,334,30,30),(236,272,45,22)):
        s.center((cx-dx,cy),(cx+dx,cy),anchors=[(cx,cy)]);s.center((cx,cy-dy),(cx,cy+dy),anchors=[(cx,cy)])
    s.hd(50,310,405,380,380,'130' if mut!='wrong_length' else '131')
    s.vd(28,220,380,50,50,'80')
    s.hd(50,116,420,380,334,'33' if mut!='wrong_circle_x' else '34')
    s.vd(75,334,380,116,50,'23' if mut!='wrong_circle_y' else '24')
    s.hd(50,236,300,300,272,'93' if mut!='wrong_stadium_x' else '94')
    s.vd(300,272,380,236,310,'54' if mut!='wrong_stadium_y' else '55')
    s.hd(204,268,242,272,272,'32' if mut!='wrong_stadium_length' else '31')
    s.hd(721,745,195,208,208,'12')
    th=math.pi/4;pt=T((-32+8*math.cos(th),-17+8*math.sin(th)))
    s.leader(pt,(150,318),(178,318),'⌀16' if mut!='wrong_circle_dia' else '⌀18',3.5)
    for y,l in ((334,'А'),(272,'Б')):
        for x in (43,317):mark(s,(x,y),(0,-1),l,mut if mut=='wrong_cut' and l=='Б' else None,(x,y+23) if l=='Б' else None)
    for y in (123,177):mark(s,(236,y),(-1,0),'В',None if mut!='reverse_C' else 'wrong_cut')
    s.vd(606,82,110,412,590,'14')
    s.vd(606,208,240,548,590,'16' if mut!='wrong_height' else '15')
    s.circle(422,100,16,L);s.leader((422,84),(441,72),(466,72),'Г',7,False)
    s.circle(757,228,18,L);s.line((757,210),(778,198),L);s.line((778,198),(802,198),L);s.text(790,194,'Д',7)
    s.text(460,348,'Г',7);s.text(479,348,'(5:1)',3.5)
    s.text(705,348,'Д',7);s.text(724,348,'(5:1)',3.5)
    fragment(s,a,D,(-25,-.3,-15,10),mut)
    fragment(s,c,E,(19,-.3,30,11),mut)
    th=-3*math.pi/4
    s.leader(D((-19+3*math.cos(th),5+3*math.sin(th))),(468,372),(497,372),'R3' if mut!='wrong_radius' else 'R4',3.5)
    s.leader(E((26+4*math.cos(th),6+4*math.sin(th))),(713,372),(742,372),'R4',3.5)
    s.vd(492,410,420,480,480,'2' if mut!='wrong_thickness' else '3')
    notes=['1. Продолговатое отверстие: две полуокружности','    R6; прямой участок 20 мм.',
           '2. Воротники открыты и раздельны.','3. Материал, допуски, шероховатость,',
           '    технология, развертка и нагрузки не заданы.','4. Не для производства. Учебное задание.']
    if mut=='false_closed':notes[2]='2. Один воротник закрыт.'
    for i,q in enumerate(notes):s.text(650,460+i*10,q,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0299',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0299.step',ROOT/'SPURV-0299.pdf')
