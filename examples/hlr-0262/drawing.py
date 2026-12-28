from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from section_geometry import closed_loops
L=.30
F=lambda q:(225+2*q[0],110-2*q[1])
T=lambda q:(225+2*q[0],290-2*q[1])
A=lambda q:(505+2*q[0],110-2*q[1])
dc=pt(46,15);D=lambda q:(646+5*(q[0]-dc.x),218-5*(q[1]-dc.y))
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def section(s,g,mut):
    if mut!='no_hatch':
        path=s.c.beginPath()
        for row in closed_loops(g['section']):
            p=[A(z) for z in row];path.moveTo(*s.p(*p[0]))
            for z in p[1:]:path.lineTo(*s.p(*z))
            path.close()
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    outline(s,g['full'],A)
def rough(s,a,b,v):
    s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d);draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def table(s,columns,y,rows,title,mut=None):
    s.text((columns[0]+columns[-1])/2,y-5,title,4.2)
    for x in columns:s.line((x,y),(x,y+9*len(rows)),s.thin)
    for i in range(len(rows)+1):s.line((columns[0],y+9*i),(columns[-1],y+9*i),s.thin)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):s.text((columns[j]+columns[j+1])/2,y+6.5+9*i,v,3.5)
def detail(s,t,mut):
    cx,cy=T((dc.x,dc.y));s.circle(cx,cy,29,.30)
    s.leader((cx+29/math.sqrt(2),cy-29/math.sqrt(2)),(365,222),(389,222),'Б' if mut!='wrong_detail_address' else 'В',7,False)
    s.text(646,130,'Б (5:1)' if mut!='wrong_scale' else 'Б (2:1)',7)
    s.c.saveState();path=s.c.beginPath();path.circle(*s.p(646,218),72.5*U);s.c.clipPath(path,stroke=0,fill=0);outline(s,t,D);s.c.restoreState()
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0262 Венец с разрывом сектора');s.rect(20,5,836,589,.60)
    if mut=='old_width':s.thin=.22
    solid=cq.importers.importStep(str(step)).val();t,f,a=views(solid);outline(s,f,F);outline(s,t,T);section(s,a,mut)
    s.text(545,55,'А-А',7);detail(s,t,mut)
    if mut!='missing_cut':
        dy=1 if mut=='reverse_cut' else -1
        for x in (145,375):
            y=290;draw_tick(s,(x,y),((-1 if x==145 else 1),0),4,mut,first=(x==145),width=.8,first_vector=(-1,0));s.line((x,y-dy*12),(x,y),s.thin);s.arrow(x,y,0,dy);s.text(x,y-dy*19,'А',7)
    s.vd(136,74,110,165,161,'18' if mut!='wrong_height' else '19')
    s.vd(391,98,110,353,353,'6' if mut!='wrong_step' else '7')
    s.center((145,290),(359,290),anchors=[(225,290)])
    s.center((225,153),(225,427),anchors=[(225,290)])
    s.text(218,282,'0',3.5);s.text(362,284,'0°',3.5)
    for az in (-90,0,90):
        q=T(pt(54,az).toTuple()[:2]);x,y=q;s.center((x-9,y),(x+9,y),anchors=[q]);s.center((x,y-9),(x,y+9),anchors=[q])
    for az,lab,el,end in [(-120,'К1',(120,424),(94,424)),(120,'К2',(118,155),(92,155))]:
        tip=T(pt(55,az).toTuple()[:2]);s.leader(tip,el,end,lab)
    s.leader(T(pt(64,-35).toTuple()[:2]),(225+170*math.cos(math.radians(-35)),290-170*math.sin(math.radians(-35))),(425,290-170*math.sin(math.radians(-35))),'R64' if mut!='wrong_lower_r' else 'R65')
    s.leader(T(pt(60,40).toTuple()[:2]),(225+168*math.cos(math.radians(40)),290-168*math.sin(math.radians(40))),(404,290-168*math.sin(math.radians(40))),'R60' if mut!='wrong_upper_r' else 'R61')
    for az,lab,el,end in [(-90,'1',(249,435),(274,435)),(0,'2',(383,330),(413,330)),(90,'3',(249,155),(273,155))]:
        q=pt(54,az);tip=T((q.x+3/math.sqrt(2),q.y-3/math.sqrt(2)))
        s.leader(tip,el,end,'3' if mut=='swap_hole_address' and lab=='1' else lab)
    p1=pt(42,11);p2=pt(42,19);mid=(p1+p2)*.5
    rough(s,D(mid.toTuple()[:2]),(557,183),'3,2' if mut!='wrong_teeth_ra' else '1,6')
    rough(s,A((50.5,18)),(568,55),'1,6' if mut!='wrong_face_ra' else '3,2')
    rough(s,A((57,10)),(688,145),'3,2' if mut!='wrong_hole_ra' else '1,6')
    rough(s,A((60,15)),(680,65),'3,2' if mut!='wrong_outer_ra' else '1,6')
    cols=[457,487,524,565,612]
    rows=[('№','φ, град','R, мм','⌀, мм'),('1','-90','54','6±0,1'),('2','0','54','6±0,1'),('3','90','54','6±0,1')]
    if mut=='swap_hole_azimuth':rows[1],rows[3]=('1','90','54','6±0,1'),('3','-90','54','6±0,1')
    table(s,cols,320,rows,'Координаты сквозных отверстий')
    cols=[632,658,712,738,800]
    rows=[('№','φ, град','№','φ, град'),('1','-105','5','15'),('2','-75','6','45'),('3','-45','7','75'),('4','-15','8','105')]
    if mut=='swap_tooth_centers':rows[1]=('1','-75','5','15')
    table(s,cols,320,rows,'Оси фактических зубьев')
    cols=[457,505,555,605]
    rows=[('Вершина','δ, град','R, мм'),('1','-15','48'),('2','-9','48'),('3','-4','42'),('4','4','42'),('5','9','48'),('6','15','48')]
    if mut=='wrong_vertex':rows[3]=('3','-4','43')
    table(s,cols,386,rows,'Полярные координаты одного зуба')
    pp=profile()[20:26]
    for i,q in enumerate(pp):
        x,y=D(q.toTuple()[:2]);dx,dy=[(-15,8),(-17,5),(-15,8),(-17,-3),(15,-4),(15,-6)][i]
        e=(x+dx,y+dy);s.line((x,y),e,s.thin);s.text(e[0]+(-5 if dx<0 else 5),e[1]+1.5,str(i+1) if mut!='swap_vertex_labels' or i!=2 else '4',3.5)
    notes=['1. К1: φ=-120°; К2: φ=120°. Отсчет против часовой','    стрелки от луча 0° на виде сверху, центр 0.','2. δ — угол от оси зуба; вершины 1–6 соединить','    прямыми, крайние вершины соседних зубьев общие.','3. Фактически 8 зубьев; шаг осей 30°; условный','    полный круг: 12* зубьев. Разрыв: 120°.','4. * Для справок. Профиль авторский, не эвольвентный.','5. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','6. Материал, технология не заданы. Не для производства.']
    if mut=='wrong_count':notes[4]='3. Фактически 12 зубьев; шаг осей 30°; условный'
    if mut=='wrong_hypothetical_count':notes[5]='    полный круг: 8* зубьев. Разрыв: 120°.'
    if mut=='normative_claim':notes[6]='4. * Для справок. Профиль нормативный эвольвентный.'
    for i,x in enumerate(notes):s.text(652,453+i*8,x,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0262.step',ROOT/'SPURV-0262.pdf')
