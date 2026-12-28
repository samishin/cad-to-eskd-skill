"""One-sheet A2 with actual HLR and full cuts from exact STEP."""
import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from drawing_numbers import deviation_display
def front(p):return (50+2*p[0],111-2*p[1])
def top(p):return (50+2*p[0],302-2*p[1])
def A(p):return (345+2*p[0],111-2*p[1])
def B(p):return (520+2*p[0],273-2*p[1])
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
        s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-2 if x==45 else x-4,y+20 if x==45 else y-direction*11,t,label_size)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y-2.5 if y==314 else y-4,t,label_size)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0068','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def dev(hi,lo,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0068 - Корпус измерительного прибора')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    cut(s,a,A);cut(s,b,B,only=mutation=='wrong_section')
    s.text(445,20,'А-А',7 if mutation!='small_image_labels' else 5);s.text(450,154,'В-В' if mutation=='wrong_caption' else 'Б-Б',7 if mutation!='small_image_labels' else 5)
    X=lambda x:50+2*x;Z=lambda z:111-2*z;T=lambda y:302-2*y
    s.hd(X(0),X(100),26,Z(38),Z(38),'100±0,2')
    s.vd(33,Z(38),Z(0),X(0),X(0),'38±0,2')
    s.hd(X(70),X(94),130,Z(10),Z(10),'24±0,1')
    s.hd(X(94),X(100),140,Z(10),Z(0),'6±0,1',short=True)
    s.vd(265,Z(25),Z(7),X(91),X(91),'18±0,1')
    s.vd(278,Z(7),Z(0),X(91),X(100),'7±0,1')
    # Centre of frontal drilling and actual pocket round.
    cx,cy=front((82,16))
    s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)])
    s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)])
    s.leader((cx+8/math.sqrt(2),cy-8/math.sqrt(2)),(224,45),(245,45),'3')
    s.leader(front((91+3/math.sqrt(2),22+3/math.sqrt(2))),(252,50),(283,50),'R3 (4 места)')
    # Dimensions of top view and rounded pocket.
    s.vd(29,T(70),T(0),X(0),X(0),'70±0,2')
    s.vd(38,T(54),T(10),X(17),X(17),'44±0,1')
    s.vd(38,T(10),T(0),X(17),X(0),'10±0,1')
    s.hd(X(12),X(65),315,T(15),T(15),'53±0,1')
    s.hd(X(0),X(12),326,T(0),T(15),'12±0,1')
    cx,cy=top((35,32));u=12
    s.center((cx-u-4,cy),(cx+u+4,cy),anchors=[(cx,cy)])
    s.center((cx,cy-u-4),(cx,cy+u+4),anchors=[(cx,cy)])
    s.leader((cx-u/math.sqrt(2),cy-u/math.sqrt(2)),(95,222),(83,222),'1')
    cx,cy=top((82,48));u=10
    s.center((cx-u-4,cy),(cx+u+4,cy),anchors=[(cx,cy)])
    s.center((cx,cy-u-4),(cx,cy+u+4),anchors=[(cx,cy)])
    s.leader((cx+u/math.sqrt(2),cy-u/math.sqrt(2)),(237,180),(250,180),'2')
    s.leader(top((60+5/math.sqrt(2),49+5/math.sqrt(2))),(177,180),(205,180),'R5 (4 места)')
    # Cut trace marks in actual top view, not on separate projections.
    for xx in (45,258):mark(s,xx,T(32),'А','h',1 if mutation=='reverse_cut' else -1,label_size=4.2 if mutation=="small_image_labels" else 7)
    for yy in (156,314):mark(s,X(82),yy,'Б','v',1,label_size=4.2 if mutation=="small_image_labels" else 7)
    # A-A crosses through seat and cavity. x maps to right, z maps up.
    AX=lambda x:345+2*x
    s.vd(557,Z(38),Z(18),AX(65),AX(65),'20±0,1' if mutation!='wrong_depth' else '21±0,1')
    s.center((AX(35),Z(18)-6),(AX(35),Z(0)+7))
    s.hd(AX(29),AX(41),134,Z(.6),Z(.6),'⌀12H7',dev(.027 if mutation=='wrong_fit' else .018,0,True))
    s.leader((AX(41.3),Z(.3)),(450,124),(500,124),'0,6±0,1×45°')
    # Roughness on actual cylindrical wall and pocket bottom.
    s.rough(AX(41),Z(1.5),'3,2' if mutation=='wrong_ra' else '1,6',rot=90)
    s.leader((AX(50),Z(18)),(427,51),(452,51),'',arrow=True);s.rough(427,51,'3,2')
    # Datum bottom and face parallelism relative to A; frame not a size tolerance.
    dx,dy=510,111
    s.poly([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='old_datum_orientation' else [(dx,dy+3.1),(dx-1.7,dy),(dx+1.7,dy)],fill=1)
    s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'А',3.5)
    s.rect(500,21,529,28,.24);s.line((507,21),(507,28));s.line((522,21),(522,28))
    s.line((502,26),(504,23),.24);s.line((504.5,26),(506.5,23),.24);s.text(514.5,26.35,'0,05',3.3);s.text(525.5,26.35,'А',3.3)
    s.line((529,24.5),(535,29),.22);s.line((535,29),(535,35),.22);s.arrow(535,35,0,1)
    # B-B: true section through both differently oriented blind drillings.
    Y=lambda y:520-2*y;BZ=lambda z:273-2*z
    s.center((Y(48),BZ(38)-6),(Y(48),BZ(21)-(-5)))
    s.center((Y(14)+8,BZ(16)),(Y(28.4034)-6,BZ(16)))
    s.hd(Y(14),Y(0),180,BZ(25),BZ(25),'14±0,1')
    s.hd(Y(26),Y(14),169,BZ(20),BZ(20),'12±0,1' if mutation!='wrong_side_depth' else '11±0,1')
    s.hd(Y(53),Y(43),185,BZ(38),BZ(38),'⌀10±0,1')
    s.vd(367,BZ(38),BZ(25),Y(53),Y(53),'13±0,1')
    s.leader((Y(20),BZ(12)),(473,287),(503,287),'⌀8±0,1')
    s.rough(Y(48)+10,BZ(26),'3,2',rot=90)
    s.leader((Y(14),BZ(22)),(542,221),(568,221),'',arrow=True);s.rough(542,221,'3,2')
    general_finish(s,tip=(527, 19),bracket_tip=(574, 17),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565, 586, 14),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Addresses, independent co-ordinates (not redundant chains).
    s.text(158,338,'Координаты осей от левого, переднего и нижнего торцов',3.4)
    cols=[26,65,123,181,239,297];ys=[342,352,362,372,382]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Z±0,1','Размеры'),('1','35','32','-','см. А-А'),('2','82','48' if mutation!='wrong_coord' else '49','-','см. Б-Б'),('3','82','-','16','см. Б-Б')]
    if mutation=='duplicate_size_table':rows=[('Поз.','X±0,1','Y±0,1','Z±0,1','Размер'),('1','35','32','-','⌀12H7'),('2','82','48','-','⌀10'),('3','82','-','16','⌀8')]
    if mutation=='wrong_view_table':rows[1]=('1','35','32','-','см. Б-Б')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(27,393,'Глубины глухих отверстий - до начала конуса.',3.4,False)
    s.text(27,402,'Карманы: радиусы скруглений заданы на видах.',3.4,False)
    if mutation=='old_tt_header':s.text(405,302,'Технические требования',4.2,False)
    for i,txt in enumerate(['1. Неуказанные предельные отклонения: линейных ±0,2'+('' if mutation=='missing_tt_mm' else ' мм')+', углов ±1°.',
      '2. Угол конусов доньев отверстий 2 и 3: 118°±1°.',
      '3. Стенки и дно карманов, отверстия 2 и 3: Ra 3,2.',
      '4. Заусенцы удалить.',
      '5. Учебное задание. Не для производства.']):
        s.text(405 if mutation!="tt_left" else 306,310+8*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Корпус измерительного прибора',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0068.step',ROOT/'SPURV-0068.pdf')
