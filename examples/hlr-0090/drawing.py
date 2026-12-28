"""One A2. Authentic HLR, axial/radial/offset cuts, enlarged true pocket detail."""
from pathlib import Path
import math
import cadquery as cq
from geometry import ROOT,R,rot,views,rib_exclusion,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(145+2*p[0],112-2*p[1])
def T(p):return(145+2*p[0],238-2*p[1])
def A(p):return(440+2*p[0],110-2*p[1])
def B(p):return(385+p[0],184-p[1])
def C(p):return(520+p[0],168-p[1])
def D(p):return(520+4*(p[0]-35),240-4*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,exclude=(),full=True):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops+list(exclude):
        a=[fn(q) for q in row];path.moveTo(*s.p(*a[0]))
        for p in a[1:]:path.lineTo(*s.p(*p))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if full:outline(s,g['full'],fn)
    else:
        for row in loops:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    for row in exclude:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def trace(s,x,y,t,direction,label_dx=-4):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x+label_dx,y-direction*13,t,7)
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);delta=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*delta);s.arrow(*tip,delta[0]/n,delta[1]/n);s.rough(*bend,ra)
def cast_rough(s,x,y):
    # ГОСТ 2.309: поверхность, полученная без снятия слоя материала.
    s.line((x-2.5,y-4),(x,y),.22);s.line((x,y),(x+4.5,y-7.8),.22)
    s.circle(x,y-2.1,1.05,.22);s.line((x+4.5,y-7.8),(x+28,y-7.8),.22);s.text(x+16,y-3.1,'Ra 12,5',3.5)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0090','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7100 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rframe(s):
    # Перпендикулярность оси расточки к плоскости Е, условие авторского задания.
    x,y=497,18.5;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7),.24);s.line((x+22,y),(x+22,y+7),.24)
    s.line((x+1.5,y+5.4),(x+5.5,y+5.4),.25);s.line((x+3.5,y+1.6),(x+3.5,y+5.4),.25)
    s.text(x+14.5,y+5.4,'⌀0,05',3.2);s.text(x+25.5,y+5.4,'Е',3.5)
    # Frame connects to continuation of seat's diameter dimension; avoid invented datum assignment.
    s.line((x,y+3.5),(482,y+3.5),.22)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0090 - Корпус подшипниковый')
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,t,T)
    cut(s,a,A,exclude=[] if mutation=='rib_hatched' else rib_exclusion())
    cut(s,b,B,full=False if mutation!='B_full' else True)
    cut(s,c,C)
    s.text(440,13,'А-А',7);s.text(385,140,'Б-Б',7);s.text(415,140,'(1:1)',3.5);s.text(505,125,'В-В',7);s.text(536,125,'(1:1)',3.5)
    # Main overall dimensions; symmetric base/axis position from common centre.
    s.hd(81,209,22,36,36,'⌀64±0,3')
    s.vd(289,36,112,209,255,'38±0,1')
    s.vd(270,88,112,255,255,'12±0,1')
    s.center((145,30),(145,120),anchors=[(145,74)])
    for xx in (28,278):trace(s,xx,76,'Б',1)
    # Plan, centred main body and rectangular flange.
    s.center((30,238),(257,238),anchors=[(145,238)])
    s.center((145,143),(145,336),anchors=[(145,238)])
    s.hd(35,255,345,328,328,'110±0,3')
    s.vd(289,148,328,255,255,'90±0,3')
    # Hole pattern dimensions measured between actual axes.
    s.hd(57,233,141,170,170,'88±0,1')
    s.vd(270,170,306,233,233,'68±0,1')
    for xx in (57,233):
        for yy in (170,306):
            s.center((xx-9,yy),(xx+9,yy),anchors=[(xx,yy)]);s.center((xx,yy-9),(xx,yy+9),anchors=[(xx,yy)])
    tip=T((-44-3.5/math.sqrt(2),-34+3.5/math.sqrt(2)))
    bend=(63,320);end=(108,320);s.line(tip,bend,.22);s.line(bend,end,.22)
    dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.dtext(85,318,'4 отв. ⌀7',dev=('+0,2',''))
    # A-A through radial rib 1, V-V through real offset pocket at y=24.
    for xx in (30,259):trace(s,xx,238,'А',-1,0 if xx==259 else -4)
    for xx in (30,259):trace(s,xx,190,'В',-1,0 if xx==259 else -4)
    # Explicit datum axes for angular table; X follows the positive ray and Y upward.
    s.text(258,231,'X',4);s.text(151,148,'Y',4);s.text(151,243,'O',3.5)
    for rr in R['ribs']:
        i,phi,L=rr['id'],rr['azimuth'],rr['toe_radius'];q=T(rot(L,0,phi))
        if i=='2' and mutation=='wrong_rib_label':q=T(rot(43,0,265))
        end,bend={'1':((250,218),(234,218)),'2':((57,191),(73,191)),'3':((194,337),(168,337))}[i]
        s.leader(q,bend,end,i,4.2)
        if phi!=0:s.center(T(rot(19,0,phi)),T(rot(L+1,0,phi)))
    # Pocket address in plan, actual centreline and leader P.
    x,y=T((35,24));s.center((x-21,y),(x+21,y),anchors=[(x,y)]);s.center((x,y-21),(x,y+21),anchors=[(x,y)])
    # True axial section: pilot below seat. Bore diameter lines anchored to actual sides.
    s.hd(398,482,22,36,36,'⌀42',dev=('+0,025',''))
    s.hd(412,468,120,110,110,'⌀28',dev=('+0,1',''))
    s.vd(559,34,52,482,482,'9±0,1')
    s.center((440,28),(440,113),anchors=[(440,72)])
    s.leader(A((21.5,37.5)),(502,32),(546,32),'1±0,1×45°',3.5)
    # Seat, pilot, and two explicitly machined end surfaces.
    rough_lead(s,A((-21,33)),(343,25),'1,6')
    
    rough_lead(s,A((-52.5,0)),(345,137),'3,2')
    s.rough(383,34,'3,2')
    # Bottom plane datum and explicit seat-axis perpendicularity.
    dx,dy=361,110;s.poly(([(dx,dy),(dx-1.6,dy+3),(dx+1.6,dy+3)] if mutation=='old_planar_datum' else [(dx-1.6,dy),(dx+1.6,dy),(dx,dy+3)]),fill=1);s.line((dx,dy+3),(dx,dy+9),.22);s.rect(dx-4,dy+9,dx+4,dy+16,.24);s.text(dx,dy+14.5,'Е',3.5)
    if mutation!='wrong_frame':rframe(s)
    else:s.text(520,70,'0,5',3.5)
    # C-C full projection has true extra pocket depth. Source detail selection
    # encircles real material/void in the section, then cut crop is enlarged.
    s.circle(555,162,12,.22);s.line((565,155),(570,142),.22);s.line((570,142),(584,142),.22);s.text(577,140,'Г',7)
    s.text(451,181,'Г',7);s.text(469,181,'(4:1)',3.5)
    s.c.saveState();clip=s.c.beginPath();clip.circle(*s.p(520,216),48*U);s.c.clipPath(clip,stroke=0,fill=0)
    cut(s,c,D,full=False);s.c.restoreState()
    # Actual detailed two counterbore diameters and independent depth dimensions.
    s.hd(484,556,186,192,192,'⌀18',dev=('+0,1',''))
    s.hd(492,548,247,216,216,'⌀14',dev=('+0,1',''))
    s.vd(573,192,216,556,548,'6±0,1' if mutation!='wrong_pocket_depth' else '7±0,1')
    s.vd(467,192,200,484,484,'2±0,1')
    s.center((520,188),(520,243),anchors=[(520,215)])
    # Rib coordinates and dimensions. Nominal slope = angle of the roof
    # relative to the flange top; theta measured counterclockwise from +X.
    cols=[294,311,356,412,463,520,582];ys=[252,263,274,285,296]
    s.text(365,248,'Координаты и размеры рёбер',4.2)
    for x0 in cols:s.line((x0,ys[0]),(x0,ys[-1]),.5 if x0 in (cols[0],cols[-1]) else .22)
    for y0 in ys:s.line((cols[0],y0),(cols[-1],y0),.5 if y0 in (ys[0],ys[-1]) else .22)
    rows=[('Поз.','φ, град','L, мм','b, мм','α, град','Роль'),('1',"0°±30'",'50±0,3','8±0,2','45°±1°','Ребро'),
          ('2',"125°±30'" if mutation!='wrong_rib_angle' else "135°±30'",'47±0,3','6±0,2','35°±1°','Ребро'),
          ('3',"265°±30'",'43±0,3','10±0,2','50°±1°','Ребро')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+8,v,3.2)
    for yy,txt in [(302,'φ - от +OX против часовой стрелки; L - от O до носка; b - поперёк оси.'),
                   (308,'α - угол верхней грани ребра к поверхности фланца.'),
                   (314,'Карман: X = +35±0,1 мм; Y = +24±0,1 мм.'),
                   (320,'Оси 4 отверстий симметричны относительно OX и OY.')]:
        # place below the coordinate table; no arbitrary process inference
        s.text(294,yy,txt,3.0,False)
    # TT above stamp occupies left of right block only? Keep entire right stamp zone free.
    for yy,txt in [(326,'1. Неуказанные допуски обработанных размеров по ГОСТ 30893.1-2002 - m.'),
                    (332,'2. Ra 12,5 - необрабатываемые литые поверхности; Ra 3,2 -'),
                    (338,'    торцы, сквозной центральный канал и поверхности кармана.'),
                    (344,'3. Ra 6,3 - 4 крепёжных отверстия. Кромки притупить до 0,3 мм.'),
                    (350,'4. Литейная заготовка, припуски, радиусы и уклоны не утверждены.'),
                    (356,'5. Учебное задание. Не для производства.')]:
        s.text(405,yy,txt,3.0,False)
    cast_rough(s,548,16)
    # Исключения из общего обозначения заданы на изображениях / в ТТ.
    s.text(577.5,13,'(',4);s.text(587,13,')',4);s.line((579.5,10),(582,14),.22);s.line((582,14),(586,7),.22)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Корпус подшипниковый',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0090.step',ROOT/'SPURV-0090.pdf')
