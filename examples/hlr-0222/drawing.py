"""One A1: four orthogonal views, actual A-A, indexed-flat table."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
def F(p):return (220+2*p[0],175-2*p[1])
def T(p):return (220+2*p[0],410-2*p[1])
def E(p):return (110+2*p[0],175-2*p[1])
def L(p):return (460+2*p[0],175-2*p[1])
def A(p):return (610+2*p[0],190-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,omit=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not omit:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def crosshair(s,c,r):
    x,y=c;s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def direct_vd(s,x,a,b,t):
    s.line((x,a),(x,b),.22);s.arrow(x,a,0,-1);s.arrow(x,b,0,1);s.dtext(x-1.8,(a+b)/2,t,True)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,e,l,a=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);outline(s,e,E);outline(s,l,L);section(s,a,A,mutation=='no_hatch')
    s.text(670,82,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7)
    for x in (207,353):mark(s,x,410,'А',1 if mutation=='reverse_section' else -1)
    # First-angle views: right end to left, left end to right, top below.
    crosshair(s,(110,175),72);crosshair(s,(460,175),72)
    s.center((211,175),(349,175));s.center((210,410),(350,410))
    # Non-redundant axial baseline dimensions; shared left extension.
    s.line((220,131),(220,41),.22)
    for x,y0,y,w in [(240,131,88,'10±0,1'),(252,119,79,'16±0,1'),(256,119,70,'18±0,1' if mutation!='wrong_torus_station' else '19±0,1'),(280,103,61,'30±0,1'),(308,115,52,'44±0,1'),(324,127,43,'52±0,1')]:
        s.line((x,y0),(x,y-2),.22);s.line((220,y),(x,y),.22);s.arrow(220,y,-1,0);s.arrow(x,y,1,0);s.dtext((220+x)/2,y-1.6,w)
    s.hd(220,340,270,219,223,'60±0,2' if mutation!='wrong_length' else '61±0,2')
    r=12/math.sqrt(2);tip=(256+r,107+r)
    s.leader(tip,(282,133),(315,133),'R6±0,1' if mutation!='wrong_torus_r' else 'R7±0,1')
    rough(s,(256+r,243-r),(280,255),'3,2' if mutation!='wrong_torus_ra' else '1,6')
    rough(s,(300,235),(312,255),'0,8' if mutation!='wrong_rolling_ra' else '1,6')
    # A-A: real diameters by actual section surfaces; axis deliberately interrupted around labels.
    for a0,b0 in [(600,609),(617,627),(635,638),(645,658),(665,680),(687,715),(722,740)]:
        s.center((a0,190),(b0,190))
    s.vd(589,146,234,610,610,'⌀44±0,1')
    direct_vd(s,616,164,216,'⌀26±0,1')
    direct_vd(s,634,170,210,'⌀20±0,05' if mutation!='wrong_bore' else '⌀20±0,1')
    direct_vd(s,644,134,246,'⌀56±0,1')
    direct_vd(s,664,118,262,'⌀72±0,1' if mutation!='wrong_flange' else '⌀73±0,1')
    direct_vd(s,686,130,250,'⌀60±0,1')
    direct_vd(s,721,162,218,'⌀28±0,1' if mutation!='wrong_right_bore' else '⌀29±0,1')
    s.vd(753,142,238,730,730,'⌀48±0,1')
    # Inner station dimensions, left counterbore and asymmetric conical step.
    s.line((610,216),(610,302),.22)
    s.line((620,216),(620,284),.22);s.line((603,282),(627,282),.22)
    s.arrow(610,282,1,0);s.arrow(620,282,-1,0);s.dtext(615,280.4,'5±0,1' if mutation!='wrong_cb_depth' else '6±0,1')
    s.line((678,210),(678,302),.22);s.line((610,300),(678,300),.22);s.arrow(610,300,-1,0);s.arrow(678,300,1,0);s.dtext(644,298.4,'34±0,1' if mutation!='wrong_inner_start' else '35±0,1')
    s.hd(690,730,282,218,218,'20±0,1' if mutation!='wrong_inner_end' else '21±0,1')
    # Interior Ra in end views, precisely assigned to the visible cylindrical ring.
    q=20/math.sqrt(2);rough(s,(460+q,175+q),(531,224),'1,6' if mutation!='wrong_bore_ra' else '3,2')
    q=28/math.sqrt(2);rough(s,(110+q,175+q),(164,242),'1,6')
    # Flats: actual near-end projected edges; explicit station/offset/direction table.
    s.leader((228,376),(198,351),(178,351),'Л1' if mutation!='swap_flat' else 'Л2')
    s.leader((228,440),(198,465),(178,465),'Л2' if mutation!='swap_flat' else 'Л1')
    q=42/math.sqrt(2);s.leader((110+q,175-q),(169,118),(192,118),'Л3')
    # Direction sketch is oriented as right end view: +Y right, +Z upward.
    s.line((85,281),(115,281),.22);s.arrow(115,281,1,0);s.text(122,283,'+Y',3.5)
    s.line((85,281),(85,256),.22);s.arrow(85,256,0,-1);s.text(81,252,'+Z',3.5)
    cols=(55,90,145,205,272,350);yy=516
    s.text(202,510,'Размеры лысок',4.2)
    rows=[('Поз.','Торец','Длина, мм','От оси, мм','Угол нормали'),
          ('Л1','левый','8±0,1','17±0,1','0°*'),
          ('Л2','левый','8±0,1','15±0,1','180°±1°'),
          ('Л3','правый','6±0,1','21±0,1','45°±1°')]
    if mutation=='wrong_flat_offset':rows[2]=('Л2','левый','8±0,1','16±0,1','180°±1°')
    if mutation=='wrong_flat_angle':rows[3]=('Л3','правый','6±0,1','21±0,1','40°±1°')
    for x in cols:s.line((x,yy),(x,yy+40),.35)
    for j in range(5):s.line((55,yy+j*10),(350,yy+j*10),.35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+7+10*i,q,3.5)
    # Exact reference cone angles and local finish of three uniquely named flats.
    notes=['1. X от левого торца. R6 сопрягает Ø56','    с торцевой плоскостью бурта касательно.',
           '2. Нормаль Л1 — +Y. Угол нормали от +Y к +Z.',
           '    Длина лысок от указанного торца.',
           '3. * Справочные размеры; углы образующих к оси',
           "    (до 1'): X10–16: 45°; X44–52: 36°52'; X34–40: 33°41'.",
           '4. Ra 3,2 — все три лыски; остальные','    поверхности — по общему Ra.',
           '5. Учебный лист. Не для производства.']
    if mutation=='wrong_cone_ref':notes[5]="    (до 1'): X10–16: 45°; X44–52: 36°52'; X34–40: 35°41'."
    for i,line in enumerate(notes):s.text(652,455+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0222.step',ROOT/'SPURV-0222.pdf')
