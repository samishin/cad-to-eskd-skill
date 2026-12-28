"""One A1 paper-oriented vector drawing, true radial sections and authorial polar tables."""
import math
import cadquery as cq
from geometry import ROOT,views,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
def F(p):return (170+2*p[0],170-2*p[1])
def T(p):return (170+2*p[0],350-2*p[1])
def A(p):return (470+2*p[0],130-2*p[1])
def B(p):return (470+2*p[0],270-2*p[1])
def C(p):return (470+2*p[0],410-2*p[1])
def polar(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,mut=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not mut:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    outline(s,g['full'],fn)
def mark(s,tip,d,t):
    x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-9*dx,y-9*dy),(x,y),s.thin);s.arrow(x,y,dx,dy)
    if abs(dx)<.1:s.text(x,y-17*dy,t,7)
    else:s.text(x-16*dx,y-16*dy-1,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def datum_bottom(s,x,y,t,legacy=False):
    # ГОСТ Р 2.308-2023 прил. А: h equals dimension letter height; apex 60°.
    h=3 if legacy else 3.5;w=2 if legacy else h/math.sqrt(3);f=4 if legacy else 3.5
    s.poly([(x-w,y),(x+w,y),(x,y+h)],fill=1);s.line((x,y+h),(x,y+9),s.thin);s.rect(x-f,y+9,x+f,y+9+2*f,s.thin);s.text(x,y+15 if legacy else y+14.25,t,3.5)
def datum_axis(s,x,y,t,legacy=False):
    # Horizontal continuation of diameter dimension; base midpoint is at x+7.
    h=3 if legacy else 3.5;w=2 if legacy else h/math.sqrt(3);f=4 if legacy else 3.5
    s.line((x,y),(x+7,y),s.thin);s.poly([(x+7,y-w),(x+7,y+w),(x+7+h,y)],fill=1)
    s.line((x+7+h,y),(x+18,y),s.thin);s.rect(x+18,y-f,x+18+2*f,y+f,s.thin);s.text(x+18+f,y+2 if legacy else y+1.75,t,3.5)
def table(s,cols,y,rows,title):
    s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
    for x in cols:s.line((x,y),(x,y+9*len(rows)),s.thin)
    for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),s.thin)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,q,3.5)
def render(step,pdf,mut=None,*,body=None,view_data=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0240 - Фланец измерительный')
    if mut=='old_width':s.thin=.22;s.axis_width=.2
    body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,a,b,c=views(body) if view_data is None else view_data;s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);section(s,a,A,mut=='no_A_hatch');section(s,b,B,mut=='no_B_hatch');section(s,c,C,mut=='no_C_hatch')
    for fn,label,y in ((A,'А–А',68),(B,'Б–Б',200),(C,'В–В',328)):s.text(470,y,label if mut!='wrong_label' or fn!=C else 'Б–Б',7)
    # First-angle plan below front. OD from outside surfaces, base thickness from bottom and shoulder.
    s.hd(50,290,193,170,170,'⌀120±0,2' if mut!='wrong_OD' else '⌀121±0,2')
    s.vd(35,146,170,50,50,'12±0,1')
    s.center((170,100),(170,178),anchors=[(170,170)])
    # Three actual diameter-plane traces.
    for q in ((39,350),(301,350)):mark(s,q,(0,-1),'А')
    for q in ((170,219),(170,481)):mark(s,q,(-1,0),'Б')
    d=(1/math.sqrt(2),1/math.sqrt(2));d2=(-d[0],-d[1]) if mut=='reverse_C' else d
    for q in (T(polar(66,45)),T(polar(66,225))):mark(s,q,d2,'В')
    # Centres of actual through bore and two addressed blind holes.
    s.center((45,350),(295,350),anchors=[(170,350),(244,350)])
    s.center((170,225),(170,475),anchors=[(170,264),(170,350)])
    s.center((244,341),(244,359),anchors=[(244,350)])
    s.center((160,264),(180,264),anchors=[(170,264)])
    for p,bend,end,label in [(T(polar(49,22)),(289,302),(316,302),'П1'),(T(polar(55,100)),(138,208),(113,208),'П2'),(T(polar(46,240)),(109,460),(81,460),'П3')]:
        s.leader(p,bend,end,'П2' if mut=='swap_P1' and label=='П1' else label)
    s.leader((244+6/math.sqrt(2),350-6/math.sqrt(2)),(289,326),(320,326),'О1' if mut!='swap_O1' else 'О2')
    s.leader((170+8/math.sqrt(2),264-8/math.sqrt(2)),(200,218),(223,218),'О2')
    # Bore size and datums on actual A-A; datum Б specifically on continuation of diameter line.
    s.hd(430,510,152,130,130,'⌀40±0,1' if mut!='wrong_ID' else '⌀41±0,1')
    datum_bottom(s,390,130,'А' if mut!='swap_base' else 'Б',mut=='old_datum_size')
    datum_axis(s,510,152,'Б' if mut!='swap_axis_datum' else 'А',mut=='old_datum_size')
    for fn,base_y,h,ro,letter in ((A,130,8,49,'П1'),(B,270,14,55,'П2'),(C,410,20,46,'П3')):
        # Height from top of base (z=12) to each distinct sector land.
        x=fn((ro,0))[0];yy=base_y-24;top=yy-2*h
        s.vd(608,top,yy,x,590,(str(h)+'±0,1') if mut!='wrong_h'+letter[-1] else str(h+1)+'±0,1')
        s.center((470,top-6),(470,base_y+8))
        # One representative sector surface symbol; explicit TT gives all three.
    # Actual blind hole axes stop beyond true flat floors; no invented through holes.
    s.center((544,84),(544,114),anchors=[(544,99)])
    s.center((556,212),(556,246),anchors=[(556,229)])
    # Roughness on actual top face and actual central bore wall, repeated common values scoped in TT.
    rough(s,(A((45,20))),(560,77),'1,6' if mut!='wrong_land_ra' else '3,2')
    rough(s,(430,118),(412,174),'3,2')
    # Authorial polar coordinate table for distinct sectors, not a normative generic feature table.
    table(s,(35,73,125,177,242,307),505,[
      ('Поз.','R вн., мм','R нар., мм','φ нач.','φ кон.'),
      ('П1','26±0,1','49±0,1','-25°±0,5°','30°±0,5°'),
      ('П2','30±0,1','55±0,1','65°±0,5°','118°±0,5°'),
      ('П3','24±0,1','46±0,1','192°±0,5°','246°±0,5°' if mut!='wrong_P3_end' else '247°±0,5°')],'Радиусы и углы площадок')
    table(s,(640,677,721,758,794,831),375,[
      ('Поз.','R, мм','φ','⌀, мм','Глуб., мм'),
      ('О1','37±0,1','0°','6±0,1','9±0,1'),
      ('О2','43±0,1','90°±0,5°','8±0,1','11±0,1' if mut!='wrong_O2_depth' else '12±0,1')],'Глухие отверстия')
    notes=['1. Радиусы и углы от оси базы Б.',
           '2. Луч от базы Б к оси О1 задаёт 0°.',
           '    Углы от луча против часовой стрелки на плане.',
           '    Отрицательный угол — по часовой стрелке.',
           '3. О1, О2 глухие, с плоским дном; П3 без отверстий.',
           '    Глубина от торца соответствующей площадки.',
           '4. Ra 1,6 — верхние торцы П1, П2, П3.',
           '    Ra 3,2 — цилиндрические стенки отверстий.',
           '5. Остальные поверхности по общему Ra.',
           '6. Учебный лист. Не для производства.']
    if mut=='wrong_scope':notes[7]='    Ra 3,2 — торцы основания.'
    for i,q in enumerate(notes):s.text(652,447+8*i,q,3.5,False)
    if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
    form1(s,designation='СПУРВ.0240',name='Фланец измерительный',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0240.step',ROOT/'SPURV-0240.pdf')
