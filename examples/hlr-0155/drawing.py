"""One A2, two true HLR views, two removed cross sections and one full cut."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import general_finish,draw_parameter_symbol
def F(p):return (60+2*p[0],95-2*p[1])
def T(p):return (60+2*p[0],250-2*p[1])
def A(p):return (318+2*p[0],110-2*p[1])
def B(p):return (455+2*p[0],110-2*p[1])
def C(p):return (408+2*p[0],251-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True,outline=True):
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop]
        if hatch:
            path=s.path(p);s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
            for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
            s.c.restoreState()
        if outline:s.poly(p,.6)
def rib_boundary():
    # Verified first rib lies in X44..50; plane X47 is longitudinal.
    # Requirements and model have common interface with the wall, not
    # a separate solid. Exposed material triangle in the section plane.
    w=R['wall'];z=R['ribs'][0]['z_top_mm'];z0=w['z_min_mm'];br=w['bottom_y'][1];tr=w['top_y'][1]
    y=br+(tr-br)*(z-z0)/(w['z_max_mm']-z0)
    return [(br,z0),(60,z0),(y,z),(br,z0)]
def full_C(s,g,mutation=None):
    rib=rib_boundary();path=s.c.beginPath()
    for loop in closed_loops(g['section'])+([] if mutation=='rib_C_hatched' else [rib]):
        ps=[C(q) for q in loop];path.moveTo(*s.p(*ps[0]))
        for pt in ps[1:]:path.lineTo(*s.p(*pt))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    projection(s,g['full'],C)
    # Convention boundary of the unhatched rib: only its wall/base
    # interfaces, no additional stroke over the physical outer slope.
    if mutation!='rib_C_no_boundary':
        s.line(C(rib[0]),C(rib[1]),.6);s.line(C(rib[2]),C(rib[0]),.6)
def mark(s,q,t):
    x,y=q;s.line((x,y-2.5),(x,y+2.5),.65);s.line((x+9,y),q,.22);s.arrow(x,y,-1,0);s.text(x+14,y-1,t,7)
def rough(s,tip,el,v,mutation=None):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if mutation in ('bad_local_scale','bad_local_stroke'):draw_parameter_symbol(s,el,value='Ra '+v,scale=1.5 if mutation=='bad_local_scale' else 1.,stroke_override=.33 if mutation=='bad_local_stroke' else None)
    else:s.rough(*el,v)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0155 - Крышка опоры');s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_seats' else b,B)
    if mutation=='removed_C':cut(s,c,C)
    else:
        full_C(s,c,mutation)
    s.text(378,31,'А-А',3.5 if mutation=='small_label' else 7);s.text(515,35,'Б-Б' if mutation!='wrong_label' else 'А-А',7);s.text(468,173,'В-В',7)
    s.hd(60,280,24,79,79,'110±0,1' if mutation!='wrong_length' else '109±0,1')
    s.vd(40,130,250,60,60,'60±0,1');s.vd(293,79,95,280,280,'8±0,1')
    for x,label in ((114,'А'),(230,'Б'),(154,'В')):
        if mutation=='bad_cut' and label=='В':x+=2
        for y in (122,259):mark(s,(x,y),label)
    # Two distinct half-annular sections, radii directly connected to real arcs.
    for fn,ri,ro,ole,ilo,re in ((A,12,20,(326,45),(357,100),(378,130)),(B,14,23,(463,45),(494,100),(515,130))):
        x,y=fn((30,8));s.center((x-2*ro-3,y),(x+2*ro+3,y),anchors=[(x,y)]);s.center((x,y-2*ro-3),(x,y+16),anchors=[(x,y)])
        p=fn((30-ro/math.sqrt(2),8+ro/math.sqrt(2)));s.leader(p,ole,(ole[0]+22,ole[1]),f'R{ro}±0,1',3.5)
        p=fn((30-ri/math.sqrt(2),8+ri/math.sqrt(2)));s.leader(p,ilo,(ilo[0]+22,ilo[1]),f'R{ri if mutation!="wrong_seat_radius" or fn!=B else 13}±0,1',3.5)
        tip=fn((30+ri/math.sqrt(2),8+ri/math.sqrt(2)));rough(s,tip,re,'1,6' if mutation!='wrong_seat_ra' or fn!=B else '3,2',mutation if fn==B else None)
    # Lower base plane. Separate local Ra, general finish retains unspecified method.
    rough(s,F((5,0)),(82,114),'3,2' if mutation!='wrong_base_ra' else '6,3')
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3' if mutation!='wrong_general_ra' else 'Ra 9,9',brackets=(565,586,17),main_scale=1. if mutation=='rough_general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_oversized' else 1.)
    # Hole and notch addresses on top view.
    for h,el,end in zip(R['holes'],[(97,238),(289,244),(112,144)],[(112,238),(302,244),(126,144)]):
        x,y=T(h['xy']);rr=h['diameter_mm']+3
        if not (mutation=='missing_axis' and h['id']=='2'):s.center((x-rr,y),(x+rr,y),anchors=[(x,y)])
        s.center((x,y-rr),(x,y+rr),anchors=[(x,y)])
        X,Y=h['xy'];r=h['diameter_mm']/2;tip=T((X+r/math.sqrt(2),Y+(-1 if h['id']=='2' else 1)*r/math.sqrt(2)))
        if mutation=='wrong_hole_address' and h['id']=='2':tip=T((11+3/math.sqrt(2),9+3/math.sqrt(2)))
        s.leader(tip,el,end,'1' if mutation=='wrong_hole_label' and h['id']=='2' else h['id'],3.5)
    x,y=T((101,50));s.center((x-12,y),(x+12,y),anchors=[(x,y)]);s.center((x,y-25),(x,y+12),anchors=[(x,y)])
    q=T((101-4/math.sqrt(2),50-4/math.sqrt(2)));s.leader(q,(292,174),(309,174),'П',4.2)
    # Wall and actual outer top fillet in transverse cut through first rib.
    theta=math.atan2(17,4);d=2/math.tan(theta/2);cy=58-d;cz=23
    tip=C((cy+2/math.sqrt(2),cz+2/math.sqrt(2)))
    s.leader(tip,(550,184),(577,184),'R2±0,1' if mutation!='wrong_fillet' else 'R3±0,1',3.5)
    # Author location table for actual axial stations and shape description.
    s.text(150,278,'Отверстия — координаты',4.2)
    cols=[32,62,107,152,197];y0=283
    for x in cols:s.line((x,y0),(x,y0+40),.55 if x in (cols[0],cols[-1]) else .24)
    for i in range(5):s.line((cols[0],y0+10*i),(cols[-1],y0+10*i),.55 if i in (0,4) else .24)
    rows=[('Отв.','X, мм','Y, мм','⌀, мм'),('1','11','9','6'),('2','100','9','8'),('3','15','54','6')]
    if mutation=='wrong_hole_xy':rows[3]=('3','16','54','6')
    if mutation=='wrong_hole_dia':rows[2]=('2','100','9','7')
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(298,278,'Осевые координаты участков',4.2)
    cc=[208,282,335,390];yy=283
    for x in cc:s.line((x,yy),(x,yy+60),.55 if x in (cc[0],cc[-1]) else .24)
    for j in range(7):s.line((cc[0],yy+10*j),(cc[-1],yy+10*j),.55 if j in (0,6) else .24)
    rr=[('Участок','X1, мм','X2, мм'),('Полукольцо А','20','34'),('Полукольцо Б','76','94'),('Стенка','34','76'),('Ребро 1','44','50'),('Ребро 2','60','64')]
    if mutation=='wrong_seat_station':rr[2]=('Полукольцо Б','77','94')
    if mutation=='wrong_rib_station':rr[4]=('Ребро 1','45','50')
    for j,row in enumerate(rr):
        for i,txt in enumerate(row):s.text((cc[i]+cc[i+1])/2,yy+7+10*j,txt,3.3)
    s.text(32,334,'Отверстия сквозные. П: X=101, Y=50;' if mutation!='wrong_notch_coord' else 'Отверстия сквозные. П: X=100, Y=50;',3.5,False)
    s.text(32,342,'ширина 8 мм; R4*; открыт к Y=60.',3.5,False)
    s.text(32,350,'Основание: две полки шириной 18 мм;' if mutation!='wrong_base_width' else 'Основание: две полки шириной 17 мм;',3.5,False)
    s.text(32,358,'перемычка слева X от 0 до 12 мм.',3.5,False)
    s.text(32,366,'Оси полуколец: Y=30, Z=8; дуги 180°.',3.5,False)
    s.text(32,374,'X от левой, Y от нижней грани на виде сверху.',3.5,False)
    s.text(32,382,'Z вверх от нижней плоскости основания.',3.5,False)
    # Wall quadrilateral before fillet fully defined by four points.
    s.text(208,353,'Стенка: Y=48/54 при Z=8;',3.5,False)
    s.text(208,361,'Y=52/58 при Z=25.' if mutation!='wrong_wall_coord' else 'Y=52/59 при Z=25.',3.5,False)
    s.text(208,369,'Наклон от Z 13,24°*.' if mutation!='wrong_lean' else 'Наклон от Z 15,24°*.',3.5,False)
    s.text(208,377,'Ребро 1: Z вершины 20; ребро 2: 18.' if mutation!='wrong_rib_height' else 'Ребро 1: Z вершины 21; ребро 2: 18.',3.5,False)
    s.text(208,385,'Внешний низ рёбер Y=60, Z=8.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. Ra 1,6 на обеих внутренних поверхностях',
           '    полуколец; Ra 3,2 на нижней плоскости.',
           '3. Учебные неуказанные предельные отклонения',
           '    линейных размеров ±0,1 мм, углов ±0,5°.',
           '4. Материал, способ получения заготовки,',
           '    функциональные посадки не утверждены.',
           '5. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[4]='    линейных размеров ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,294+8*i,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0155.step',ROOT/'SPURV-0155.pdf')
