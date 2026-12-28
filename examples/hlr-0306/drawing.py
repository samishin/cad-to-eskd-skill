from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 150+2*q[0],130-2*q[1]
def T(q):return 150+2*q[0],300-2*q[1]
def Uv(q):return 440+2*q[0],300-2*q[1]
def A(q):return 440+2*q[0],130-2*q[1]
def B(q):return 700+2*q[0],130-2*q[1]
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
def rad(a,b,phi):
    q=math.radians(phi);return 1/math.sqrt((math.cos(q)/a)**2+(math.sin(q)/b)**2)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0306 Диск профильный');s.rect(20,5,836,589,.60)
    model=read(step);f,t,u,a,b=views(model)
    outline(s,f,F);outline(s,t,T);outline(s,u,Uv);section(s,a,A,mut);section(s,b,B,mut)
    s.text(440,60,'А-А',7);s.text(700,60,'Б-Б',7)
    s.text(150,194,'Верхний торец',5);s.text(440,188,'Г',7);s.text(440,425,'Нижний торец',3.3)
    # View direction for the displaced lower-end view.
    s.line((270,166),(270,152),L);w=5.5*math.tan(math.radians(17.5));s.poly([(270,152),(270-w,157.5),(270+w,157.5)],fill=1);s.text(279,163,'Г',7)
    s.center((150,72),(150,138))
    # Coordinate origin is the cylindrical bore axis. Lower view Y is inverted by projection.
    for cx in (150,440):
        s.center((cx-98,300),(cx+98,300),anchors=[(cx,300)]);s.center((cx,202),(cx,398),anchors=[(cx,300)])
    s.text(268,307,'+X',3.3);s.text(158,205,'+Y',3.3)
    s.text(544,300,'+X',3.3);s.text(429,414,'+Y',3.3)
    # Centre addresses K1/K2 are small cross marks, explicitly referenced by two opposed-view tables.
    for fn,xy,l,el,end in ((T,(-3,2),'К1',(115,282),(96,282)),(Uv,(4,2),'К2',(469,322),(493,322))):
        x,y=fn(xy);s.line((x-2,y),(x+2,y),L);s.line((x,y-2),(x,y+2),L)
        s.leader((x,y),el,end,l,3.5,False)
    s.hd(58,242,150,130,130,'⌀92' if mut!='wrong_dia' else '⌀93')
    s.vd(42,82,130,58,58,'24')
    # Through bore actual circular leader; independent from both track centres.
    th=-math.pi/4;pt=T((8*math.cos(th),8*math.sin(th)))
    s.leader(pt,(185,359),(210,359),'⌀16' if mut!='wrong_bore' else '⌀17',3.5)
    # A-A through the actual top track center y=2, B-B through bottom center X=4.
    for x in (50,250):mark(s,(x,296),(0,-1),'А',mut if mut=='wrong_cut' else None)
    for y in (198,402):mark(s,(448,y),(-1,0),'Б',None if mut!='reverse_B' else 'wrong_cut')
    c0=12*math.sqrt(2);xi=-3+c0+10;xo=-3+c0+14
    s.hd(A((xi,24))[0],A((xo,24))[0],70,82,82,'4' if mut!='wrong_top_width' else '5',short=True)
    s.vd(548,82,94,A((xo,24))[0],A((xo,18))[0],'6')
    ri,ro=rad(28,16,60),rad(35,25,60);yi=-2+ri;yo=-2+ro
    s.hd(B((yi,0))[0],B((yo,0))[0],150,130,130,(f'{ro-ri:.3f}'.replace('.',',')+'*') if mut!='wrong_bottom_width' else '8,000*')
    s.vd(805,116,130,B((yo,7))[0],B((yo,0))[0],'7' if mut!='wrong_depth' else '8')
    # Actual geometry tables, not a normative cam law or working motion.
    rows=[('Параметр','К1 верхний','К2 нижний'),('Координата X центра, мм','-3','4'),('Координата Y центра, мм','2','-2'),('Профиль','4 дуги, 90°','2 эллипса'),('Малые радиусы, мм (внутр./наруж.)','10 / 14','—'),('Большие радиусы, мм (внутр./наруж.)','34 / 38','—'),('Большие полуоси, мм (внутр./наруж.)','—','28 / 35'),('Малые полуоси, мм (внутр./наруж.)','—','16 / 25'),('Угол большой оси к +X','—','30°'),('Глубина дорожки, мм','6','7')]
    if mut=='swap_table':rows[1]=('Координата X центра, мм','4','-3')
    if mut=='false_curve':rows[3]=('Профиль','4 дуги, 90°','Окружности')
    table(s,[560,700,758,815],246,rows,'Геометрия двух авторских дорожек')
    # Radial widths on the actual ellipse rays in its own local frame.
    rr=[('Угол луча от большой оси','Ширина*, мм')]+[(f'{phi}°',f'{rad(35,25,phi)-rad(28,16,phi):.3f}'.replace('.',',')) for phi in (0,30,60,90)]
    if mut=='wrong_station':rr[3]=('60°','7,000')
    table(s,[560,710,815],365,rr,'К2 — радиальные ширины, не нормальные')
    notes=['1. * Размеры для справок.','2. К1: центры малых дуг (±c,0); больших (0,±c),','    c=12, умноженное на корень из 2, мм.',
           '3. К2: угол отсчитывается от +X к +Y.','4. Осевой промежуток между донными','    плоскостями дорожек* 11 мм.','5. Материал, допуски, шероховатость,','    кинематика и нагрузки не заданы.','6. Не для производства. Учебное задание.']
    if mut=='false_function':notes[7]='    Рабочая кинематика и нагрузки утверждены.'
    for i,q in enumerate(notes):s.text(648,444+i*10,q,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0306',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0306.step',ROOT/'SPURV-0306.pdf')
