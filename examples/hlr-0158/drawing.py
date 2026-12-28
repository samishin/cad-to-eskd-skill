"""One A2, native side/end view, two removed sections and actual eccentric axial cut."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,yz
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import general_finish,draw_parameter_symbol
def F(p):return (65+2*p[0],95-2*p[1])
def E(p):return (270+2*p[0],95-2*p[1])
def A(p):return (400+2*p[0],95-2*p[1])
def B(p):return (535+2*p[0],95-2*p[1])
def C(p):return (75+2*p[0],252-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True,full=False):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    if full:projection(s,g['full'],fn)
    else:
        for loop in closed_loops(g['section']):
            for l,r in zip(loop,loop[1:]):s.line(fn(l),fn(r),.6)
def mark(s,q,u,n,t):
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*n[0],q[1]-9*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1,t,7)
def rough(s,tip,el,v,mutation=None):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if mutation in ('bad_local_scale','bad_local_stroke'):draw_parameter_symbol(s,el,value='Ra '+v,scale=1.5 if mutation=='bad_local_scale' else 1.,stroke_override=.33 if mutation=='bad_local_stroke' else None)
    else:s.rough(*el,v)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,e,a,b,c=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0158 - Втулка эксцентрическая')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,e,E)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_slots' else b,B);cut(s,c,C,full=True)
    s.text(270,31,'Г',7);s.text(400,20,'А-А',3.5 if mutation=='small_label' else 7);s.text(535,35,'Б-Б' if mutation!='wrong_label' else 'А-А',7);s.text(139,181,'В-В',7)
    s.hd(65,193,24,48,45,'64±0,1' if mutation!='wrong_length' else '63±0,1')
    s.vd(45,45,145,68,68,'⌀50±0,1')
    s.center(F((-5,0)),F((69,0)),anchors=[F((0,0)),F((64,0))])
    s.line((210,95),(205,95),.22);s.arrow(205,95,-1,0);s.text(211,90,'Г',7)
    for x,label in ((119,'А'),(173,'Б')):
        if mutation=='bad_cut' and label=='Б':x+=2
        for y in (35,155):mark(s,(x,y),(0,1),(-1,0),label)
    # End view and sections retain common outer and actual eccentric bore axes.
    ey,ez=yz(5,25)
    for fn in (E,A,B):
        x,y=fn((0,0));cx,cz=fn((ey,ez))
        s.center((x-55,y),(x+55,y),anchors=[(x,y)]);s.center((x,y-55),(x,y+55),anchors=[(x,y)])
        if not (mutation=='missing_bore_axis' and fn==B):s.center((cx-13,cz),(cx+13,cz),anchors=[(cx,cz)])
        s.center((cx,cz-13),(cx,cz+13),anchors=[(cx,cz)])
        s.line((x,y),(cx,cz),.22)
    # The true longitudinal section В-В rotates around X into the bore plane.
    p=math.radians(25 if mutation!='wrong_cut_phase' else 30);u=(math.cos(p),-math.sin(p));n=(math.sin(p),math.cos(p))
    for k in (-1,1):
        q=(270+k*56*u[0],95+k*56*u[1]);mark(s,q,u,n,'В')
    # Slot identifiers are tied to the actual floor line; one Ra on repeated slot floors.
    tip=A(yz(21,95));el=A(yz(33,95));s.leader(tip,el,(el[0]-22,el[1]),'П1',4.2)
    tip=B(yz(19,220));el=B(yz(38,220));rough(s,tip,el,'3,2' if mutation!='wrong_slot_ra' else '1,6',mutation)
    s.text(el[0]-5,el[1]+4,'П2',4.2)
    # Actual axial eccentric bore cut, direct dimensions and chamfer.
    for y in (252,242):
        for l,r in ((65,79),(94,143),(159,182),(197,213)):s.center((l,y),(r,y))
    # Diameter spans relative to the independently measured eccentric axis.
    for x,y1,y2,txt in ((86,210,274,'⌀32±0,1'),(151,220,264,'⌀22±0,1'),(190,216,268,'⌀26±0,1')):
        if mutation=='wrong_bore_dia' and x==151:txt='⌀23±0,1'
        s.line((x,y1),(x,y2),.22);s.arrow(x,y1,0,-1);s.arrow(x,y2,0,1);s.dtext(x-1.8,(y1+y2)/2,txt,True)
    # Through bore actual upper surface; sign/leader wholly within the cavity.
    rough(s,C((23,16)),(104,234),'1,6' if mutation!='wrong_bore_ra' else '3,2')
    q=C((.75,24.25));s.leader(q,(47,193),(73,193),'1,5±0,1×45°±0,5°' if mutation!='wrong_chamfer' else '2±0,1×45°±0,5°',3.5)
    # Radial/axial coordinate tables, explicit references and no inferred fits.
    s.text(360,181,'Продольные пазы',4.2)
    cols=[235,270,314,358,403,448,493,538];y0=187
    for x in cols:s.line((x,y0),(x,y0+30),.55 if x in (cols[0],cols[-1]) else .24)
    for j in range(4):s.line((cols[0],y0+10*j),(cols[-1],y0+10*j),.55 if j in (0,3) else .24)
    rows=[('Паз','X1, мм','X2, мм','φ, град','b, мм','r, мм','d, мм'),('П1','18','38','95','6','21','4*'),('П2','45','64','220','8','19','6*')]
    if mutation=='wrong_slot_phi':rows[2]=('П2','45','64','225','8','19','6*')
    if mutation=='wrong_slot_start':rows[1]=('П1','19','38','95','6','21','4*')
    if mutation=='wrong_slot_width':rows[1]=('П1','18','38','95','7','21','4*')
    if mutation=='wrong_slot_depth':rows[2]=('П2','45','64','220','8','20','5*')
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(235,227,'φ от +Y к +Z, как на виде Г; b — ширина паза.',3.5,False)
    s.text(235,235,'r — от наружной оси до плоского дна; d=25-r.',3.5,False)
    s.text(235,243,'П1 замкнут по X; П2 открыт на правом торце.',3.5,False)
    s.text(326,257,'Осевые ступени расточки',4.2)
    cc=[235,300,355,410];yy=263
    for x in cc:s.line((x,yy),(x,yy+40),.55 if x in (cc[0],cc[-1]) else .24)
    for j in range(5):s.line((cc[0],yy+10*j),(cc[-1],yy+10*j),.55 if j in (0,4) else .24)
    rr=[('Ступень','X1, мм','X2, мм'),('Левая ⌀32*','0','14'),('Сквозная ⌀22*','14','48'),('Правая ⌀26*','48','64')]
    if mutation=='wrong_step_depth':rr[1]=('Левая ⌀32*','0','15')
    for j,row in enumerate(rr):
        for i,txt in enumerate(row):s.text((cc[i]+cc[i+1])/2,yy+7+10*j,txt,3.3)
    s.text(32,321,'Ось расточки: e=6 мм; φ=25°.' if mutation=='wrong_eccentricity' else 'Ось расточки: e=5 мм; φ=30°.' if mutation=='wrong_bore_phi' else 'Ось расточки: e=5 мм; φ=25°.',3.5,False)
    s.text(32,329,'X от левого торца; Y, Z от наружной оси.',3.5,False)
    s.text(32,337,'+Y вправо, +Z вверх на виде Г.',3.5,False)
    s.text(32,345,'Все ступени расточки соосны между собой.',3.5,False)
    # General and bracket symbols physically correct, no stated processing method.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3' if mutation!='wrong_general_ra' else 'Ra 9,9',brackets=(565,586,17),main_scale=1. if mutation=='rough_general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_oversized' else 1.)
    notes=['1. * Размеры для справок.',
           '2. Ra 1,6 на сквозной расточке;',
           '    Ra 3,2 на дне обоих пазов.',
           '3. Учебные неуказанные предельные отклонения',
           '    линейных размеров ±0,1 мм, углов ±0,5°.',
           '4. Материал, способ обработки, термообработка',
           '    и функциональные посадки не утверждены.',
           '5. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[4]='    линейных размеров ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(420,294+8*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0158.step',ROOT/'SPURV-0158.pdf')
