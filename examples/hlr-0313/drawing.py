from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 135+2*q[0],83-2*q[1]
def T(q):return 135+2*q[0],215-2*q[1]
def A(q):return 365+2*q[0],96-2*q[1]
def B(q):return 365+2*q[0],241-2*q[1]
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def section(s,g,fn,mut):
    if mut!='no_hatch':
        p=s.c.beginPath()
        for row in closed_loops(g['section']):
            row=[fn(x) for x in row];p.moveTo(*s.p(*row[0]))
            for v in row[1:]:p.lineTo(*s.p(*v))
            p.close()
        s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
        for k in range(0,1030,4):s.line((k,0),(k-420,420),L)
        s.c.restoreState()
    if mut=='removed_sections':
        for row in g['section']:
            for a,b in zip(row,row[1:]):
                if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
    else:outline(s,g['full'],fn)
def mark(s,q,d,label,mut,label_offset=(0,0)):
    x,y=q;dx,dy=d
    if mut=='wrong_cut':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-dx*12,y-dy*12),(x,y),L);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1);s.text(x-dx*18+label_offset[0],y-dy*18+label_offset[1],label,7)
def table(s,cols,y,rows,mut):
    s.text((cols[0]+cols[-1])/2,y-6,'Координаты узлов, мм',4)
    for x in cols:s.line((x,y),(x,y+10*len(rows)),L)
    for i in range(len(rows)+1):s.line((cols[0],y+i*10),(cols[-1],y+i*10),L)
    for i,row in enumerate(rows):
        for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+i*10+7,t,3.5)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('СПУРВ.0313 Плита с мостиком');s.rect(20,5,589,415,.60)
    model=read(step);f,t,a,b=views(model);outline(s,f,F);outline(s,t,T);section(s,a,A,mut);section(s,b,B,mut)
    s.text(365,19,'А-А',7);s.text(365,181,'Б-Б',7)
    # Genuine overall dimensions and two offsets locating the coordinate origin.
    s.hd(51,195,103,83,83,'72' if mut!='wrong_length' else '73')
    s.vd(35,43,83,51,51,'20' if mut!='wrong_thickness' else '21')
    s.vd(31,147,283,51,51,'68' if mut!='wrong_width' else '67')
    s.hd(51,135,300,283,283,'42' if mut!='wrong_x_origin' else '41')
    s.vd(221,215,283,195,195,'34' if mut!='wrong_y_origin' else '33')
    # Coordinate construction axes referenced from projected node P3, not GD&T.
    s.center((46,215),(202,215),anchors=[(135,215)])
    s.center((135,141),(135,287),anchors=[(135,215)])
    s.text(190,210,'+X',3.3);s.text(142,141,'+Y',3.3)
    # Open seams P1–P3 and P2–P3 are true geometry; P0–P3 is interrupted by retained bridge.
    # Addresses from actual projected vertices, not a floating label/table.
    for q,el,end,tx in (((-30,0),(68,201),(55,201),'П0'),((18,-24),(185,270),(211,270),'П1'),((18,24),(185,159),(211,159),'П2'),((0,0),(152,228),(167,228),'П3')):
        tip=T(q)
        if mut=='wrong_node_address' and tx=='П3':tip=T((18,24))
        s.leader(tip,el,end,tx,3.5)
    # Both cuts actual Y offsets from P3=0: their arrows look toward +Y.
    for x in (43,205):
        mark(s,(x,233 if mut=='wrong_cut_A_station' else 231),(0,-1),'А',mut)
        mark(s,(x,193 if mut=='wrong_cut_B_station' else 191),(0,-1),'Б','wrong_cut' if mut=='wrong_cut_B' else None,(-7 if x==43 else 8,-4))
    # Actual cut station coordinates given as independent dimension along plan.
    # Draw external dimensions with extension from traced points.
    # Cut locations are explanatory reference coordinates, not product dimensions.
    # Bridge location from left outer wall and its independent thickness/width, true in A-A.
    s.hd(281,339,37,56,56,'29' if mut!='wrong_bridge_position' else '30')
    s.hd(339,351,37,56,56,'6' if mut!='wrong_bridge_width' else '7')
    s.vd(365,56,64,351,351,'4' if mut!='wrong_bridge_thick' else '5')
    rows=[('Узел','X','Y','Z'),('П0','-30','0','9'),('П1','18','-24','8'),('П2','18','24','12'),('П3','0','0','4')]
    if mut=='wrong_node_height':rows[2]=('П1','18','-24','9')
    if mut=='swap_node_heights':rows[2],rows[3]=('П1','18','-24','12'),('П2','18','24','8')
    table(s,[453,486,517,549,581],146,rows,mut)
    notes=['1. X, Y от проекции узла П3; Z от нижнего торца.','2. Плоские грани: П0-П1-П3, П1-П2-П3, П2-П0-П3.','3. Мостик — часть одной детали над границей П0-П3.','4. Материал, допуски, шероховатость, технология,','    доступ инструмента и нагрузки не заданы.','5. Секущие: А-А Y=-8; Б-Б Y=12.','6. Не для производства. Учебное задание.']
    if mut=='false_authority':notes[4]='    Доступ инструмента и нагрузки утверждены.'
    for i,q in enumerate(notes):s.text(353,291+i*8,q,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А2',designation='СПУРВ.0313',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0313.step',ROOT/'SPURV-0313.pdf')
