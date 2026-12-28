from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import draw_center
def F(p):return (88+2*p[0],112-2*p[1])
def P(p):return (88+2*p[0],276-2*p[1])
def A(p):return (365+2*p[0],115-2*p[1])
def B(p):return (365+2*p[0],273-2*p[1])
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
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,n,t,shift):
    s.line((q[0]-3,q[1]),(q[0]+3,q[1]),.6)
    s.line((q[0],q[1]-6*n),q,.22);s.arrow(*q,0,n)
    s.text(q[0]+shift,q[1]+10,t,5)
def rough(s,tip,val,el):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0226 Корпус измерительной оснастки')
    s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,p,P);cut(s,a,A,'no_hatch' if mut=='no_hatch_A' else None);cut(s,b,B,'no_hatch' if mut=='no_hatch_B' else None)
    s.text(461,22,'А-А',7);s.text(461,181,'Б-Б',7)
    s.hd(88,280,22,42,40,'96')
    s.vd(66,40,112,90,88,'36')
    cy=32 if mut=='old_chamfer_offset' else 30; tx=83 if mut=='old_chamfer_offset' else 77; lx=79 if mut=='old_chamfer_offset' else 70
    s.line((90,40),(90,cy-2),.22);s.line((lx,cy),(98,cy),.22);s.arrow(88,cy,1,0);s.arrow(90,cy,-1,0);s.text(tx,cy-1.6,'1×45°' if mut!='wrong_chamfer' else '2×45°')
    s.vd(40,172,276,88,88,'52')
    # Two pocket x-limits located from common left datum and own widths.
    for x,y0,y1 in ((88,172,141),(124,196,155),(244,196,155),(144,208,141),(224,208,141)):s.line((x,y0),(x,y1),.22)
    for x0,x1,y,t in ((88,124,157,'18'),(124,244,157,'60'),(88,144,143,'28'),(144,224,143,'40')):
        s.line((x0,y),(x1,y),.22);s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0);s.dtext((x0+x1)/2,y-1.6,t)
    # Pockets independently defined from lower edge and by width.
    for y,x0,x1 in ((276,88,51),(252,124,51),(196,124,51),(240,144,314),(208,144,314),(276,280,314)):
        s.line((x0,y),(x1,y),.22)
    for x,y0,y1,t in ((53,252,276,'12'),(53,196,252,'28'),(312,240,276,'18'),(312,208,240,'16')):
        s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-1.8,217 if t=='16' else (y0+y1)/2,t,True)
    # Mounting holes x locators; row y8 from the lower face.
    for x in (108,260):
        draw_center(s,(x-13,260),(x+13,260),anchors=[(x,260)])
        draw_center(s,(x,247),(x,273),anchors=[(x,260)])
        s.line((x,273),(x,305),.22)
    s.line((88,276),(88,305),.22)
    for a0,b0,y,t in ((88,108,301,'10'),(108,260,301,'76')):
        s.line((a0,y),(b0,y),.22);s.arrow(a0,y,-1,0);s.arrow(b0,y,1,0);s.dtext((a0+b0)/2,y-1.6,t)
    # Row y8, left of plan. Port axis Y26.
    s.line((95,260),(74,260),.22);s.line((88,276),(74,276),.22)
    s.line((76,260),(76,276),.22);s.arrow(76,260,0,-1);s.arrow(76,276,0,1);s.dtext(74.2,268,'8',True)
    s.line((280,224),(330,224),.22);s.line((280,276),(330,276),.22);s.line((328,224),(328,276),.22);s.arrow(328,224,0,-1);s.arrow(328,276,0,1);s.dtext(326.2,250,'26',True)
    if mut!='missing_cut_mark':
        for x,shift in ((78,-3),(290,4)):mark(s,(x,224),-1 if mut!='wrong_cut_dir' else 1,'А',shift)
    for x,shift in ((83,-3),(285,4)):mark(s,(x,260),-1,'Б',shift)
    # Section A: depths from top surface, and port axes.
    s.vd(342,43,67,367,401,'12±0,1' if mut!='wrong_depth_tol' else '12±0,2')
    s.vd(579,43,91,557,501,'24±0,1')
    # Port center z=18 given on section and applies to both in TT.
    s.vd(342,79,115,365,365,'18')
    for x1,x2 in ((365,421),(501,557)):
        draw_center(s,(x1-5,79),(x2+5,79))
    # Fit diameter dimension lines outside the material; extensions from actual end openings.
    for x0,y0,y1,t,dev,edge in ((352,69,89,'⌀10H7','(+0,015)',365),(568,71,87,'⌀8H8','(+0,022)',557)):
        s.line((edge,y0),(x0+(-2 if x0<edge else 2),y0),.22)
        s.line((edge,y1),(x0+(-2 if x0<edge else 2),y1),.22)
        s.line((x0,32),(x0,y1),.22);s.arrow(x0,y0,0,-1);s.arrow(x0,y1,0,1)
        s.dtext(x0-1.8,49,t if mut!='wrong_fit' or x0!=352 else '⌀10H8',True,dev=(dev,''))
    rough(s,A((42,24)),'Ra 3,2' if mut!='swap_ra' else 'Ra 1,6',(441,58))
    rough(s,A((48,12)),'Ra 1,6' if mut!='swap_ra' else 'Ra 3,2',(463,82))
    rough(s,A((16,23)),'Ra 0,8',(404,58))
    rough(s,A((82,22)),'Ra 1,6',(478,58))
    # B: two identical true counterbores. Group quantity on diameter dimension.
    for x1,x2,y,q,t in ((375,395,192 if mut=='old_counter_offset' else 190,201,'2 отв. ⌀10'),(379,391,288,273,'2 отв. ⌀6')):
        s.line((x1,q),(x1,y+(-2 if y<q else 2)),.22)
        s.line((x2,q),(x2,y+(-2 if y<q else 2)),.22)
        s.line((x1-5,y),(x2+32,y),.22)
        s.arrow(x1,y,1,0);s.arrow(x2,y,-1,0)
        s.dtext(x2+17,y-1.6,t)
    # Second bore depth, counted once with explicit quantity.
    s.vd(572,201,211,547,547,'5')
    for x in (385,537):
        draw_center(s,(x,190),(x,280))
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Координаты осей общие для двух торцов.', '3. Размер глубины 5 относится к двум цековкам.', '4. Остальные поверхности не нормированы.', '5. Материал, сопряжения и технология не заданы.', '6. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[2]='2. Координаты осей относятся к левому торцу.'
    for j,t in enumerate(notes):s.text(360 if mut=='old_tt' else 407,311+7*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0226.step',ROOT/'SPURV-0226.pdf')
