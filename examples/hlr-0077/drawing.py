"""One A2 stepped plate, true HLR + two full cuts, enlarged L-profile detail."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
def F(p):return (65+2*p[0],100-2*p[1])
def T(p):return (65+2*p[0],265-2*p[1])
def A(p):return (335+2*p[0],100-2*p[1])
def B(p):return (335+2*p[0],198-2*p[1])
def I(p):return (382+2.5*(p[0]-15),310-2.5*(p[1]-15))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,only=False):
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path=s.c.beginPath();path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close();s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
    if not only:projection(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-5,y-direction*12,t,7)
def upper(n):return (n,'')
def clipseg(a,b,box):
    # Clip actual projected HLR edges to the enlarged-feature image window.
    lo,hi=0.,1.;dx=b[0]-a[0];dy=b[1]-a[1]
    for p,q in [(-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])]:
        if abs(p)<1e-12:
            if q<0:return None
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
            if lo>hi:return None
    if hi-lo<1e-7:return None
    return (a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy)
def detail(s,g,mutation=None):
    if mutation=='detail_wrong_scale':fn=lambda p:(382+2.0*(p[0]-15),310-2.0*(p[1]-15))
    else:fn=I
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            cr=clipseg(a,b,(14,14,68,44))
            if cr:s.line(fn(cr[0]),fn(cr[1]),.6)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0077','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();top,front,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0077 - Планка ступенчатая')
    s.rect(20,5,589,415,.6)
    projection(s,front,F);projection(s,top,T)
    cut(s,a,A,only=mutation=='A_section_only');cut(s,b,B,only=mutation=='B_section_only')
    s.text(440,18,'А-А',7);s.text(440,137,'Б-Б' if mutation!='ref' else 'А-А',7)
    X=lambda x:65+2*x;Z=lambda z:100-2*z;Y=lambda y:265-2*y
    s.hd(X(0),X(46),40,Z(20),Z(20),'46±0,1')
    s.vd(45,Z(20),Z(0),X(0),X(0),'20±0,05')
    s.vd(293,Z(12),Z(0),X(105),X(105),'12±0,05')
    # Base thickness and overall height independently define residual step of 8.
    # Top envelope and open side recess; all locations from named outer faces.
    s.hd(X(0),X(105),302,Y(0),Y(0),'105±0,1')
    s.vd(30,Y(62),Y(0),X(0),X(0),'62±0,1')
    s.hd(X(0),X(15),278,Y(0),Y(22),'15±0,15')
    s.vd(42,Y(15),Y(0),X(20),X(0),'15±0,15')
    s.hd(X(94),X(105),126,Y(47),Y(62),'11±0,1')
    s.vd(293,Y(54),Y(40),X(105),X(105),'14±0,1')
    s.vd(307,Y(40),Y(0),X(105),X(105),'40±0,15')
    # Recess inner radius physical edge, shelf visualized outside window.
    tip=T((97-3/math.sqrt(2),43-3/math.sqrt(2)))
    s.leader(tip,(243,155),(213,155),'R3±0,2')
    s.text(226,161,'2 скругления',3.3)
    # Holes have exact local centre-lines; dimensions in A-A, coordinates in the table.
    for (x,y,r,n) in ((9,7,5,'1'),(88,7,5.5,'2')):
        cx,cy=T((x,y));ext=2*r+4
        s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)])
        s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
        dx=1 if n=='1' else -1
        tip=(cx+dx*2*r/math.sqrt(2),cy+2*r/math.sqrt(2))
        bend=(cx+dx*19,cy+17);end=(bend[0]+dx*10,bend[1]);s.leader(tip,bend,end,n,4)
    for x in (54,285):
        mark(s,x,Y(7),'А',-1 if mutation!='wrong_trace' else 1);mark(s,x,Y(21),'Б',-1)
    # В: rounded thin enclosing line and shelf with matching Russian label.
    s.c.setLineWidth(.22*U);s.c.roundRect(*s.p(90,240),114*U,66*U,3*U,stroke=1,fill=0)
    detail_letter='I' if mutation=='old_detail_letter' else 'В'
    s.leader((90,180),(78,165),(63,165),detail_letter,7,False)
    # A-A: through hole diameters; countersink is actual cone, stepped bore actual shoulder.
    ax=lambda x:335+2*x;az=Z
    for x,r,rt,z,nom,topnom in ((9,3,5,20,'⌀6','⌀10'),(88,3.25,5.5,12,'⌀6,5','⌀11')):
        s.center((ax(x),az(z)-8),(ax(x),az(0)+7))
        s.hd(ax(x-r),ax(x+r),113,az(0),az(0),nom,upper('+0,1'))
        s.hd(ax(x-rt),ax(x+rt),42,az(z),az(z),topnom,upper('+0,2'))
    # Angle of the actual cone. Point to one conical boundary.
    s.leader(A((13,19)),(374,55),(401,55),'90°±1°' if mutation!='wrong_cone' else '100°±1°')
    # Narrow counterbore depth 2 with outward arrows; extension from shoulder/to opening.
    tx=553;ya,yb=az(12),az(10)
    s.line((ax(93.5),ya),(tx+2,ya),.22);s.line((ax(93.5),yb),(tx+2,yb),.22)
    s.line((tx,ya-7),(tx,yb+7),.22);s.arrow(tx,ya,0,1);s.arrow(tx,yb,0,-1);s.text(569,ya-2,'2±0,1',3.5)
    # Base flat Ra symbol on actual lower face, offset via a leader.
    s.leader((420,100),(415,120),(443,120),'',arrow=True);s.rough(415,120,'1,6')
    # B-B: real stepped opening; Ra wall address on left vertical wall cut.
    s.leader(B((15,7)),(365,214),(394,214),'',arrow=True);s.rough(365,214,'3,2' if mutation!='wrong_ra' else '6,3')
    # Enlarged actual HLR only for the L contour; separate window-size dimensions.
    s.text(447,226,detail_letter+' (2,5:1)',7)
    detail(s,top,mutation)
    ix=lambda x:I((x,15))[0];iy=lambda y:I((15,y))[1]
    s.hd(ix(15),ix(67),323,iy(17),iy(17),'52±0,1' if mutation!='window_size' else '53±0,1')
    s.vd(360,iy(43),iy(15),ix(17),ix(17),'28±0,1')
    s.hd(ix(15),ix(32),234,iy(41),iy(41),'17±0,1')
    s.vd(528,iy(27),iy(15),ix(65),ix(65),'12±0,1')
    # Radius is one of six physical fillets, note count explicitly.
    tip=I((17-2/math.sqrt(2),17-2/math.sqrt(2)))
    s.leader(tip,(397,290),(433,290),'R2±0,1');s.text(415,296,'6 скруглений',3.3)
    # General Ra; separately assigned machined underside and L-window walls.
    general_finish(s,tip=(524, 22),bracket_tip=(574, 20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565, 586, 17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Coordinates of hole axes from outer faces, separate addresses 1 and 2.
    s.text(163,319,'Координаты осей отверстий',4.2)
    cols=[26,65,123,181,300];ys=[324,334,344,354]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Обозначение входа'),('1','9','7','Зенковка'),('2','88' if mutation!='wrong_table' else '89','7','Цековка')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    # Text above stamp, no heading when the technical characteristic is absent.
    if mutation=='old_tt_heading':s.text(407,326,'Технические требования:',4,False)
    for yy,txt in [(332,'1. Координаты отсчитывать от левого и переднего торцов.'),
                   (338,'2. Размеры окна '+detail_letter+' — до теоретических пересечений прямых.'),
                   (344,'3. Ra 3,2 на всех стенках окна '+detail_letter+'; Ra 1,6 на нижней плоскости.'),
                   (350,'4. Заусенцы удалить. Кромки притупить до 0,2'+('' if mutation=='lost_mm' else ' мм')+'.'),
                   (356,'5. Учебное задание. Не для производства.')]:
        s.text(407,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Планка ступенчатая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0077.step',ROOT/'SPURV-0077.pdf')
