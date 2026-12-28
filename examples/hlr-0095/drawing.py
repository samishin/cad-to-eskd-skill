"""One A2. Authentic HLR, longitudinal cut through opposed roots, enlarged exact end profile."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(145+2*p[0],128-2*p[1])
def T(p):return(145+2*p[0],263-2*p[1])
def A(p):return(430+2*p[0],130-2*p[1])
def D(p):return(442+10*(p[0]-18.5),256-10*p[1])
def is_root(row):return len(row)>2 and all(abs(math.hypot(*p)-21)<1e-4 for p in row)
def outline(s,g,fn,end=False,mutation=None):
    for line in g['sharp']+g['silhouette']:
        w=.22 if end and is_root(line) and mutation!='root_thick' else .6
        if mutation=='missing_root' and end and is_root(line):continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),w)
def cut(s,g,fn,mutation=None):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if mutation=='wrong_hatch':
        p=[fn(q) for q in [(-10,10),(10,10),(10,30),(-10,30)]]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],fn)
def trace(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0095','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def frame(s,x,y,value,tip,bend,kind='perp',mutation=None):
    s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7),.24);s.line((x+22,y),(x+22,y+7),.24)
    if kind=='perp':
        s.line((x+1.5,y+5.4),(x+5.5,y+5.4),.25);s.line((x+3.5,y+1.6),(x+3.5,y+5.4),.25)
    else:
        s.line((x+1.6,y+5.4),(x+5.5,y+1.6),.25);s.arrow(x+5.5,y+1.6,.707,-.707)
    s.text(x+14.5,y+5.4,value,3.3);s.text(x+25.5,y+5.4,'А' if mutation!='wrong_datum' else 'Б',3.5)
    s.line((x,y+3.5),bend,.22);s.line(bend,tip,.22);v=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*v);s.arrow(*tip,v[0]/n,v[1]/n)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0095 - Втулка шлицевая ступенчатая')
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,t,T,end=True,mutation=mutation);cut(s,a,A,mutation)
    # Main elevation, shoulder and external seat with exact h6 limit.
    s.hd(95,195,19,34,34,'⌀50h6' if mutation!='wrong_fit' else '⌀50h7',dev=('','(-0,016)' if mutation!='wrong_fit_limit' else '(-0,025)'))
    s.vd(57,32,128,95,84,'48±0,1')
    s.vd(232,92,128,209,206,'18±0,05' if mutation!='wrong_shoulder' else '19±0,05')
    s.hd(81,209,150,125,125,'⌀64±0,1')
    s.center((145,27),(145,143),anchors=[(145,76)])
    s.leader(F((24.5,47.5)),(218,28),(266,28),'1±0,1×45°' if mutation!='wrong_chamfer' else '2±0,1×45°')
    s.leader(F((-31.25,.75)),(66,144),(29,144),'1,5±0,1×45°')
    # Datum axis A is associated with diameter of actual external journal,
    # via extension of its dimension line, not arbitrary tooth or face.
    s.line((195,19),(215,19),.22);x,y=211,19
    s.poly([(x,y),(x-1.6,y-3),(x+1.6,y-3)],fill=1);s.line((x,y-3),(x,y-7),.22);s.rect(x-4,y-12,x+4,y-7,.24);s.text(x,y-8.2,'А',3.5)
    # A-A through actual opposed roots: longitudinal hatch ends on root lines.
    s.text(430,13,'А-А',4 if mutation=='small_label' else 7)
    s.hd(388,472,24,34,34,'⌀42',dev=('+0,05','') if mutation!='wrong_root_tol' else ('+0,1',''))
    s.center((430,29),(430,135),anchors=[(430,82)])
    # True journal surface Ra0,8 and face of shoulder; both associated with model.
    rough_lead(s,A((-25,35)),(350,55),'0,8')
    frame(s,510,84,'0,03',A((28,18)),(501,88),'perp',mutation)
    frame(s,510,120,'0,04',A((32,8)),(502,122),'runout',mutation)
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    # End view full physical tooth profile, including true root arcs (thin).
    c=(145,263);s.center((74,263),(216,263),anchors=[c]);s.center((145,192),(145,334),anchors=[c])
    for deg in (45,135):
        a0=math.radians(deg);u=(math.cos(a0),-math.sin(a0))
        s.center((c[0]-47*u[0],c[1]-47*u[1]),(c[0]+47*u[0],c[1]+47*u[1]),anchors=[c])
    for x in (70,235):trace(s,x,263,'А',1 if mutation=='reverse_cut' else -1)
    # Diameter of the actual circular land arcs along 22.5° (between roots).
    deg=22.5;q=math.radians(deg);u=(math.cos(q),-math.sin(q));n=(u[1],-u[0])
    r=32;a0=(c[0]-r*u[0],c[1]-r*u[1]);a1=(c[0]+r*u[0],c[1]+r*u[1])
    s.line(a0,a1,.22);s.arrow(*a0,-u[0],-u[1]);s.arrow(*a1,*u)
    loc=(c[0]+22*u[0]+2.1*n[0],c[1]+22*u[1]+2.1*n[1])
    s.c.saveState();s.c.translate(*s.p(*loc));s.c.rotate(deg)
    s.dtext(0,420,'⌀32',dev=('+0,025','') if mutation!='wrong_land_tol' else ('+0,04',''))
    s.c.restoreState()
    # Angular pitch between adjacent true slot axes; value explicit, not eight
    # closed-chain repeated sizes. Draw arc and radial extension lines.
    r=76
    for theta in (0,45):
        a0=math.radians(theta);u=(math.cos(a0),-math.sin(a0));s.line((145+65*u[0],263+65*u[1]),(145+79*u[0],263+79*u[1]),.22)
    s.arc(145,263,73 if mutation=='wrong_angle_radius' else r,0,45,.22)
    s.arrow(145+r,263,0,-1 if mutation=='wrong_angle_arrow' else 1)
    s.arrow(145+r/math.sqrt(2),263-r/math.sqrt(2),-1/math.sqrt(2),-1/math.sqrt(2))
    loc=(145+79.5*math.cos(math.radians(22.5)),263-79.5*math.sin(math.radians(22.5)))
    s.c.saveState();s.c.translate(*s.p(*loc));s.c.rotate(-67.5)
    s.text(0,420,"45°±15'" if mutation!='wrong_angle' else "40°±15'",3.5);s.c.restoreState()
    # True enlarged end profile. Source circle indicates location, not imaginary
    # feature geometry; clip expanded HLR instead of drawing a generic tooth.
    s.circle(182,263,9.2,.22);s.line((189,269),(229,287),.22);s.line((229,287),(253,287),.22);s.text(241,285,'В',7)
    s.text(442,193,'В (10:1)',7)
    s.c.saveState();clip=s.c.beginPath();clip.circle(*s.p(442,256),46*U);s.c.clipPath(clip,stroke=0,fill=0)
    outline(s,t,D,end=True,mutation=mutation);s.c.restoreState()
    # Width between two actual parallel flanks. Extensions anchor actual
    # root/flank intersection at radius sqrt(21²-2.5²), not nominal end guesses.
    x=442+10*(math.sqrt(21**2-2.5**2)-18.5);s.vd(502,231,281,x+2 if mutation=='wrong_width_address' else x,x,'5',dev=('+0,04','') if mutation!='wrong_width_tol' else ('+0,08',''))
    # Ra addresses on physical flat flank and circular root of same groove.
    rough_lead(s,D((18.5,2.5)),(420,215),'1,6')
    rough_lead(s,D((21,0)),(432,248),'3,2')
    s.text(440,311,'8 одинаковых сквозных пазов',3.5)
    # Technically meaningful explicit author requirements. Do not invent a
    # ГОСТ 1139 designation, centering class or mating shaft geometry.
    for y,tt in [(318,'1. Профиль нестандартный; показаны все зубья и впадины.'),
                 (325,'2. Ra 1,6 - боковые грани пазов; Ra 3,2 - впадины и вершины.'),
                 (332,'3. Общие допуски по ГОСТ 30893.1-2002 - m.'),
                 (339,'4. Кромки пазов притупить до 0,2 мм. Термообработка не задана.'),
                 (346,'5. Центрирование шлицев и сопряжённая посадка не назначены.'),
                 (353,'6. Учебное задание. Не для производства.')]:
        s.text(404,y,tt,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Втулка шлицевая ступенчатая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0095.step',ROOT/'SPURV-0095.pdf')
