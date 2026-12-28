"""A2 real orthogonal views and two full sections from STEP."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
def F(p):return (62+2*p[0],74-2*p[1])
def T(p):return (62+2*p[0],296-2*p[1])
def A(p):return (354+2*p[0],100-2*p[1])
def B(p):return (354+2*p[0],217-2*p[1])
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
    s.c.setTitle('СПУРВ.0141 - Фланец приборной крышки');s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,t,T)
    cut(s,a,A,hatch=mutation!='no_hatch')
    cut(s,a if mutation=='swapped_cut' else b,B)
    s.text(454,23,'А-А',3.5 if mutation=='small_label' else 7);s.text(454,155,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    s.hd(62,262,24,34,34,'100±0,1' if mutation!='wrong_length' else '99±0,1')
    s.vd(40,96,296,62,62,'100±0,1')
    s.vd(278,34,74,262,262,'20±0,1')
    for h in [R['central_bore']]+R['holes']:
        x,y=T(h['xy']);ext=h.get('counterbore_diameter_mm',h['diameter_mm'])+4
        if not (mutation=='missing_axis' and h.get('id')=='2'):s.center((x-ext,y),(x+ext,y),anchors=[(x,y)])
        s.center((x,y-ext),(x,y+ext),anchors=[(x,y)])
    # Full sections: A through centre, B through the two distinct right holes.
    for x in (51,273):mark(s,(x,196),(1,0),(0,-1),'А')
    for y in (86,305):mark(s,(242+(2 if mutation=='wrong_cut' else 0),y),(0,1),(-1,0),'Б')
    for h,el,end in zip(R['holes'],[(106,283),(219,285),(214,118),(111,114)],[(120,283),(206,285),(200,118),(125,114)]):
        x,y=h['xy'];rr=h.get('counterbore_diameter_mm',h['diameter_mm'])/2
        k=1 if x<50 else -1
        tip=T((x+k*rr/math.sqrt(2),y+rr/math.sqrt(2)))
        if mutation=='wrong_hole_address' and h['id']=='2':tip=T((90-6/math.sqrt(2),88+6/math.sqrt(2)))
        s.leader(tip,el,end,'3' if mutation=='wrong_hole_label' and h['id']=='2' else h['id'],3.5)
    tip=T((76+9/math.sqrt(2),69+9/math.sqrt(2)));s.leader(tip,(281,139),(294,139),'П',4.2)
    s.center((454,52),(454,108))
    for x in (378,530):s.center((x,169),(x,225))
    # Central bore diameters and independent step depth.
    s.hd(414,494,44,60,60,'⌀40±0,1' if mutation!='wrong_central_dia' else '⌀39±0,1')
    s.hd(430,478,116,100,100,'⌀24±0,1')
    s.vd(484,60,76,494,494,'8±0,1' if mutation!='wrong_central_depth' else '9±0,1')
    s.text(454,130,'Центр расточки X=50, Y=50' if mutation!='wrong_bore_center' else 'Центр расточки X=51, Y=50',3.5)
    # Table defines each distinct mounting hole, and closed noncircular groove.
    s.text(148,312,'Отверстия — координаты и глубины',4.2)
    cols=[32,48,80,112,144,177,218,264]
    y0=317
    for x in cols:s.line((x,y0),(x,y0+50),.55 if x in (cols[0],cols[-1]) else .24)
    for i in range(6):s.line((cols[0],y0+10*i),(cols[-1],y0+10*i),.55 if i in (0,5) else .24)
    rows=[('Отв.','X, мм','Y, мм','⌀, мм','Гл., мм','⌀ цек., мм','Гл. цек., мм')]
    for h in R['holes']:
        x,y=h['xy'];d=h['diameter_mm'];dep='Скв.' if h['depth_mm']==20 else str(h['depth_mm']);cb=str(h.get('counterbore_diameter_mm','—'));cd=str(h.get('counterbore_depth_mm','—'))
        if mutation=='wrong_hole_depth' and h['id']=='2':dep='7'
        if mutation=='wrong_hole_dia' and h['id']=='4':d=8
        if mutation=='wrong_hole_xy' and h['id']=='4':x=10
        if mutation=='wrong_cb' and h['id']=='3':cd='6'
        rows.append((h['id'],str(x),str(y),str(d),dep,cb,cd))
    if mutation=='swap_rows':rows[2],rows[4]=rows[4],rows[2]
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(336,312,'Паз П: центр X=50, Y=50',4.0)
    cc=[276,310,337,364,394];yy=317
    for x in cc:s.line((x,yy),(x,yy+30),.55 if x in (cc[0],cc[-1]) else .24)
    for j in range(4):s.line((cc[0],yy+10*j),(cc[-1],yy+10*j),.55 if j in (0,3) else .24)
    rr=[('Контур','Lx, мм','Ly, мм','R, мм'),('Наруж.','70','56','9' if mutation!='wrong_groove_r' else '8'),('Внутр.','60','46','4')]
    for j,row in enumerate(rr):
        for i,txt in enumerate(row):s.text((cc[i]+cc[i+1])/2,yy+7+10*j,txt,3.3)
    s.text(276,355,'Глубина 3,5 мм' if mutation!='wrong_groove_depth' else 'Глубина 4 мм',3.5,False)
    s.text(32,378,'X — от левой, Y — от нижней грани на виде сверху.',3.5,False)
    s.text(32,386,'Глубины — от верхней плоскости; углы паза скруглены.',3.5,False)
    s.text(32,394,'Отверстия 2 и 4 — глухие с плоским дном.',3.5,False)
    notes=['1. Учебные неуказанные предельные отклонения',
           '    линейных размеров ±0,1 мм, углов ±0,5°.',
           '2. Материал, шероховатость и сопряжения',
           '    не заданы. Назначение паза не утверждено.',
           '3. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[1]='    линейных размеров ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,310+8*i,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0141.step',ROOT/'SPURV-0141.pdf')
