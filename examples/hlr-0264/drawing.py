from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from section_geometry import closed_loops
L=.30
F=lambda q:(170+2*q[0],145-2*q[1])
T=lambda q:(170+2*q[0],315-2*q[1])
C=lambda q:(400+2*q[0],145-2*q[1])
A=lambda q:(420+2*q[0],324-2*q[1])
B=lambda q:(650+2*q[0],324-2*q[1])
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def cut(s,g,fn,mut,tag,removed=False):
    if mut!='no_'+tag+'_hatch':
        path=s.c.beginPath()
        for row in closed_loops(g['section']):
            p=[fn(z) for z in row];path.moveTo(*s.p(*p[0]))
            for z in p[1:]:path.lineTo(*s.p(*z))
            path.close()
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    if removed:outline(s,{'sharp':g['section'],'silhouette':[]},fn)
    else:outline(s,g['full'],fn)
def mark(s,xs,y,label,dy,mut,tag):
    if mut=='missing_'+tag:return
    if mut=='reverse_'+tag:dy=-dy
    for x in xs:
        draw_tick(s,(x,y),(-1 if x==xs[0] else 1,0),4,mut,first=(x,y)==(72,115),width=.8);s.line((x,y-dy*12),(x,y),s.thin);s.arrow(x,y,0,dy);s.text(x,y-dy*19,label,7)
def rough(s,a,b,v):
    s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d);draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def table(s,columns,y,rows,title):
    s.text((columns[0]+columns[-1])/2,y-5,title,4.2)
    for x in columns:s.line((x,y),(x,y+9*len(rows)),s.thin)
    for i in range(len(rows)+1):s.line((columns[0],y+9*i),(columns[-1],y+9*i),s.thin)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):s.text((columns[j]+columns[j+1])/2,y+6.5+9*i,v,3.5)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0264 Втулка с коническим профилем');s.rect(20,5,836,589,.60)
    if mut=='old_width':s.thin=.22
    solid=cq.importers.importStep(str(step)).val();f,t,c,a,b=views(solid)
    outline(s,f,F);outline(s,t,T);cut(s,c,C,mut,'C');cut(s,a,A,mut,'A',True);cut(s,b,B,mut,'B',True)
    s.text(400,42,'В-В',7);s.text(420,225,'А-А' if mut!='swap_sections' else 'Б-Б',7);s.text(650,225,'Б-Б' if mut!='swap_sections' else 'А-А',7)
    mark(s,(72,260),115,'А',1,mut,'A');mark(s,(72,260),79,'Б',1,mut,'B');mark(s,(72,263),315,'В',-1,mut,'C')
    s.vd(48,61,145,86,86,'42' if mut!='wrong_height' else '43')
    s.vd(500,115,145,476,476,'15' if mut!='wrong_a_station' else '16')
    s.vd(517,79,145,476,476,'33' if mut!='wrong_b_station' else '32')
    s.hd(332,468,174,145,145,'⌀68' if mut!='wrong_counter_d' else '⌀69')
    s.vd(430,133,145,468,468,'6' if mut!='wrong_counter_depth' else '7')
    s.center((170,52),(170,152),anchors=[(170,103)])
    for fn in (T,A,B):
        x,y=fn((0,0));s.center((x-90,y),(x+90,y),anchors=[(x,y)]);s.center((x,y-91),(x,y+91),anchors=[(x,y)])
    s.text(265,309,'0°',3.5)
    yflat=324+2*math.sqrt(42**2-38**2)
    s.hd(420,496,430,415,yflat,'38' if mut!='wrong_flat' else '37')
    t0=T(pt(42,-135).toTuple()[:2]);el=(170+120*math.cos(math.radians(-135)),315-120*math.sin(math.radians(-135)));s.leader(t0,el,(45,el[1]),'R42' if mut!='wrong_outer' else 'R43')
    p=points(15,11/12)[:6]
    for i,q in enumerate(p):
        x,y=A(q.toTuple()[:2]);dx,dy=[(-17,10),(-23,4),(-16,1),(-15,-2),(-20,0),(-23,4)][i]
        if mut=='cross_vertex_leaders' and i in (4,5):dx,dy=((-19,-8) if i==4 else (-15,12))
        e=(x+dx,y+dy);s.line((x,y),e,s.thin);s.text(e[0]-5,e[1]+1.5,str(i+1) if mut!='swap_vertex' or i!=2 else '4',3.5)
    rough(s,T(pt(42,-45).toTuple()[:2]),(265,413),'3,2' if mut!='wrong_out_ra' else '1,6')
    rough(s,C((-34,3)),(372,163),'3,2' if mut!='wrong_counter_ra' else '1,6')
    p1,p2=pt(18,128),pt(18,142);mid=(p1+p2)*.5
    rough(s,B(mid.toTuple()[:2]),(661,344),'1,6' if mut!='wrong_tooth_ra' else '3,2')
    rough(s,C((32,42)),(510,38),'3,2' if mut!='wrong_face_ra' else '1,6')
    cols=[547,584,628,680,729,779,825]
    rows=[('№','δ, град','R при 6','R при 15','R при 33','R при 42'),('1','-30','30','27,5','22,5','20'),('2','-15','30','27,5','22,5','20'),('3','-7','24','22','18','16'),('4','7','24','22','18','16'),('5','15','30','27,5','22,5','20'),('6','30','30','27,5','22,5','20')]
    if mut=='swap_station_values':rows[3]=('3','-7','24','18','22','16')
    if mut=='wrong_vertex_radius':rows[4]=('4','7','24','22','19','16')
    table(s,cols,79,rows,'Полярные координаты вершин (R, мм; Z, мм)')
    notes=['1. Z от нижнего торца на виде спереди. Сечения:','    А-А при Z=15 мм, Б-Б при Z=33 мм.','2. Оси 6 зубьев: φ=15°, 75°, 135°, 195°, 255°, 315°.','    Отсчет против часовой стрелки от луча 0° (к лыске).','3. δ — угол вершины от оси зуба; 1–6 соединить','    прямыми, крайние вершины соседних зубьев общие.','4. Одноименные вершины торцов профиля (Z=6-42 мм)','    соединить прямыми. Профиль авторский.','5. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','6. Материал, технология не заданы. Не для производства.']
    if mut=='wrong_phase_note':notes[2]='2. Оси 6 зубьев: φ=17°, 77°, 137°, 197°, 257°, 317°.'
    if mut=='wrong_station_note':notes[1]='    А-А при Z=33 мм, Б-Б при Z=15 мм.'
    if mut=='false_standard':notes[7]='    соединить прямыми. Профиль стандартного зацепления.'
    for i,x in enumerate(notes):s.text(652,445+i*8,x,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    if mut in ('field26_wrong_angle','field26_wrong_text','field26_missing'):
        oldrot=s.c.rotate;olddraw=s.c.drawCentredString;pending=[False]
        def rot(deg):
            if deg==180:pending[0]=True;deg=0 if mut=='field26_wrong_angle' else deg
            return oldrot(deg)
        def draw(x,y,tx,*a,**kw):
            if pending[0]:
                pending[0]=False
                if mut=='field26_missing':return
                if mut=='field26_wrong_text':tx='СПУРВ.0265'
            return olddraw(x,y,tx,*a,**kw)
        s.c.rotate=rot;s.c.drawCentredString=draw
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0264.step',ROOT/'SPURV-0264.pdf')
