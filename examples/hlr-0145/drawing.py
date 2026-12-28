"""One A2 with three real HLR views, oblique axial cut and removed slot section."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
def F(p):return (65+2*p[0],95-2*p[1])
def T(p):return (65+2*p[0],208-2*p[1])
def E(p):return (365+2*p[0],92-2*p[1])
def A(p):return (345+2*p[0],218-2*p[1])
def B(p):return (510+2*p[0],92-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True,full=False):
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop]
        if hatch:
            path=s.path(p);s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
            for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
            s.c.restoreState()
        if not full:s.poly(p,.6)
    if full:projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*n[0],q[1]-9*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,end,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0145 - Вал с косым каналом')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T);projection(s,end,E)
    cut(s,a,A,hatch=mutation!='no_hatch',full=True)
    cut(s,b,B,hatch=True,full=mutation=='wrong_section_type')
    s.text(441,167,'А-А',3.5 if mutation=='small_label' else 7)
    s.text(510,40,'Б-Б' if mutation!='wrong_label' else 'А-А',7);s.text(365,40,'В',7)
    # Displaced view from left; three shaft axes.
    s.line((37,95),(53,95),.22);s.arrow(53,95,1,0);s.text(39,90,'В',7)
    for fn in (T,A):s.center(fn((-5,0)),fn((101,0)),anchors=[fn((0,0)),fn((96,0))])
    for a0,b0 in ((-5,20),(26,56),(62,101)):s.center(F((a0,0)),F((b0,0)))
    s.center((335,92),(395,92),anchors=[(365,92)]);s.center((365,62),(365,122),anchors=[(365,92)])
    if mutation!='missing_axis':s.center((490,92),(530,92),anchors=[(510,92)])
    s.center((510,72),(510,112),anchors=[(510,92)])
    # Plane A-A passes through the oblique bore and longitudinal shaft axis.
    p=math.radians(35 if mutation!='wrong_cut_phase' else 40)
    u=(-math.cos(p),-math.sin(p));n=(-math.sin(p),math.cos(p))
    for k in (-1,1):
        q=(365+k*32*u[0],92+k*32*u[1]);mark(s,q,u,n,'А')
    for y in (58,130):mark(s,(237,y),(0,1),(-1,0),'Б')
    # Overall derived reference dimension; axial boundaries separately defined by table.
    s.hd(65,257,45,79,81,'96*' if mutation!='wrong_length' else '95*')
    # Diameter of bearing necks in direct axial views, width across flats in displaced view.
    for x,y1,y2,txt in ((114,71,119,'⌀24±0,1'),(185,75,115,'⌀20±0,1')):
        s.line((x,y1),(x,y2),.22);s.arrow(x,y1,0,-1);s.arrow(x,y2,0,1);s.dtext(x-1.8,95,txt,True)
    s.vd(274,81,109,257,257,'⌀14±0,1')
    # B-B shows open rectangular slot cross section. Width, floor and total diameter.
    s.hd(506,514,65,83,83,'4±0,1' if mutation!='wrong_slot_width' else '5±0,1')
    s.vd(538,83,92,514,510,'4,5±0,1' if mutation!='wrong_floor' else '4±0,1')
    # Bore axis in A-A is inclined by 20° from the transverse plane.
    a0=math.radians(20);dx=math.sin(a0);dy=math.cos(a0);center=A((56,0))
    q1=A((56-13*dx,-13*dy));q2=A((56+13*dx,13*dy))
    if mutation!='missing_bore_axis':s.center(q1,q2,anchors=[center])
    # Diameter normal to the measured drill axis using two arrowheads on actual cut walls.
    normal=(math.cos(a0),-math.sin(a0));lo=(56-2.5*normal[0],2.5*math.sin(a0));hi=(56+2.5*normal[0],-2.5*math.sin(a0))
    l,r=A(lo),A(hi)
    u=(r[0]-l[0],r[1]-l[1]);m=math.hypot(*u);u=(u[0]/m,u[1]/m)
    s.line(l,r,.22);s.arrow(*l,-u[0],-u[1]);s.arrow(*r,*u)
    s.leader(((l[0]+r[0])/2,(l[1]+r[1])/2),(472,255),(516,255),'⌀5±0,1' if mutation!='wrong_bore_dia' else '⌀6±0,1',3.5,arrow=False)
    # Table defines all axial coordinates and the phase of the hexagon.
    s.text(163,271,'Осевые координаты участков',4.2)
    cols=[32,76,122,168,216,272,310];y0=277
    for x in cols:s.line((x,y0),(x,y0+50),.55 if x in (cols[0],cols[-1]) else .24)
    for i in range(6):s.line((cols[0],y0+10*i),(cols[-1],y0+10*i),.55 if i in (0,5) else .24)
    rows=[('Участок','X1, мм','X2, мм','⌀, мм','S, мм','φ, град'),('Шестигр.','0','18','—','16' if mutation!='wrong_hex' else '17','0'),('Шейка 1','18','40','24*','—','—'),('Шейка 2','40','74','20*','—','—'),('Шейка 3','74','96','14*','—','—')]
    if mutation=='wrong_shoulder':rows[2]=('Шейка 1','18','41','24*','—','—')
    if mutation=='wrong_hex_phase':rows[1]=('Шестигр.','0','18','—','16','5')
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(32,338,'Канал: X центра 56 мм; наклон 20° к поперечной плоскости.' if mutation!='wrong_inclination' else 'Канал: X центра 56 мм; наклон 23° к поперечной плоскости.',3.5,False)
    s.text(32,346,'Азимут 35° от +Y к +Z для вектора канала с +X.' if mutation!='wrong_azimuth' else 'Азимут 40° от +Y к +Z для вектора канала с +X.',3.5,False)
    s.text(32,354,'Паз +Z: X от 80 до 96 мм; симметричен относительно Y=0.' if mutation!='wrong_slot_start' else 'Паз +Z: X от 81 до 96 мм; симметричен относительно Y=0.',3.5,False)
    s.text(32,362,'X от левого торца; +Z вверх на главном, +Y вверх на виде сверху.',3.5,False)
    s.text(32,370,'Фаза шестигранника: вершина по +Y; S — размер под ключ.',3.5,False)
    s.text(32,378,'Условные координаты Y, Z от общей оси вала.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. Учебные неуказанные предельные отклонения',
           '    линейных размеров ±0,1 мм, углов ±0,5°.',
           '3. Материал, шероховатость и сопряжения',
           '    не заданы; переходы без галтелей в модели.',
           '4. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[2]='    линейных размеров ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,304+8*i,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0145.step',ROOT/'SPURV-0145.pdf')
