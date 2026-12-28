"""One A1, actual HLR and analytic full/removed sections from nominal STEP."""
from geometry import *
from sheet_style import S,U
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_symbol
def F(p):return 145+2*p[0],160-2*p[1]
def T(p):return 145+2*p[0],330-2*p[1]
def A(p):return 535+2*p[0],150-2*p[1]
def B(p):return 605+4*p[0],375-4*p[1]
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def section(s,g,fn,only=False,omit=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not omit:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    if only:
        for row in g['section']:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def vd(s,x,a,b,xa,xb,t):
    if b-a>=25:s.vd(x,a,b,xa,xb,t)
    else:
        for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.22)
        s.line((x,a-5),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,(a+b)/2,t,True)
def hd(s,a,b,y,ya,yb,t):s.hd(a,b,y,ya,yb,t,short=(b-a<25))
def refs(s,mutation):
    s.text(145,455,'Контрольные высоты на R34*',5)
    s.text(145,465,'φ — от +X против часовой стрелки, вид сверху.',3.5)
    for k in (0,1):
        x0=45+105*k;yt=474
        for y in range(10):s.line((x0,yt+8*y),(x0+94,yt+8*y),.22)
        for x in (x0,x0+36,x0+94):
            if mutation=='missing_table_grid' and k==0 and x==x0+36:continue
            s.line((x,yt),(x,yt+72),.22)
        s.text(x0+18,yt+5.8,'φ, град.');s.text(x0+65,yt+5.8,'h, мм*')
        for j,r in enumerate(R['station_table_reference'][k*8:k*8+8]):
            angle=str(r['phi_deg']);value=f"{r['z_height_mm']:.3f}".replace('.',',')
            if mutation=='wrong_station' and k==0 and j==2:value='27,000'
            if mutation=='wrong_angle' and k==1 and j==0:angle='181'
            s.text(x0+18,yt+13.8+8*j,angle);s.text(x0+65,yt+13.8+8*j,value)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,a,b=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);section(s,a,A,only=(mutation=='only_A'),omit=(mutation=='no_hatch_A'));section(s,b,B,only=(mutation!='full_B'),omit=(mutation=='no_hatch_B'))
    s.text(535,37,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7)
    s.text(605,213,'Б–Б',7);s.text(622,213,'(4:1)',3.5,False)
    # Principal diameters grounded in actual upper-view circle/arc.
    for r,theta,bend,end,label in [(50,130,(63,208),(28,208),'⌀100±0,1'),(44,55,(225,225),(263,225),'⌀88±0,1'),(22,210,(78,378),(38,378),'⌀44±0,1'),(12,325,(199,366),(238,366),'⌀24±0,1')]:
        pt=T((r*math.cos(math.radians(theta)),r*math.sin(math.radians(theta))))
        # actual radial leader with arrow touching the associated circle
        cc=T((0,0));dx,dy=pt[0]-cc[0],pt[1]-cc[1];m=math.hypot(dx,dy)
        # use fixed radial distances that run through circle centre
        length=12 if r>=44 else 22
        bend=(pt[0]+length*dx/m,pt[1]+length*dy/m);end=(bend[0]+(-35 if dx<0 else 35),bend[1])
        if mutation=='wrong_dia' and r==44:label='⌀86±0,1'
        s.leader(pt,bend,end,label)
    # Phase flat anchored independently from diameter.
    draw_center(s,(39,330),(251,330),anchors=[T((0,0))]);draw_center(s,(145,224),(145,436),anchors=[T((0,0))])
    hd(s,145,241,439,430,358,'48±0,1')
    # Nonphysical station circle uses centre-line pattern (thin dash-dot); phase arrow.
    s.circle(145,330,70 if mutation=='wrong_station_circle' else 68,.22,dash=(8,2,1,2))
    s.text(218,323,'0°',3.5);s.text(151,258,'90°',3.5);s.text(64,323,'180°',3.5);s.text(151,402,'270°',3.5)
    s.leader(T((34*math.cos(math.radians(110)),34*math.sin(math.radians(110)))),(100.5,207.8),(65.5,207.8),'R34*')
    # Actual cut traces; Y=+24 is physically offset, explicitly dimensioned.
    for x in (32,258):mark(s,x,330,'А',1 if mutation=='reverse_A' else -1)
    for x in (32,258):mark(s,x,378,'Б',1 if mutation=='reverse_B' else -1)
    vd(s,277,330,378,258,258,'24*')
    # Full A: bore, base and phase flat are clear; heights authoritative on enlarged B.
    vd(s,405,134,150,435,435,'8±0,1')
    # B is actual section at Y=24, true four circular arcs, not idealized profile.
    # reference coordinate origin from actual centre plane, at x=0 on the cut.
    draw_center(s,(605,252),(605,388),anchors=[(605,375)])
    for x,dy,side in [(-30,18,-1),(-18,22,-1),(14,22,1),(26,28,1)]:
        xx=B((x,dy))[0]; yy=B((x,dy))[1]
        a0,b0=sorted((xx,605)); y=405 if x in (-30,26) else 389
        hd(s,a0,b0,y,yy if side<0 else 380,380 if side<0 else yy,(str(abs(x))+'±0,1') if not(mutation=='wrong_transition' and x==-30) else '31±0,1')
    for x,y,z,label in [(400,303,18,'18±0,1'),(810,287,22,'22±0,1'),(790,263,28,'28±0,1')]:
        target=B((-math.sqrt(44**2-24**2) if z==18 else math.sqrt(44**2-24**2) if z==28 else 6,z))[0]
        # At z=22 dimension extend from middle plateau x=6; right side would cross high plateau;
        # use separate local line to the left of the central plateau inside void.
        if z==22:
            vd(s,35,116,160,121,45,label if mutation!='wrong_height' else '23±0,1')
        else:vd(s,x,y,375,target,B((-43 if z==18 else 43,0))[0],label)
    # Four physical circular-radius reference arrows, along the true radius at midarc.
    for xx,cx,cz,direction,label in [(-27,-30,28,1,'R10*'),(-21,-18,12,-1,'R10*'),(17,14,29.5,1,'R7,5*'),(23,26,20.5,-1,'R7,5*')]:
        tip=B((xx,h(xx)));centre=B((cx,cz));dx,dy=centre[0]-tip[0],centre[1]-tip[1];m=math.hypot(dx,dy)
        distance=52 if direction==1 else 28
        bend=(tip[0]+direction*distance*dx/m,tip[1]+direction*distance*dy/m)
        end=(bend[0]+(-30 if direction==1 else 30),bend[1])
        if mutation=='wrong_radius' and xx==17:label='R8,5*'
        s.leader(tip,bend,end,label)
    draw_symbol(s,B((32,28)),value='Ra 3,2' if mutation!='wrong_ra' else 'Ra 1,6')
    refs(s,mutation)
    notes=['1. * Размеры для справок.','2. Б–Б — вынесенное сечение, смещение 24 от оси.','3. Переходы между площадками — пары касательных дуг.',
           '4. Ra 3,2 относится ко всей торцевой кольцевой дорожке.','5. Остальные поверхности не нормированы.',
           '6. Материал, рабочее сопряжение и технология не утверждены.','7. Учебная геометрия. Не для производства.']
    for i,line in enumerate(notes):s.text(646,446+i*10,line,3.5,False)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0238.step',ROOT/'SPURV-0238.pdf')
