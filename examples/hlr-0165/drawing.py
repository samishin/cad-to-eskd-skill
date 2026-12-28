"""One A2, native front/plan and two actual radial full cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,xy
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import general_finish,draw_parameter_symbol
def F(p):return (155+4*p[0],80-4*p[1])
def T(p):return (155+4*p[0],225-4*p[1])
def A(p):return (432+2*p[0],90-2*p[1])
def B(p):return (432+2*p[0],205-2*p[1])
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
def rough(s,tip,el,v,mutation=None):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if mutation in ('bad_local_scale','bad_local_stroke'):draw_parameter_symbol(s,el,value='Ra '+v,scale=1.5 if mutation=='bad_local_scale' else 1.,stroke_override=.33 if mutation=='bad_local_stroke' else None)
    else:s.rough(*el,v)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0165 - Шайба фигурная');s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,t,T);cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    s.text(446,35,'А-А (2:1)',3.5 if mutation=='small_label' else 7);s.text(446,151,'Б-Б (2:1)' if mutation!='wrong_label' else 'А-А (2:1)',7)
    s.hd(47,319,25,48,56,'68*' if mutation!='wrong_length' else '67*')
    s.vd(333,48,80,271,319,'8±0,1')
    s.vd(530,78,90,514,514,'6±0,1' if mutation!='wrong_step_thickness' else '7±0,1')
    # True circular outer diameter, via two opposed arrows at an uncut diameter.
    s.leader(T(xy(27,0,35)),(304,124),(343,124),'⌀54±0,1' if mutation!='wrong_outer_dia' else '⌀53±0,1')
    # Physical common centre and individual mounting-hole axes.
    s.center((40,225),(329,225),anchors=[(155,225)])
    s.center((155,112),(155,338),anchors=[(155,225)])
    for p,r in ((xy(34,0,0),3),(xy(32,0,130),2)):
        x,y=T(p);ext=4*r+4
        if not (mutation=='missing_axis' and r==2):s.center((x-ext,y),(x+ext,y),anchors=[(x,y)])
        s.center((x,y-ext),(x,y+ext),anchors=[(x,y)])
    # Cutting traces A horizontal and B radial 130°.
    for q in ((41,225),(329,225)):mark(s,q,(1,0),(0,-1),'А')
    ph=math.radians(130 if mutation!='wrong_cut_angle' else 125);u=(math.cos(ph),-math.sin(ph));n=(math.sin(ph),math.cos(ph))
    for k in (-1,1):
        q=(155+k*4*40*u[0],225+k*4*40*u[1]);mark(s,q,u,(-n[0],-n[1]),'Б')
    # D-profile radius at a real arc, flat explicitly addressed by X.
    q=T((-12.5/math.sqrt(2),12.5/math.sqrt(2)));s.leader(q,(92,153),(116,153),'R12,5±0,1' if mutation!='wrong_D_radius' else 'R12±0,1')
    q=T((9,-4));s.leader(q,(213,261),(242,261),'Д',4.2)
    # Distinct hole addresses and ear/notch leaders.
    q=T((34+3/math.sqrt(2),3/math.sqrt(2)));s.leader(q,(307,192),(323,192),'1',3.5)
    x,y=xy(32,0,130);q=T((x+2/math.sqrt(2),y+2/math.sqrt(2)))
    if mutation=='wrong_hole_address':q=T((34+3/math.sqrt(2),3/math.sqrt(2)))
    s.leader(q,(108,99),(129,99),'2',3.5)
    q=T((34+7/math.sqrt(2),-7/math.sqrt(2)));s.leader(q,(331,265),(349,265),'У1',4.2)
    q=T(xy(31,5-2*(31-22)/14,130));s.leader(q,(35,150),(25,150),'У2',4.2)
    q=T(xy(19,0,250));s.leader(q,(126,322),(149,322),'П',4.2)
    # Physical local roughness: D flat, identical curved wall scope via TT, and step pad.
    rough(s,A((9,4)),(424,112),'1,6' if mutation!='wrong_D_ra' else '3,2')
    rough(s,A((34+4,6)),(500,64),'3,2' if mutation!='wrong_pad_ra' else '1,6',mutation)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3' if mutation!='wrong_general_ra' else 'Ra 9,9',brackets=(565,586,17),main_scale=1. if mutation=='rough_general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_oversized' else 1.)
    # Tables of polar/axial geometry (all stations from O, directions from +X).
    s.text(165,346,'Наружные элементы',4.2)
    cols=[32,62,107,152,197,242,290];y0=352
    for x in cols:s.line((x,y0),(x,y0+40),.55 if x in (cols[0],cols[-1]) else .24)
    for j in range(5):s.line((cols[0],y0+10*j),(cols[-1],y0+10*j),.55 if j in (0,4) else .24)
    rows=[('Эл.','φ, град','s1, мм','s2, мм','b1, мм','b2, мм'),('У1','0','20*','34','14','14*'),('У2','130','22','36','10','6'),('П','250','22','—','6','6*')]
    if mutation=='wrong_ear_phi':rows[2]=('У2','135','22','36','10','6')
    if mutation=='wrong_ear_width':rows[2]=('У2','130','22','36','10','7')
    if mutation=='wrong_notch_phi':rows[3]=('П','255','22','—','6','6*')
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(32,400,'φ от +X к +Y, s — радиальная координата; b — ширина.',3.5,False)
    s.text(32,408,'У1: s2 — центр R7*; П: s1 — центр R3*.',3.5,False)
    s.text(432,242,'Отверстия — полярные координаты',4.0)
    cc=[360,395,448,501,550];yy=249
    for x in cc:s.line((x,yy),(x,yy+30),.55 if x in (cc[0],cc[-1]) else .24)
    for j in range(4):s.line((cc[0],yy+10*j),(cc[-1],yy+10*j),.55 if j in (0,3) else .24)
    rr=[('Отв.','φ, град','s, мм','⌀, мм'),('1','0','34','6'),('2','130','32','4')]
    if mutation=='wrong_hole_station':rr[2]=('2','130','33','4')
    if mutation=='wrong_hole_dia':rr[1]=('1','0','34','7')
    for j,row in enumerate(rr):
        for i,txt in enumerate(row):s.text((cc[i]+cc[i+1])/2,yy+7+10*j,txt,3.3)
    notes=['1. * Размеры для справок.',
           '2. Д: плоскость X=9 мм; центр O.' if mutation!='wrong_D_flat' else '2. Д: плоскость X=10 мм; центр O.',
           '3. Уступ У1: X=29 мм; отверстия сквозные.' if mutation!='wrong_step_x' else '3. Уступ У1: X=30 мм; отверстия сквозные.',
           '4. Ra 1,6 на обеих поверхностях Д;',
           '    Ra 3,2 на верхней плоскости уступа.',
           '5. Учебные отклонения ±0,1 мм, углов ±0,5°.',
           '6. У2: s1/b1 — теоретический профиль.',
           '7. Материал, посадки и технология не заданы.',
           '8. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[5]='5. Учебные отклонения ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,294+8*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='4:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0165.step',ROOT/'SPURV-0165.pdf')
