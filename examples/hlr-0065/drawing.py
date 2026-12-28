"""One-sheet A2 full HLR sections. No production release."""
import math,sys
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
from roughness_symbol import general_finish
def dev(hi,lo,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);assert a['layout']=='stack' and not a['outer_parentheses'];return a['upper'],a['lower']
def front(p):return (50+2*p[0],120-2*p[1])
def top(p):return (50+2*p[0],304-2*p[1])
def A(p):return (540+2*p[0],120-2*p[1])
def B(p):return (344+2*p[0],265-2*p[1])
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
def mark(s,x,y,t,axis,direction):
    # Centre of declared trace mark; arrowhead meets thick stroke 2.5 mm from end.
    if axis=='h':
        s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-8 if y>290 else x-direction*12,y+7 if y>290 else y-4,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0065','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    legacy_glyphs=isinstance(mutation,str) and mutation.startswith('legacy_glyphs:')
    if legacy_glyphs:mutation=mutation.split(':',1)[1]
    s=S(pdf);s.c.setTitle('СПУРВ.0065 - Опора установочная с упором')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    cut(s,a,A,only=mutation=='section_not_cut');cut(s,b,B,only=mutation=='B_section_only')
    s.text(440,18,'А-А',7);s.text(416,157,'Б-Б' if mutation!='ref' else 'А-А',7)
    X=lambda x:50+2*x;Z=lambda z:120-2*z;T=lambda y:304-2*y
    # Overall and upright dimensions, measured from actual base.
    s.hd(X(0),X(100),132,Z(0),Z(0),'100±0,2')
    s.hd(X(0),X(8),28,Z(16),Z(40),'8±0,1',short=True)
    s.hd(X(8),X(32),31,Z(40),Z(40),'24±0,1')
    s.vd(33,Z(40),Z(0),X(8),X(0),'40±0,1')
    s.vd(262,Z(16),Z(0),X(100),X(100),'16±0,1')
    # Thread entry front, full diameter line thin on 3/4 circle; real pilot full circle.
    cx,cy=front((20,28));
    if mutation!='thread_arc_missing':s.arc(cx,cy,10,40,270,.22)
    s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)])
    s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)])
    # Metric designation is dimensioned at the nominal major diameter in B-B.
    s.hd(X(0),X(20),140,Z(0),cy,'20±0,1')
    s.vd(142,cy+2 if mutation=="glyph_wrong_28_address" else cy,Z(0),cx,X(32),'28±0,1',text_center=None if legacy_glyphs or mutation in ('glyph_old_28','glyph_old_all') else 103)
    # Top projection and actual hole-address identifiers.
    s.vd(33,T(72),T(0),X(0),X(0),'72±0,2')
    for x,y,r,label,dx,dy in [(58,30,26,'1',1,-1),(20,50,8.5,'2',-1,-1),(80,50,8.5,'3',1,-1)]:
        xx,yy=top((x,y));ext=r+3
        s.center((xx-ext,yy),(xx+ext,yy),anchors=[(xx,yy)])
        s.center((xx,yy-ext),(xx,yy+ext),anchors=[(xx,yy)])
        if label=='1':
            # Avoid crossing the A-A trace with leader; upper-right quadrant.
            tip=(xx-r/math.sqrt(2),yy-r/math.sqrt(2));bend=(xx-31,yy-35);end=(xx-43,yy-35)
        else:
            tip=(xx+dx*r/math.sqrt(2),yy+dy*r/math.sqrt(2));bend=(xx+dx*16,yy-17);end=(bend[0]+dx*10,bend[1])
        s.leader(tip,bend,end,label,4)
    for x in (43,257):mark(s,x,T(30),'А','h',-1 if mutation=='reverse_cut_arrow' else 1)
    for y in (153,311):mark(s,X(20),y,'Б','v',-1)
    # A-A: local x reversed, full HLR includes far upright silhouette.
    xa=lambda x:540-2*x;za=Z
    c=xa(58)
    if legacy_glyphs or mutation in ('glyph_old_ra','glyph_old_all'):s.center((c,za(16)-8),(c,za(0)+7))
    else:
        # Keep existing dash phase; truncate only the final 3mm to 4mm beyond the contour.
        from centerlines import center_segments
        for p,q in center_segments((c,za(16)-8),(c,za(0)+7)):
            if p[1]<124:s.line(p,(q[0],min(q[1],124)),.2)
    s.hd(xa(66),xa(50),143,Z(.8),Z(.8),'⌀16H7',dev(.027 if mutation=='wrong_fit' else .018,0,True))
    s.hd(xa(71),xa(45),76,Z(16),Z(16),'⌀26',dev(.2,0))
    s.vd(307,Z(16),Z(11),xa(71),xa(71),'5±0,1' if mutation!='depth_label' else '6±0,1')
    s.leader((xa(66.4),Z(.4)),(376,128),(350,128),'0,8±0,1×45°')
    if legacy_glyphs or mutation in ('glyph_old_ra','glyph_old_all'):
        s.rough(xa(50),Z(7),'3,2' if mutation=='wrong_ra' else '1,6',rot=90)
    else:s.rough(411,133,'3,2' if mutation=='wrong_ra' else '1,6')
    # B-B: actual retained left half, side thread. Minor diameter and cone
    # are real model; major diameter and full thread boundary are symbolic.
    Y=lambda y:344+2*y;W=lambda z:265-2*z
    s.center((Y(0)-7,W(28)),(Y(15)+5,W(28)))
    for d in (-1,1):
        s.line((Y(0),W(28+d*5)),(Y(8),W(28+d*5)),.22)
        s.line((Y(8),W(28+d*5)),(Y(8),W(28+d*4.25)),.6)
    # ГОСТ 2.311-68 п.12, рис.22: diameter line across both
    # nominal major limits, label on the shelf (not a single leader).
    if mutation=='bad_thread_designation':
        s.leader((344,199),(327,190),(278,190),'M10×1,5-6H')
    else:
        for y in (199,219):s.line((344,y),(323,y),.22)
        s.line((325,199),(325,219),.22)
        s.arrow(325,199,0,-1);s.arrow(325,219,0,1)
        s.line((325,199),(325,190),.22);s.line((325,190),(278,190),.22)
        s.text(301.5,188.4,'M10×1,5-6H',3.5)
    s.hd(Y(0),Y(8),172,W(40),W(33),'8±0,1',short=True)
    s.hd(Y(0),Y(12),161,W(40),W(28),'12±0,1')
    s.hd(Y(0),Y(18),278,W(16),W(16),'18±0,1')
    s.leader((Y(10),W(28+4.25)),(385,184),(417,184),'⌀8,5')
    # Enlarged local B-B feature, from the actual section curves, not a redrawn cone.
    s.circle(Y(13),W(28),11,.22)
    s.leader((Y(13)+8,W(28)-8),(398,172),(419,172),'В' if mutation!='roman_detail' else 'I',7,False)
    s.text(545,166,'В (5:1)' if mutation!='roman_detail' else 'I (5:1)',7)
    detail=lambda p:(520+5*(p[0]-9),210-5*(p[1]-28))
    # Clip only the section/outline in this derived detail; crop edges are not contours.
    if mutation!='missing_detail':
        s.c.saveState();cp=s.c.beginPath();cp.rect(*s.p(520,240),35*U,60*U);s.c.clipPath(cp,stroke=0,fill=0)
        cut(s,b,detail,only=True)
        s.c.restoreState()
        s.center((517,210),(554,210))
        # True angular arc centred on the drill tip, with legs on the cone walls.
        cone=4.25/math.tan(math.radians(59));ax,ay=detail((12+cone,28));ar=12
        s.arc(ax,ay,ar,121,118,.22)
        for deg,direction in ((121,-1),(239,1)):
            th=math.radians(deg);px=ax+ar*math.cos(th);py=ay-ar*math.sin(th)
            s.arrow(px,py,-direction*math.sin(th),-direction*math.cos(th))
        s.leader((ax+ar*math.cos(math.radians(215)),ay-ar*math.sin(math.radians(215))),(554,250),(580,250),'118°±1°',arrow=False)
    s.center((Y(50),W(16)-6),(Y(50),W(0)+5))
    s.hd(Y(50)-8.5,Y(50)+8.5,284,W(0),W(0),'⌀8,5',dev(.1,0),short=True)
    s.text(465,294,'2 отв. сквозные',3.3)
    # Bottom datum + perpendicularity of front of upright to base: frame
    # in B-B, anchored to actual front vertical face.
    dx,dy=420,265
    s.poly([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='datum_old_orientation' else [(dx-1.7,dy),(dx+1.7,dy),(dx,dy+3.1)],fill=1)
    s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'А',3.5)
    s.frame(278,173,'0,05',(344,W(37.5)),(333,181),kind='perp')
    s.leader((477,265),(510,276),(535,276),'',arrow=True);s.rough(510,276,'3,2')
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Address table, no invented tolerances.
    s.text(151,319,'Координаты центров от левого и переднего торцов',3.5)
    cols=[26,65,123,181,250];ys=[324,334,344,354,364]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Отверстие'),('1','80' if mutation=='wrong_table' else '58','30','⌀16H7'),('2','20','50','⌀8,5'),('3','80','50','⌀8,5')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    # ГОСТ Р 2.316-2023 §§6.2, 6.9: no heading without technical characteristics; above title block.
    if mutation=='tt_header':s.text(405,313,'Технические требования',3.3,False)
    for yy,txt in [(325,'1. Неуказанные предельные отклонения: линейных ±0,2 мм, углов ±1°.'),(333,'2. Резьба правая. Глубина сверления указана до начала конуса.'),(341,'3. Заусенцы удалить. Масса по условной модели резьбы.'),(349,'4. Учебное задание. Не для производства.')]:
        s.text(405,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Опора установочная с упором',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    if not legacy_glyphs and mutation not in ('glyph_old_ra','glyph_old_all'):
        tip=(450,98) if mutation=='glyph_wrong_ra_surface' else (440,106)
        elbow=(434,133);end=(411,133)
        s.line(tip,elbow,.22);s.line(elbow,end,.22)
        dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0065.step',ROOT/'SPURV-0065.pdf')
