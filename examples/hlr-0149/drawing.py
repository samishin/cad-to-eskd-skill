"""One A2, top and front native HLR, two actual full cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
def F(p):return (62+2*p[0],95-2*p[1])
def T(p):return (62+2*p[0],235-2*p[1])
def A(p):return (350+2*p[0],103-2*p[1])
def B(p):return (390+2*p[0],223-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*n[0],q[1]-9*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0149 - Планка направляющая')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    s.text(440,32,'А-А',3.5 if mutation=='small_label' else 7);s.text(435,150,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    s.hd(62,262,34,47,47,'100±0,1' if mutation!='wrong_length' else '99±0,1')
    s.vd(40,145,235,62,62,'45±0,1');s.vd(278,47,95,262,262,'24±0,1')
    # Front and top hole centers are directly linked to the hole table.
    for h in R['holes']:
        x,y=T(h['xy']);rr=h['diameter_mm']+3
        if not (mutation=='missing_axis' and h['id']=='2'):s.center((x-rr,y),(x+rr,y),anchors=[(x,y)])
        s.center((x,y-rr),(x,y+rr),anchors=[(x,y)])
    for h,el,end in zip(R['holes'],[(93,151),(249,240)],[(112,151),(264,240)]):
        x,y=h['xy'];rr=h['diameter_mm']/2;tip=T((x+rr/math.sqrt(2),y+rr/math.sqrt(2)))
        if mutation=='wrong_hole_address' and h['id']=='2':tip=T((12+3/math.sqrt(2),30+3/math.sqrt(2)))
        s.leader(tip,el,end,'1' if mutation=='wrong_hole_label' and h['id']=='2' else h['id'],3.5)
    # Plane A-A through true axis of top slot. Mark beyond both projected ends.
    ph=math.radians(-10 if mutation!='wrong_cut_angle' else -8);u=(math.cos(ph),-math.sin(ph));n=(math.sin(ph),math.cos(ph))
    origin=T((35,31))
    for ss in (-43,73):
        q=(origin[0]+2*ss*u[0],origin[1]+2*ss*u[1]);mark(s,q,u,(-n[0],-n[1]),'А')
    for y in (134,246):mark(s,(122+(2 if mutation=='wrong_cut_b' else 0),y),(0,1),(-1,0),'Б')
    # True centerline of top slot; P label to real rounded left end.
    p=math.radians(-10);uu=(math.cos(p),math.sin(p));vv=(-uu[1],uu[0])
    if mutation!='missing_top_axis':s.center(T((35-6*uu[0],31-6*uu[1])),T((35+70*uu[0],31+70*uu[1])),anchors=[origin])
    s.center(T((35-6*vv[0],31-6*vv[1])),T((35+6*vv[0],31+6*vv[1])),anchors=[origin])
    q=T((35-4*uu[0],31-4*uu[1]));s.leader(q,(119,195),(102,195),'П',4.2)
    # Step-groove K leadership on front view, actual outer rounded right cap.
    s.center(F((-3,8)),F((53,8)),anchors=[F((45,8))])
    s.center(F((45,-1)),F((45,17)),anchors=[F((45,8))])
    q=F((51,8));s.leader(q,(185,67),(205,67),'К',4.2)
    # Actual B-B groove depths and widths: depth from Y=0, width vertical.
    s.hd(390,396,239,223,215,'3±0,1' if mutation!='wrong_depth_outer' else '4±0,1',short=True)
    s.hd(390,406,253,223,207,'8±0,1' if mutation!='wrong_depth_inner' else '9±0,1')
    s.vd(376,195,219,390,390,'12±0,1' if mutation!='wrong_width_outer' else '11±0,1')
    s.vd(400,201,213,406,406,'6±0,1' if mutation!='wrong_width_inner' else '7±0,1')
    # A-A floor height at the closed cap center, reference station in table.
    x0=35*math.cos(math.radians(10))-31*math.sin(math.radians(10))
    if mutation!='missing_station_axis':s.center((A((x0,0))[0],48),(A((x0,0))[0],76),anchors=[(A((x0,0))[0],55),(A((x0,0))[0],69)])
    s.vd(A((x0,0))[0]+20,55,69,A((x0,24))[0],A((x0,17))[0],'7±0,1' if mutation!='wrong_top_depth' else '8±0,1')
    # Hole and groove tables; separate primary constraints from reference dimensions.
    s.text(125,277,'Отверстия — координаты',4.2)
    cols=[32,65,112,159,205,252];y0=283
    for x in cols:s.line((x,y0),(x,y0+30),.55 if x in (cols[0],cols[-1]) else .24)
    for i in range(4):s.line((cols[0],y0+10*i),(cols[-1],y0+10*i),.55 if i in (0,3) else .24)
    rows=[('Отв.','X, мм','Y, мм','⌀, мм','Тип'),('1','12','30','6','Скв.'),('2','85','7','5','Скв.')]
    if mutation=='wrong_hole_xy':rows[2]=('2','84','7','5','Скв.')
    if mutation=='wrong_hole_dia':rows[1]=('1','12','30','7','Скв.')
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(32,325,'П: центр торца X=35, Y=31; ширина 8 мм; R4*.' if mutation!='wrong_top_r' else 'П: центр торца X=35, Y=31; ширина 8 мм; R5*.',3.5,False)
    s.text(32,333,'Ось паза П: 10° по часовой от +X; открытый выход X=100.' if mutation!='wrong_azimuth' else 'Ось паза П: 8° по часовой от +X; открытый выход X=100.',3.5,False)
    s.text(32,341,'Дно П: уклон вниз 5° по оси к правому торцу.' if mutation!='wrong_slope' else 'Дно П: уклон вниз 6° по оси к правому торцу.',3.5,False)
    s.text(32,349,'Глубина П задана в центре закрытого торца.',3.5,False)
    s.text(32,357,'К: центр торца X=45, Z=8; открытый выход X=0.' if mutation!='wrong_side_center' else 'К: центр торца X=46, Z=8; открытый выход X=0.',3.5,False)
    s.text(32,365,'Радиусы К: наружный R6*, внутренний R3*.' if mutation!='wrong_side_r' else 'Радиусы К: наружный R5*, внутренний R3*.',3.5,False)
    s.text(32,373,'X от левой, Y от нижней грани на виде сверху.',3.5,False)
    s.text(32,381,'Z вверх от нижней грани на главном виде.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. Учебные неуказанные предельные отклонения',
           '    линейных размеров ±0,1 мм, углов ±0,5°.',
           '3. Материал, шероховатость и сопряжения',
           '    не заданы. Учебная геометрия.',
           '4. Не для производства.']
    if mutation=='wrong_tt':notes[2]='    линейных размеров ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,304+8*i,txt,3.5,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    if mutation=='unapproved_local_ra':s.rough(500,120,'1,6')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0149.step',ROOT/'SPURV-0149.pdf')
