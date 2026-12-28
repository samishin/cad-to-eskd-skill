from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 80+2*q[0],100-2*q[1]
def Lf(q):return 130+2*q[0],320-2*q[1]
def B(q):return 590+2*q[0],100-2*q[1]
def A(q):return 350+2*q[0],100-2*q[1]
def Rf(q):return 330+2*q[0],320-2*q[1]
def C(q):return 570+2*q[0],320-2*q[1]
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
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0290 Вал ступенчатый');s.rect(20,5,836,589,.60)
    model=read(step);f,l,r,a,b,c=views(model)
    outline(s,f,F);outline(s,l,Lf);outline(s,r,Rf)
    section(s,a,A,mut);section(s,b,B,mut);section(s,c,C,mut)
    s.center((70,100),(254,100));s.center((340,100),(524,100));s.center((580,92),(634,92),anchors=[(590,92),(626,92)])
    for cx in (130,330,570):
        s.center((cx-55,320),(cx+55,320),anchors=[(cx,320)]);s.center((cx,265),(cx,375),anchors=[(cx,320)])
    s.center((110,332),(134,332),anchors=[(122,332)]);s.center((122,320),(122,344),anchors=[(122,332)])
    s.hd(80,244,170,136,128,'82*' if mut!='wrong_length' else '83*')
    s.hd(80,136,184,136,136,'28')
    s.hd(136,200,184,136,148,'32')
    s.hd(200,244,184,148,128,'22')
    s.hd(196,244,200,103,103,'24')
    s.vd(56,64,136,80,80,'⌀36')
    s.vd(320,60,140,406,406,'⌀40')
    s.vd(530,52,148,470,470,'⌀48')
    s.vd(548,72,128,514,514,'⌀28')
    s.hd(590,626,174,99,99,'18' if mut!='wrong_depth' else '19')
    s.text(432,38,'А-А',7);s.text(672,38,'Б-Б',7);s.text(570,252,'В-В',7)
    # A and B axial planes have independent actual Z coordinates. The C plane is transverse.
    for x in (270,390):mark(s,(x,320),(0,1),'А',mut if mut=='wrong_cut' else None)
    for x in (70,190):mark(s,(x,332),(0,1),'Б',None if mut!='reverse_B' else 'wrong_cut')
    for y in (42,158):mark(s,(224,y),(-1,0),'В',None if mut!='reverse_C' else 'wrong_cut',(238,151) if y==158 else None)
    # Hole centre and diameter on left-end view; right-end silhouette is independent.
    s.hd(122,130,390,332,320,'4' if mut!='wrong_hole_y' else '5',short=True)
    s.vd(60,320,332,130,122,'6' if mut!='wrong_hole_z' else '5')
    s.leader((129,332),(166,372),(190,372),'⌀7' if mut!='wrong_hole_dia' else '⌀8',3.5)
    y0=320+2*math.sqrt((24-(72-60)*10/22)**2-1.5**2)
    s.hd(567,573,390,y0,y0,'3' if mut!='wrong_slot' else '4',short=True)
    # Signed eccentricity from end view, not centre axis or supposed fit.
    notes=['1. * Размеры для справок.','2. Полуугол конической поверхности* 24,444°.',
           '3. Разрез Б-Б проходит через ось глухого','    отверстия. Разрез А-А — через ось вала.',
           '4. В-В — полный разрез через щель.','5. Посадки, допуски, шероховатость, материал','    и рабочие требования не установлены.','6. Не для производства. Учебное задание.']
    if mut=='wrong_scope':notes[2]='3. Отверстие соосно валу.'
    for i,q in enumerate(notes):s.text(650,430+i*10,q,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation='СПУРВ.0290',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0290.step',ROOT/'SPURV-0290.pdf')
