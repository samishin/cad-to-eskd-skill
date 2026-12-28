"""One-sheet A2 for a fixture flange, authentic HLR, two full cuts."""
import math,sys
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from drawing_numbers import deviation_display
from dimension_deviation_layout import draw_dimension_text
def top(p):return (153+2*p[0],155-2*p[1])
def A(p):return (433+2*p[0],130-2*p[1])
def B(p):return (433+2*p[0],266-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,only=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if only:
        for row in loops:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,axis,direction,label_size=7):
    if axis=='h':
        s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,label_size)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y-2 if y==266 else y-4,t,label_size)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0069','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0069 - Фланец установочный')
    solid=cq.importers.importStep(str(step)).val();t,a,b=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,t,top);cut(s,b if mutation=='wrong_A_projection' else a,A);cut(s,b,B)
    s.text(433,22,'А-А',7 if mutation!='small_image_labels' else 5);s.text(433,174,'Б-Б' if mutation!='ref' else 'А-А',7 if mutation!='small_image_labels' else 5)
    X,Y=lambda x:153+2*x,lambda y:155-2*y
    s.center((X(-54),Y(0)),(X(44),Y(0)),anchors=[(X(-35),Y(0)),(X(0),Y(0))])
    s.center((X(0),Y(54)),(X(0),Y(-54)),anchors=[(X(0),Y(38)),(X(0),Y(0))])
    # Each opening's centrelines with actual crossing anchors.
    for x,y in [(-35,0),(0,38),(24,-34)]:
        cx,cy=top((x,y));ext=18 if x==-35 else 13
        if x!=0:s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
        if y!=0:s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)])
    # Coordinates positive X right and positive Y up; separate from traces.
    s.line((268,88),(286,88),.22);s.arrow(286,88,1,0);s.text(289,85,'X',4)
    s.line((268,88),(268,70),.22);s.arrow(268,70,0,-1);s.text(272,69,'Y',4)
    # Position identifiers, only one counterbore per row.
    rt=math.sqrt(2)
    for x,y,r,label,dx,dy,bend,end in [
        (-35,0,14,'1',-1,-1,(60,128),(45,128)),
        (0,38,8.5,'2',1,-1,(172,65),(185,65)),
        (24,-34,8.5,'3',1,1,(222,244),(239,244))]:
        tip=(X(x)+dx*r/rt,Y(y)+dy*r/rt)
        if mutation=='wrong_hole_address' and label=='1':tip=(X(x)+dx*8.5/rt,Y(y)+dy*8.5/rt)
        s.leader(tip,bend,end,label,4)
    for x in (45,244):mark(s,x,155,'А','h',1 if mutation=='reverse_cut_arrow' else -1,label_size=4.2 if mutation=="small_image_labels" else 7)
    for y in (46,266):mark(s,153,y,'Б','v',-1,label_size=4.2 if mutation=="small_image_labels" else 7)
    # Section A-A. Actual cylinder/plane intersections and independently declared tolerances.
    xa=lambda x:433+2*x;za=lambda z:130-2*z
    s.center((xa(0),za(32)-6),(xa(0),za(0)+7),anchors=[(xa(0),za(16))])
    s.hd(xa(-18),xa(18),35,za(32),za(32),'⌀36',('+0,1',''))
    # Counterbore depth, tied to the actual right shoulder and top face.
    s.vd(420,za(32),za(24),xa(-18),xa(-18),'8±0,1' if mutation!='depth_label' else '9±0,1')
    s.vd(315,za(12),za(0),xa(-50),xa(-50),'12±0,1')
    s.vd(575,za(32),za(0),xa(26),xa(40),'32±0,1')
    # Bore fit as one compound glyph; zero not printed.
    left,right=xa(-12),xa(12)
    for x in [left,right]:s.line((x,za(24)),(x,46),.22)
    s.line((left,48),(right,48),.22);s.arrow(left,48,-1,0);s.arrow(right,48,1,0)
    dev=deviation_display(.03 if mutation=='wrong_fit' else .021,0,with_fit=True)
    s.dtext((left+right)/2,46.2,'⌀24H7',dev=(dev['upper'],dev['lower']))
    # Flat offset is from the bore axis, not the opposite truncated edge.
    s.hd(xa(0),xa(40),151,137,za(0),'40±0,1')
    s.leader((xa(26.5),za(31.5)),(499,56),(530,56),'1±0,1×45°')
    # Datum A, target is the actual bottom flat, avoid dimensional chains.
    dx,dy=350,130
    # ГОСТ Р 2.308-2023 п.6.4 рис.24а: основание на поверхности,
    # вершина направлена наружу к соединительной линии рамки.
    bx=dx+5 if mutation=='datum_displaced' else dx
    h=3.1 if mutation=='datum_old_scale' else 3.5;half=1.7 if mutation=='datum_old_scale' else h/math.sqrt(3)
    tri=[(bx-half,dy),(bx+half,dy),(bx,dy+h)]
    if mutation=='datum_tip':tri=[(dx,dy),(dx-half,dy+h),(dx+half,dy+h)]
    s.poly(tri,fill=1)
    s.line((dx,dy+h+(1 if mutation=='datum_stem_gap' else 0)),(dx,dy+8),.22)
    fw=4 if mutation=='datum_old_frame' else 3.5
    s.rect(dx-fw,dy+8,dx+fw,dy+15,.24);s.text(dx,dy+13.5,'Б' if mutation=='datum_label' else 'А',3.5)
    # Perpendicularity of flange flat to bottom datum, address is the flat x=40.
    s.frame(535,83,'0,05',(xa(40),za(6)),(526,112),kind='perp',old_symbol=mutation=='gdt_old_symbol',old_font=mutation=='gdt_old_font')
    # B-B section: different actual mounting hole from A-A, plus bore and boss.
    xb=lambda x:433+2*x;zb=lambda z:266-2*z
    s.center((xb(0),zb(32)-6),(xb(0),zb(0)+7),anchors=[(xb(0),zb(16))])
    s.hd(xb(-27),xb(27),187,zb(31),zb(31),'⌀54±0,05')
    s.hd(xb(-50),xb(50),294,zb(0),zb(0),'⌀100±0,2')
    s.leader((xb(-12.4),zb(.4)),(395,279),(363,279),'0,8±0,1×45°')
    # Roughness tied to cylindrical seat at z=14 and bottom face at x=+41.
    s.rough(xb(12),zb(14),'3,2' if mutation=='wrong_ra' else '1,6',rot=90)
    s.leader((515,266),(528,280),(552,280),'',arrow=True)
    s.rough(528,280,'3,2')
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Coordinate table: explicit diameters, depth tolerance and positive axes.
    s.text(162,283,'Координаты центров и размеры крепёжных отверстий',3.6)
    cols=[26,52,98,144,195,251,294];ys=[289,301,313,325,337]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    vals=[('Поз.','X±0,1','Y±0,1','Сквозное','Цековка','Глубина'),('1','-35','0','⌀8,5+0,1','⌀14+0,2','3±0,1'),('2','0','+38','⌀8,5+0,1','—','—'),('3','+25' if mutation=='wrong_table' else '+24','-34','⌀8,5+0,1','—','—')]
    for j,row in enumerate(vals):
        for i,v in enumerate(row):
            tx=(cols[i]+cols[i+1])/2;ty=ys[j]+8
            if j and i==3:s.dtext(tx,ty,'⌀8,5',dev=('+0,1',''))
            elif j==1 and i==4:s.dtext(tx,ty,'⌀14',dev=('+0,2',''))
            else:s.text(tx,ty,v,3.2)
    if mutation=='old_tt_header':s.text(405,302,'Технические требования',4.2,False)
    for yy,txt in [(359,'1. Неуказанные предельные отклонения: линейных ±0,2'+('' if mutation=='missing_tt_mm' else ' мм')+', углов ±1°.'),(367,'2. Координаты отверстий от оси посадки по направлениям X и Y.'),(375,'3. Цековка поз. 1 от верхнего торца фланца; остальные без цековки.'),(383,'4. Острые кромки притупить, заусенцы удалить.'),(391,'5. Учебное задание. Не для производства.')]:
        s.text(27 if mutation=="tt_left" else 405,yy if mutation=="tt_left" else yy-49,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Фланец установочный',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0069.step',ROOT/'SPURV-0069.pdf')
