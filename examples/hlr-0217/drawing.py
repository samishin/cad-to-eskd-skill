from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
def F(p):return (100+2*p[0],110-2*p[1])
def P(p):return (100+2*p[0],235-2*p[1])
def A(p):return (100+2*p[0],324-2*p[1])
def B(p):return (389+2*p[0],176-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut=None):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for loop in loops:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.35 if mut=='bad_hatch_stroke' else .22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-3*u[0],q[1]-3*u[1]),(q[0]+3*u[0],q[1]+3*u[1]),.6)
    s.line((q[0]-6*n[0],q[1]-6*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]+2.5,t,5)
def chamfer(s,a,b,ya,yb,side,mut):
    y=58
    x0,x1,tx=(a-19,b+5,a-12) if side=='left' else (a-5,b+19,b+12)
    if mut=='old_chamfer' and side=='left':
        s.leader((a+1,(ya+yb)/2),(a-12,y),(a-29,y),'1×45°');return
    # Outer witness is shared with the overall dimension; no duplicate line.
    if side=='right':s.line((a,ya),(a,y-2),.22)
    else:s.line((b,yb),(b,y-2),.22)
    s.line((x0,y),(x1,y),.22);s.arrow(a,y,1,0);s.arrow(b,y,1 if mut=='wrong_chamfer_arrow' and side=='right' else -1,0)
    s.text(tx,y-1.6,'2×45°' if mut=='wrong_chamfer' and side=='right' else '1×45°',3.5)
def rough(s,tip,val,el=None,mut=None):
    if el is None:el=tip
    else:
        s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0217 Планка прижимная')
    s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,p,P)
    cut(s,a,A,'no_hatch' if mut=='missing_hatch' else 'bad_hatch_stroke' if mut=='bad_hatch_stroke' else None);cut(s,b,B)
    s.text(196,278,'А-А',7);s.text(429,132,'Б-Б',7)
    # Main dimensions: width in plan, longitudinal lengths and unequal feet in the front projection.
    s.hd(100,292,30,76,76,'95' if mut=='wrong_overall' else '96')
    chamfer(s,100,102,76,74,'left',mut);chamfer(s,290,292,74,76,'right',mut)
    s.vd(69,74,110,102,100,'18±0,2' if mut=='wrong_height_tol' else '18±0,1')
    s.hd(100,140,126,110,110,'20±0,2' if mut=='wrong_left_tol' else '20±0,1')
    s.hd(244,292,126,106,106,'24±0,1')
    s.line((157,98),(157,110),.22)
    s.arrow(157,98,0,-1);s.arrow(157,110,0,1);s.dtext(155,104,'6',True)
    # Short dimension, 4mm paper, external arrows and text on continuation.
    s.line((292,106),(315,106),.22);s.line((140,110),(315,110),.22)
    s.line((313,100),(313,131),.22);s.arrow(313,106,0,1);s.arrow(313,110,0,-1);s.dtext(311,121,'2±0,05' if mut!='wrong_step_tol' else '2±0,1',True)
    rough(s,F((36,18)),'Ra 1,6' if mut!='wrong_top_ra' else 'Ra 0,8')
    rough(s,A((8,0) if mut!='wrong_ra_address' else (20,6)),'Ra 0,8' if mut!='swap_support_ra' else 'Ra 3,2',(125,349))
    rough(s,A((85,2)),'Ra 3,2' if mut!='swap_support_ra' else 'Ra 0,8',(279,345))
    # Top projection: slot limits with its three longitudinal stations and two widths.
    s.vd(69,155,235,100,100,'40')
    for x,y in ((100,235),(158,219),(194,205),(230,219)):
        s.line((x,y),(x,252),.22)
    for x0,x1,t in ((100,158,'29'),(158,194,'18'),(194,230,'18')):
        s.line((x0,250),(x1,250),.22);s.arrow(x0,250,-1,0);s.arrow(x1,250,1,0);s.dtext((x0+x1)/2,248.4,t)
    for y,x0,x1 in ((235,292,323),(219,230,342),(205,194,323),(187,230,342)):
        s.line((x0,y),(x1,y),.22)
    for x,y0,y1,t in ((321,219,235,'8'),(321,205,219,'7±0,05' if mut!='wrong_narrow_tol' else '7±0,1'),(340,187,219,'16±0,1' if mut!='wrong_wide_tol' else '16±0,2')):
        s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-1.8,(y0+y1)/2,t,True)
    # A-A cuts y=12: viewing towards +Y; B-B x=56: viewing towards -X.
    # A marks outside plan left/right; B marks top/bottom.
    if mut!='missing_cut_mark':
        for x in (93,299):mark(s,(x,211),(1,0),(0,-1) if mut!='wrong_cut_direction' else (0,1),'А')
    for y in (146,263):mark(s,(212,y),(0,1),(-1,0),'Б')
    # Avoid duplicated widths: section labels are unscaled names, relative orientation verified.
    # Coordinate/section documentation only; full geometry dimensioned above.
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±0,5°.', '2. Требования Ra заданы для учебного примера.', '    Остальные поверхности не нормированы.', '3. Внутренние углы паза номинально острые.', '    Радиусы инструмента и технология не заданы.', '4. Материал и условия сопряжения не заданы.', '5. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[1]='    линейных размеров ±0,4 мм, углов ±0,5°.'
    for j,t in enumerate(notes):s.text(363 if mut=='old_tt_location' else 407,(243 if mut=='old_tt_location' else 290)+8*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='Сталь 45' if mut=='invented_material' else '',scale='1:1' if mut=='wrong_scale' else '2:1',page_format='А2',revision='01',mass_display='0,4' if mut=='invented_mass' else '')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0217.step',ROOT/'SPURV-0217.pdf')
