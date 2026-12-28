from roughness_symbol import general_finish
"""One-sheet A2 for the exact illustrative flanged nut."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);assert a['layout']=='stack';return a['upper'],a['lower']
def front(p):return (150+2*p[0],115-2*p[1])
def top(p):return (150+2*p[0],257-2*p[1])
def A(p):return (415+2*p[0],118-2*p[1])
def ordinary_entry(row):return len(row)>4 and all(abs(math.hypot(*p)-12.5)<1e-4 for p in row)
def outline(s,g,fn,suppress_entry=False):
    for line in g['sharp']+g['silhouette']:
        if suppress_entry and ordinary_entry(line):continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong_hatch=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong_hatch:
        for x in (391,437):path.rect(*s.p(x,90),2*U,45*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0075','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def pitch(s,cx=150,cy=257,r=64):
    # 27 complete long-gap-short-gap cycles; each hole centre is midpoint
    # of a long stroke, not gap; start at mathematical 0°, every 120°.
    cycle=360/27;unit=math.degrees(1/r);short=1.2*unit;gap=2*unit;long=cycle-short-2*gap
    for i in range(27):
        ang=i*cycle-long/2
        s.arc(cx,cy,r,ang,long,.22)
        s.arc(cx,cy,r,ang+long+gap,short,.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0075 - Гайка фланцевая регулировочная')
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top,suppress_entry=mutation!='show_entry_circle');cut(s,a,A,wrong_hatch=mutation=='hatch_to_major')
    s.text(415,15,'А-А',5 if mutation=='small_image_labels' else 7)
    X=lambda x:150+2*x;Z=lambda z:115-2*z;xa=lambda x:415+2*x;za=lambda z:118-2*z
    # External overall dimensions; hex wrench opening defined on plan.
    s.hd(X(-40),X(40),132,Z(0),Z(0),'⌀80±0,2')
    s.vd(53,Z(38),Z(0),X(-44/math.sqrt(3)),X(-40),'38±0,1')
    s.vd(247,Z(10),Z(0),X(40),X(40),'10±0,1')
    s.center((150,Z(38)-7),(150,Z(0)+7))
    # Top projection: ordinary entry chamfer circle suppressed per §9;
    # physical minor contour is retained. Nominal major radius is separate.
    if mutation!='missing_arc':
        s.arc(150,257,24,40,360 if mutation=='full_arc' else 270,.22)
    pitch(s)
    s.center((62,257),(238,257),anchors=[(150,257),(214,257)])
    s.center((150,169),(150,345),anchors=[(150,257)])
    for phi in (120,240):
        co,si=math.cos(math.radians(phi)),math.sin(math.radians(phi))
        s.center((150+49*co,257-49*si),(150+79*co,257-79*si),anchors=[(150+64*co,257-64*si)])
    # Plan hole indices correspond to exact polar table.
    for n,phi in enumerate((0,120,240),1):
        cx=150+64*math.cos(math.radians(phi));cy=257-64*math.sin(math.radians(phi))
        if n==1:tip=(cx+6.6/math.sqrt(2),cy-6.6/math.sqrt(2));bend=(246,235);end=(258,235)
        elif n==2:tip=(cx-6.6/math.sqrt(2),cy-6.6/math.sqrt(2));bend=(104,187);end=(91,187)
        else:tip=(cx-6.6/math.sqrt(2),cy+6.6/math.sqrt(2));bend=(104,327);end=(91,327)
        s.leader(tip,bend,end,str(n),3.7)
    for x in (61,239):mark(s,x,257,'А',1 if mutation=='reverse_cut_arrow' else -1)
    # Across flats: actual horizontal flanks Y=±22, width tolerance unilateral.
    bx=X(22/math.sqrt(3))
    s.vd(271,213,301,bx,bx,'44',dev(0,-.2))
    s.text(281,258,'Под ключ',3.3,False)
    # Actual retained section; symbolic internal thread data never inferred from BRep.
    # Major lines start at intersection with the entry cone (z37.5),
    # down to the actual authored full-profile boundary z14.
    ye,yb,yr=za(37.5),za(14),za(12)
    if mutation=='wrong_boundary':yb=za(13)
    if mutation=='wrong_runout':yr=za(11)
    for dx in (-1,1):
        s.line((415+dx*24,ye),(415+dx*24,yb),.22)
        s.line((415+dx*24,yb),(415+dx*22,yr),.22)
    if mutation=='half_boundary':
        s.line((391,yb),(393,yb),.6);s.line((437,yb),(439,yb),.6)
    else:s.line((391,yb),(439,yb),.6)
    # Nominal callout is attached to outer/major lines, not pilot.
    s.hd(391 if mutation!='minor_callout' else 393,439 if mutation!='minor_callout' else 437,30,ye,ye,'M24×2-6H' if mutation!='wrong_thread_text' else 'M24×1,5-6H')
    # Full-profile length is the conventional dimension from the entry face.
    s.vd(315,za(38),za(14),xa(-44/math.sqrt(3)),391,'24±0,1' if mutation!='wrong_thread_length' else '23±0,1')
    s.vd(570,za(12),za(0),xa(13),xa(40),'12±0,1' if mutation!='wrong_relief_depth' else '11±0,1')
    # Centre mark has open spaces only where actual annotations must be read.
    s.center((415,57),(415,111))
    s.center((415,33),(415,38),solid=True)
    s.center((415,132),(415,137),solid=True)
    # Entry shown chamfer: exterior opposing arrows on its axial endpoints.
    ex=401;y0,y1=za(38),za(36.5)
    s.line((xa(-12.5),y0),(ex+2,y0),.22);s.line((xa(-11),y1),(ex+2,y1),.22)
    s.line((ex,y0-7),(ex,y1+10),.22);s.arrow(ex,y0,0,1);s.arrow(ex,y1,0,-1)
    s.line((ex,y1+10),(435,y1+10),.22);s.text(418,y1+8,'1,5±0,1×45°',3.5)
    # Lower relief fit, actual cylindrical bore diameter (not thread major).
    s.hd(xa(-13),xa(13),142,za(.8),za(.8),'⌀26H8',dev(.033,0,True))
    # Shown exit chamfer of relief: separate axial witness and arrows.
    ex=402;y0,y1=za(.8),za(0)
    s.line((xa(-13),y0),(ex+2,y0),.22);s.line((xa(-13.8),y1),(ex+2,y1),.22)
    s.line((ex,y0-5),(ex,y1+11),.22);s.arrow(ex,y0,0,1);s.arrow(ex,y1,0,-1)
    s.line((ex,y1+11),(435,y1+11),.22);s.text(419,y1+9,'0,8±0,1×45°',3.5)
    # Cylindrical relief roughness, addressed to right bore wall.
    rough_lead(s,(441,105),(449,159),'1,6' if mutation!='wrong_ra' else '3,2')
    # 3 mounting holes, only one is intersected by A-A.
    s.center((479,za(10)-6),(479,za(0)+6))
    s.hd(472.4,485.6,132,za(0),za(0),'⌀6,6',dev(.1),short=True)
    s.text(479,141,'3 отв. сквозные',3.3)
    # Flange's upper face parallel to underside datum A; separate face and Ra.
    dx,dy=350,118
    s.poly([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='old_datum_orientation' else [(dx,dy+3.1),(dx-1.7,dy),(dx+1.7,dy)],fill=1)
    s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'А' if mutation=='repeat_datum' else 'Б',3.5)
    # Parallelism frame; symbol is geometric strokes, not arbitrary Unicode.
    x,y=518,76
    s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7))
    s.line((x+1.8,y+5.4),(x+4.0,y+1.6),.25);s.line((x+3.7,y+5.4),(x+5.9,y+1.6),.25)
    s.text(x+14.5,y+5.35,'0,05',3.3);s.text(x+25.5,y+5.35,'А' if mutation=='repeat_datum' else 'Б',3.3)
    s.line((518,79.5),(506,85),.22);s.line((506,85),(489,98),.22)
    dd=math.hypot(17,13);s.arrow(489,98,-17/dd,13/dd)
    rough_lead(s,(360,118),(375,153),'3,2')
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
    # Compact table fixes the phase relative to the actual hexagon.
    s.text(449,195,'Координаты центров отверстий',4.2)
    s.text(449,205,'Окружность центров ⌀64±0,1' if mutation=='missing_unit' else 'Окружность центров ⌀64±0,1 мм',3.5)
    s.text(449,214,'От правой вершины шестигранника,',3.3)
    s.text(449,221,'против часовой стрелки на виде сверху.',3.3)
    cols=[358,415,540];ys=[226,236,246,256,266]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','Угол ±0,5°'),('1','0°'),('2','120°' if mutation!='wrong_table' else '125°'),('3','240°')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.5)
    if mutation=='TT_heading':s.text(409,299,'Технические требования',3.3,False)
    for yy,txt in [(306,'1. Общие допуски по ГОСТ 30893.1-2002 - m.'),(314,'2. Резьба правая. Сбег резьбы до плоскости расточки.'),(322,'3. Заусенцы удалить. Масса по условной модели резьбы.'),(330,'4. Учебное задание. Не для производства.')]:
        s.text(27 if mutation=='TT_wrong_place' else 409,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Гайка фланцевая регулировочная',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0075.step',ROOT/'SPURV-0075.pdf')
