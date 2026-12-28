from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 160+2*q[0],113-2*q[1]
def E(q):return 85+2*q[0],113-2*q[1]
def A(q):return 160+2*q[0],260-2*q[1]
def B(q):return 470+2*q[0],200-2*q[1]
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
    outline(s,g['full'],fn)
def mark(s,q,d,label,mut):
    x,y=q;dx,dy=d
    if mut=='wrong_cut':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-dx*12,y-dy*12),(x,y),L);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1);s.text(x-dx*18,y-dy*18,label,7)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('СПУРВ.0310 Вал с плоской гранью');s.rect(20,5,589,415,.60)
    model=read(step);f,e,a,b=views(model)
    outline(s,f,F);outline(s,e,E);section(s,a,A,mut);section(s,b,B,mut)
    s.text(240,191,'А-А',7);s.text(470,129,'Б-Б',7)
    for fn in (F,A):s.center(fn((-5,0)),fn((85,0)))
    for fn in (E,B):
        s.center(fn((-31,0)),fn((26.5 if fn is E else 31,0)),anchors=[fn((0,0))]);s.center(fn((0,-31)),fn((0,31)),anchors=[fn((0,0))])
    # Whole length and one open axial chain: right journal length follows from total.
    s.hd(160,320,181,141,137,'80' if mut!='wrong_length' else '81')
    s.hd(160,180,37,85,79,'10')
    s.hd(180,192,37,79,79,'6' if mut!='wrong_ring_width' else '8')
    s.hd(192,210,37,79,73,'9')
    s.hd(210,270,37,73,73,'30' if mut!='wrong_band' else '31')
    # Cylinder diameters: distinct exact surface addresses.
    s.vd(145,85,141,160,160,'⌀28' if mut!='wrong_left_dia' else '⌀29')
    s.vd(338,89,137,320,320,'⌀24' if mut!='swap_right' else '⌀34')
    s.vd(144,226,294,180,180,'⌀34' if mut!='swap_ring' else '⌀24')
    # Real full cuts: A-A is X=0 looking +X; B-B is Z=40 looking -Z.
    for q in ((151,113),(329,113)):mark(s,q,(0,-1),'А',mut)
    for q in ((240,57),(240,169)):mark(s,q,(-1,0),'Б','wrong_cut' if mut=='wrong_cut_B' else None)
    # Sphere center address, independent of start and end faces. Mark its transverse axis.
    s.center((240,214),(240,313),anchors=[(240,260)])
    s.hd(160,240,198,232,214,'40' if mut!='wrong_sphere_center' else '41')
    # Explicit sphere character with full word, arrow to actual uncut spherical lower arc.
    z=43;sy=-math.sqrt(25**2-(z-40)**2);tip=A((z,sy))
    if mut=='wrong_sphere_address':tip=A((65,-12))
    s.leader(tip,(270,332),(333,332),'Сфера ⌀50' if mut!='wrong_sphere' else 'Сфера ⌀49',3.5)
    # B-B is a true clipped circle cross section. The offset is from axis to the plane.
    s.hd(434,470,143,165.301,150,'18' if mut!='wrong_flat_offset' else '19')
    notes=['1. Размеры задают только учебную номинальную','    геометрию: сфера и одна отдельная плоская грань.','2. Материал, посадки, допуски, шероховатость,','    технология и рабочая нагрузка не заданы.','3. Не для производства. Учебное задание.']
    if mut=='false_authority':notes[3]='    Рабочая нагрузка утверждена.'
    for i,q in enumerate(notes):s.text(353,291+i*8,q,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А2',designation='СПУРВ.0310',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0310.step',ROOT/'SPURV-0310.pdf')
