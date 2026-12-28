"""One A2 finished-part drawing. Actual HLR and physical normal sections; no inferred flat pattern."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,rightp,leftp,add
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def A(p):return (74+2*p[0],119-2*p[1])
def B(p):return (323+2*p[0],119-2*p[1])
def T(p):return (74+2*p[0],257-2*p[1])
def L(p):return (321+2*p[0],273-2*p[1])
def Q(p):return (446+2*p[0],251-2*p[1])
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
        # The cut boundary itself remains visible even where rear silhouette is elsewhere.
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
    if not only:projection(s,g['full'],fn)
def mark(s,x,y,t,direction):
    # Thick cutting endpoint, viewing arrow points along +Y in model, i.e. up in top view.
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-5,y-direction*12,t,7)
def align(s,p1,p2,offset,label,legacy=False):
    dx,dy=p2[0]-p1[0],p2[1]-p1[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m;nx,ny=-uy,ux
    q1=(p1[0]+nx*offset,p1[1]+ny*offset);q2=(p2[0]+nx*offset,p2[1]+ny*offset)
    for p,q in [(p1,q1),(p2,q2)]:s.line(p,(q[0]+math.copysign(2,offset)*nx,q[1]+math.copysign(2,offset)*ny),.22)
    s.line(q1,q2,.22);s.arrow(*q1,-ux,-uy);s.arrow(*q2,ux,uy)
    # Label on the actual dimension line; orient per the rising direction.
    x=(q1[0]+q2[0])/2;y=(q1[1]+q2[1])/2
    s.c.saveState();k=1.6 if legacy else -2.0;s.c.translate(*s.p(x+k*nx,y+k*ny));s.c.rotate(-math.degrees(math.atan2(dy,dx)))
    s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,label);s.c.restoreState()
def arcdim(s,c,r,lo,hi,label,txt):
    s.arc(*c,r,lo,hi-lo,.22)
    for a,d in [(lo,1),(hi,-1)]:
        t=math.radians(a);p=(c[0]+r*math.cos(t),c[1]-r*math.sin(t))
        s.arrow(*p,d*math.sin(t),d*math.cos(t))
    s.text(*txt,label,3.5)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0070','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def view_arrow(s,tail,tip,legacy=False):
    """ГОСТ 2.305-2008 §5.8, рис.14: head ≥5, free shaft ≥5, angle 15–20°."""
    dx,dy=tip[0]-tail[0],tip[1]-tail[1]
    m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    if legacy:
        s.line(tail,tip,.22);s.arrow(*tip,ux,uy);return
    head=5.5;half=head*math.tan(math.radians(17.5/2))
    bx,by=tip[0]-head*ux,tip[1]-head*uy
    full=max(m,head+5.25)
    start=(tip[0]-full*ux,tip[1]-full*uy)
    s.line(start,tip,.22)
    s.poly([tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)],fill=1)
def rotated_view_label(s,label,x,y,angle,mutation):
    """Fixed ГОСТ 2.305-2008 §9.15 fig67 symbol, positive angle CCW."""
    s.text(x-12,y,label,7)
    cx,cy,r=x,y-3,3
    if mutation!='rotation_missing':
        s.circle(cx,cy,r,.6)
        s.line((cx-r-1.2,cy-1.2),(cx-r,cy),.6)
        s.line((cx-r,cy),(cx-r+1.2,cy-1.2),.6)
    s.text(x+13,y,str(angle if mutation!='rotation_wrong' else 45)+'°',5)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();top,left,aux,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0070 - Лоток кронштейна')
    s.rect(20,5,589,415,.6)
    cut(s,a,A,only=mutation=='section_only');cut(s,b,B,only=mutation=='B_section_only')
    s.text(144,49,'А-А',7);s.text(392,49,'Б-Б' if mutation!='ref' else 'А-А',7)
    projection(s,top,T);projection(s,left,L);projection(s,aux,Q)
    # First-angle top view beneath main cut; two dependent local views carry arrow references.
    s.text(321,195,'В',7);rotated_view_label(s,'Г',511,191,300,mutation)
    # A-A: dimensions from explicitly declared bend tangent points.
    X=lambda x:74+2*x;Z=lambda z:119-2*z
    s.hd(X(0),X(60),145,Z(-2),Z(-2),'60±0,2')
    s.vd(43,Z(24),Z(4),X(-6),X(-6),'20±0,2')
    # Narrow sheet thickness shown on cut edge, arrows kept outside.
    s.line((X(42),Z(0)),(X(42)-16,Z(0)),.22);s.line((X(42),Z(-2)),(X(42)-16,Z(-2)),.22)
    tx=X(42)-14;s.line((tx,Z(0)-7),(tx,Z(-2)+7),.22);s.arrow(tx,Z(0),0,1);s.arrow(tx,Z(-2),0,-1);s.text(tx+10,Z(0)-3,'2±0,10',3.5)
    # Actual bend inner arcs; leaders point to independently checked physical radii.
    p=A(leftp(4,45));s.leader(p,(81,84),(114,84),'R4±0,2' if mutation!='radius_label' else 'R6±0,2')
    p=A(rightp(6,30));s.leader(p,(167,85),(201,85),'R6±0,2')
    # Included angles at virtual intersection of true planar tangents.
    c=A((-4,0));s.line(A((-4,4)),c,.22);s.line(A((0,0)),c,.22)
    arcdim(s,c,14,0,90,'90°±0,5°',(88,99))
    rad=math.radians(60);ri=rightp(6,60);virtual=(ri[0]-ri[1]/math.tan(rad),0);c=A(virtual)
    s.line(A((60,0)),c,.22);s.line(c,A(ri),.22)
    arcdim(s,c,18,60,180,'120°±0,5°' if mutation!='wrong_angle' else '121°±0,5°',(192,91))
    # True right flange length from tangency to free end on the B-B projected plane.
    rp=rightp(8,60);end=add(rp,(math.cos(rad),math.sin(rad)),25)
    align(s,B(rp),B(end),-17,'25±0,2',mutation=='old_align_cross')
    # B-B right/left cuts and letters: distinct viewing directions toward the projected faces.
    view_arrow(s,(55,76),(63,76),mutation=='old_view_V');s.text(52,65,'В',7)
    view_arrow(s,(501,78),(491,78-10/math.sqrt(3)),mutation=='old_view_G');s.text(506,76,'Г',7)
    # Sheet roughness and edges in technical requirements; signal general value at top.
    s.rough(530,27,'3,2');s.text(560,23,'(',4.5);s.text(581,23,')',4.5);s.line((567,20),(570,25),.22);s.line((570,25),(575,17),.22)
    # Top true base slot. Dimension locates feature centre from base tangency/equidistant end faces.
    Y=lambda y:257-2*y;cx,cy=T((30,0))
    s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)])
    s.center((cx,cy-21),(cx,cy+21),anchors=[(cx,cy)])
    # Keep trace marks outside geometry. Their y-coordinate equals actual cutting plane.
    for x in (53,242):
        mark(s,x,Y(0),'А',-1 if mutation!='reverse_trace' else 1);mark(s,x,Y(12),'Б',-1)
    s.vd(32,Y(25),Y(-25),X(-6),X(-6),'50±0,2')
    s.hd(X(0),cx,324,Y(-25),cy+21,'30±0,15')
    s.vd(253,Y(25),cy,X(79.428),cx+13,'25±0,15')
    # Slot sizes from actual outline by leader and table; do not infer radius from raster.
    s.leader((cx+8,cy-4),(159,226),(184,226),'1',4)
    # Left view negative Y projected as horizontal +U; two holes at -12 and +12.
    for q in (-12,12):
        c=L((q,15));s.center((c[0]-10,c[1]),(c[0]+10,c[1]),anchors=[c]);s.center((c[0],c[1]-10),(c[0],c[1]+10),anchors=[c])
    ca,cb=L((-12,15)),L((12,15))
    s.hd(271,ca[0],219,225,ca[1]-10,'13±0,15')
    s.hd(ca[0],cb[0],209,ca[1]-10,cb[1]-10,'24±0,15')
    s.vd(380,225,ca[1],371,cb[0]+10,'9±0,15')
    s.leader((cb[0]-6/math.sqrt(2),cb[1]+6/math.sqrt(2)),(356,263),(378,263),'2 отв.')
    # Same diameter both holes; shown once in table.
    # True right slot view; note projected tangent position (thin witness line).
    st=rightp(6,60);u=(math.cos(rad),math.sin(rad));t0=st[0]*u[0]+st[1]*u[1]
    sc=t0+13;cx,cy=Q((sc,0));qx=Q((t0,0))[0]
    s.center((cx-11,cy),(cx+11,cy),anchors=[(cx,cy)])
    s.center((cx,cy-20),(cx,cy+20),anchors=[(cx,cy)])
    # Tangency line is an auxiliary thin construction line (not a contour).
    s.line((qx,201),(qx,195),.22);s.line((qx,301),(qx,309),.22)
    s.hd(qx,cx,319,301,cy+20,'13±0,15')
    s.vd(581,201,cy,Q((t0+25,25))[0],cx+11,'25±0,15')
    s.leader((cx+6,cy-4),(562,225),(577,225),'2',4)
    # Feature label/table explicitly separates base racetrack and inclined one.
    s.text(166,333,'Размеры элементов',4.2)
    cols=[26,65,123,185,305];ys=[337,346,355,364,373]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Элемент','Ширина / ⌀','Длина / кол.','Концы'),('1','8','16','Полукруглые R4*'),('2','6' if mutation!='slot_table' else '8','14','Полукруглые R3*'),('В','⌀6','2 отв.','Сквозные')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            if (j in (1,2) and i in (1,2)) or (j==3 and i==1):s.dtext((cols[i]+cols[i+1])/2,ys[j]+7,v,dev=('+0,1',''))
            else:s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.1)
    s.text(27,380,'* Размеры для справок.',3.1,False)
    s.text(407,336,'1. Размеры полок и привязки пазов 30 и 13 (вид Г) от точек касания гибов.',3.1,False)
    s.text(407,344,'2. Без трещин в гибах. Кромки притупить до 0,2 мм; Ra 6,3 на всех кромках реза.',3.1,False)
    s.text(407,352,'3. Учебное задание. Не для производства.',3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Лоток кронштейна',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0070.step',ROOT/'SPURV-0070.pdf')
