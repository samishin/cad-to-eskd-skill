"""A2: exact perpendicular axial sections and transverse section; symbolic external thread."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
NAME='Пробка переходная полая';SC=2.5
def A(p):return (145+SC*p[0],180-SC*p[1])
def B(p):return (350+SC*p[0],180-SC*p[1])
def top(p):return (145+SC*p[0],288-SC*p[1])
def G(p):return (350+SC*p[0],287-SC*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,*,removed=False,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:path.rect(*s.p(137,170),20*U,15*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if removed:
        for row in g['section']:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    # horizontal section trace, vertical viewing arrows
    s.line((x-2.5,y),(x+2.5,y),.7);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def mark_side(s,x,y,t,direction):
    # vertical section trace, horizontal viewing arrows
    s.line((x,y-2.5),(x,y+2.5),.7);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-4,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0110','volume_ref':'STEP, мм³; условный габарит резьбы','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def dev(hi):a=deviation_display(hi,0,with_fit=True);return a['upper'],a['lower']
def thread_axial(s,fn,wrong=False):
    # Convention: continuous minor-diameter thin lines inside external major contour.
    for sign in (-1,1):
        a,b=fn((sign*(18.0 if wrong else 17),12)),fn((sign*(18.0 if wrong else 17),38))
        s.line(a,b,.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0110 - '+NAME)
    solid=cq.importers.importStep(str(step)).val();t,a,b,g=views(solid)
    s.rect(20,5,589,415,.6);section(s,a,A,wrong=mutation=='wrong_hatch');section(s,b,B);outline(s,t,top);section(s,g,G,removed=True)
    thread_axial(s,A,wrong=mutation=='wrong_thread_line');thread_axial(s,B)
    s.arc(145,288,42.5,35,360 if mutation=='full_thread_arc' else 270,.23)
    s.text(145,23,'А-А',4 if mutation=='small_label' else 7);s.text(350,23,'Б-Б',7);s.text(350,238,'Г-Г',7)
    s.center((145,43),(145,74));s.center((145,83),(145,187));s.center((350,43),(350,187))
    X=lambda x:145+SC*x;Z=lambda z:180-SC*z;Y=lambda y:350+SC*y
    s.vd(38,Z(52),Z(0),X(-14),X(-25),'52±0,1')
    s.vd(55,Z(12),Z(0),X(-26),X(-25),'12±0,1')
    s.hd(X(-26),X(26),202,Z(2),Z(2),'⌀52±0,1')
    s.hd(X(-18),X(18),36,Z(26),Z(26),'M36×1,5-6g' if mutation!='wrong_thread' else 'M36×2-6g')
    s.vd(226,Z(38),Z(12),X(18),X(18),'26±0,1')
    # Relief width: short dimension with external arrows and separate text shelf.
    ya,yb=Z(41),Z(38);x=245
    s.line((X(16),ya),(x-2,ya),.22);s.line((X(16),yb),(x-2,yb),.22);s.line((x,ya-8),(x,yb+4),.22);s.arrow(x,ya,0,1);s.arrow(x,yb,0,-1);s.line((x,ya-8),(267,ya-8),.22);s.text(256,ya-9.5,'3±0,1',3.5)
    # Major/root/tip are distinct geometric diameters, not thread minor contour.
    for rr,z,txt,tx in [(16,39.5,'⌀32±0,1',144),(10,2,'⌀20±0,1',133)]:
        y0=Z(z);x0,x1=X(-rr),X(rr);s.line((x0,y0),(x1,y0),.22);s.arrow(x0,y0,-1,0);s.arrow(x1,y0,1,0);s.dtext(tx,y0-1.6,txt)
    s.vd(70,Z(10),Z(0),X(-10),X(-10.5),'10±0,1')
    s.hd(Y(-15),Y(15),36,Z(50),Z(50),'⌀30±0,1')
    # P1 radial bore: actual span between longitudinal walls and axial coordinate from bottom datum.
    p1a,p1b=Z(8.5),Z(3.5);x=259
    s.line((X(26),p1a),(x-2,p1a),.22);s.line((X(26),p1b),(x-2,p1b),.22);s.line((x,p1a-6),(x,p1b+4),.22);s.arrow(x,p1a,0,1);s.arrow(x,p1b,0,-1);s.line((x,p1a-6),(284,p1a-6),.22);s.text(271.5,p1a-7.5,'P1 ⌀5±0,1' if mutation!='wrong_p1' else 'P1 ⌀6±0,1',3.5)
    s.vd(279,Z(6),Z(0),X(26),X(25),'6±0,1')
    # External end chamfers on visible faces; same nominal both ends.
    s.leader(A((-25.5,.5)),(72,191),(27,191),'2 фаски 1±0,1×45°',3.5)
    s.leader(B((-6.25,51.75)),(304,43),(258,43),'2 фаски 0,5±0,1×45°',3.5)
    # B-B fit dimension from actual axial cylinder; lower datum symbol at left witness.
    s.hd(Y(-6),Y(6),199,Z(20),Z(20),'⌀12H7',dev(.018 if mutation!='wrong_fit' else .021))
    dx,dy=Y(-6),199;s.poly([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)],fill=1);s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'В',3.5)
    # P2: physical second channel span and its different axial location.
    p2a,p2b=Z(49),Z(43);x=423
    s.line((Y(15),p2a),(x-2,p2a),.22);s.line((Y(15),p2b),(x-2,p2b),.22);s.line((x,p2a-6),(x,p2b+4),.22);s.arrow(x,p2a,0,1);s.arrow(x,p2b,0,-1);s.line((x,p2a-6),(449,p2a-6),.22);s.text(436,p2a-7.5,'P2 ⌀6±0,1',3.5)
    s.vd(450,Z(46),Z(0),Y(15),Y(25),'46±0,1' if mutation!='wrong_p2_z' else '45±0,1')
    # Section G-G actual transverse at z46; labels and arrow direction are distinct from A/A and B/B.
    for xx in (Y(-15)-8,Y(15)+8):mark(s,xx,Z(46),'Г',-1 if mutation=='reverse_g' else 1)
    # Runout frame on the actual tip cylinder below the radial port.
    x,y=474,101;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7));s.line((x+1.6,y+5.4),(x+5.5,y+1.6),.25);s.arrow(x+5.5,y+1.6,.707,-.707);s.text(x+14.5,y+5.35,'0,1',3.3);s.text(x+25.5,y+5.35,'В',3.3)
    tip=B((15,42));bend=(465,88);s.line((474,104.5),bend,.22);s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n)
    # Top and transverse cut axes and perpendicular cutting arrows.
    s.center((75,288),(215,288),anchors=[(145,288)]);s.center((145,218),(145,358),anchors=[(145,288)])
    for xx in (70,220):mark(s,xx,288,'А',-1)
    for yy in (218,370):mark_side(s,145,yy,'Б',-1 if mutation!='reverse_b' else 1)
    s.center((305,287),(395,287),anchors=[(350,287)]);s.center((350,242),(350,332),anchors=[(350,287)])
    # Ra of P2 wall on the real removed section (not the adjacent outer surface).
    rough_lead(s,G((3,10)),(395,247),'3,2' if mutation!='wrong_ra' else '6,3')
    # Face Ra (both ends via TT) and bore Ra on a real section wall.
    rough_lead(s,A((20,0)),(222,215),'3,2')
    rough_lead(s,top((6/math.sqrt(2),-6/math.sqrt(2))),(228,320),'1,6')
    # Overall general Ra symbol.
    s.rough(540,31,'6,3');s.text(568,26,'(',4.0);s.text(587,26,')',4.0);s.line((572,23),(575,28),.22);s.line((575,28),(581,17),.22)
    tt=[(205,'1. Оси P1 и P2 в проекции на торец'),(213,'    образуют угол 90°±0,5°; выходы в осевой канал.'),(221,'2. Ra расточки ⌀20 и каналов P1, P2: 3,2.'),(229,'3. Обе торцевые поверхности: Ra 3,2.'),(237,'4. Общие допуски ГОСТ 30893.1-2002 - m.'),(245,'5. Резьба условная; сбег и обработка не заданы.'),(253,'6. Заусенцы удалить.'),(261,'7. Давление и герметичность не подтверждены.'),(269,'8. Масса не назначена по условной резьбе.'),(277,'9. Учебное задание. Не для производства.')]
    for yy,txt in tt:s.text(424,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2,5:1',page_format='А2',revision='01',blank_organization=True)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0110.step',ROOT/'SPURV-0110.pdf')
