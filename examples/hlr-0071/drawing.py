"""One-sheet A2 with actual HLR, central axial cut and normal-to-plane view."""
import math
from geometry import ROOT,R,views,closed_loops,seat_basis
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from dimension_deviation_layout import draw_dimension_text
NAME='Опора измерительная наклонная'
def front(p):return (47+2*p[0],165-2*p[1])
def top(p):return (47+2*p[0],338-2*p[1])
def A(p):return (340+2*p[0],165-2*p[1])
def B(p):return (319+2*p[0],338-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0071','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def mark(s,x,y,t,direction):
    # A-A cuts y=35, from -Y: observer arrow on plan points to +Y.
    s.line((x-2.5,y),(x+2.5,y),.65)
    s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction)
    s.text(x-5,y-direction*11,t,7)
def slope_local(u,d):
    p,t,n=seat_basis();v=p+t*u-n*d
    return A((v.x,v.z))
def depth(s,d0,d1,uu,u0,u1,label,short=False):
    a,b=slope_local(uu,d0),slope_local(uu,d1)
    # Extensions parallel to slope, normal dimensions along actual inward axis.
    for d,w in [(d0,u0),(d1,u1)]:
        s.line(slope_local(w,d),slope_local(uu+1.3,d),.22)
    direction=(.5,math.sqrt(3)/2)
    if short:
        l,r=slope_local(uu,d0-12),slope_local(uu,d1+2.5)
        s.line(l,r,.22);s.arrow(*a,*direction);s.arrow(*b,-direction[0],-direction[1])
    else:
        s.line(a,b,.22);s.arrow(*a,-direction[0],-direction[1]);s.arrow(*b,*direction)
    x,y=slope_local(uu+1.1,d0-7.5 if short else (d0+d1)/2)
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(-60)
    s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,label);s.c.restoreState()
def fit_lead(s,tip,bend,end,label,upper):
    s.leader(tip,bend,end,'',arrow=True)
    draw_dimension_text(s.c,(bend[0]+end[0])/2,s.h-bend[1]+1.6,label,upper,0,font='Drawing',cap_ratio=CAP,fit=True)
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
    s=S(pdf);s.c.setTitle(R['designation']+' — '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    if mutation!='no_hatch':hatching(s,a,A)
    outline(s,a['full'],A)
    if mutation!='omit_aux':outline(s,b,B)
    s.text(440,18,'А-А' if mutation!='cut_ref' else 'Б-Б',7)
    rotated_view_label(s,'Б',450,183,330,mutation)
    X=lambda x:47+2*x;Z=lambda z:165-2*z;Y=lambda y:338-2*y
    z1=26+60*math.tan(math.pi/6)
    # Main, overall, offset, angular reference and base height.
    s.hd(X(0),X(100),184,Z(0),Z(0),'100±0,2')
    s.hd(X(0),X(20),94,Z(12),Z(26),'20±0,1')
    s.hd(X(20),X(80),25,Z(26),Z(z1),'60±0,1')
    s.vd(33,Z(26),Z(0),X(20),X(0),'26±0,1')
    s.vd(263,Z(12),Z(0),X(100),X(100),'12±0,1')
    ax,ay=front((80,z1));s.line((ax,ay),(ax-43,ay),.22)
    s.arc(ax,ay,32,180,30,.22)
    s.arrow(ax-32,ay,0,-1);s.arrow(ax-32*math.cos(math.pi/6),ay+16,.5,math.sqrt(3)/2)
    s.text(ax-43,ay+12,"30°±0°15'" if mutation!='wrong_angle' else "31°±0°15'",3.5)
    # Auxiliary view arrow in front, viewing perpendicular to slope.
    q=(133,39);v=(143,39+10*math.sqrt(3))
    view_arrow(s,q,v,mutation=='old_view_B');s.text(q[0]-5,q[1]-3,'Б',7)
    # Cross hole front ID and true centre lines (circle is exact HLR).
    cx,cy=front((30,21));s.center((cx-12,cy),(cx+12,cy),anchors=[(cx,cy)])
    s.center((cx,cy-12),(cx,cy+12),anchors=[(cx,cy)])
    s.leader((cx+8/math.sqrt(2),cy+8/math.sqrt(2)),(139,137),(155,137),'3',4)
    # Top orthographic projection and actual mounting centres.
    s.vd(29,Y(70),Y(0),X(0),X(0),'70±0,2')
    s.vd(264,Y(60),Y(10),X(80),X(80),'50±0,1')
    s.vd(264,Y(10),Y(0),X(80),X(100),'10±0,1')
    for x,label,sign in [(10,'1',-1),(90,'2',1)]:
        x0,y0=top((x,35))
        s.center((x0-13,y0),(x0+13,y0),anchors=[(x0,y0)])
        s.center((x0,y0-13),(x0,y0+13),anchors=[(x0,y0)])
        s.leader((x0+sign*9/math.sqrt(2),y0+9/math.sqrt(2)),(x0+sign*14,y0+18),(x0+sign*24,y0+18),label,4)
    # Projected axis of inclined seat and centre line through its mouth.
    sp,_,_=seat_basis();tx,ty=top((sp.x,35));s.center((tx-32,ty),(tx+32,ty),anchors=[(tx,ty)])
    s.center((tx,ty-32),(tx,ty+32),anchors=[(tx,ty)])
    # Section trace is y=35, exactly through both mounting cylinders and seat.
    for x in (38,256): mark(s,x,Y(35),'А',1 if mutation=='reverse_cut_arrow' else -1)
    # Axis of true inclined seat in A-A: not vertical in the cut.
    s.center(slope_local(0,-5),slope_local(0,22))
    for px in (10,90):s.center(A((px,-3)),A((px,15)))
    kx,ky=A((30,21));s.center((kx-12,ky),(kx+12,ky),anchors=[(kx,ky)])
    s.center((kx,ky-12),(kx,ky+12),anchors=[(kx,ky)])
    # Depths referenced to the same inclined entry surface, perpendicular to it.
    depth(s,0,3,38,34.2820323,13,'3±0,1',True)
    depth(s,0,18,48,34.2820323,8,'18±0,1' if mutation!='depth_label' else '19±0,1')
    # Chamfer is drawn in the part and bound to its true cut edge.
    s.leader(slope_local(-13.5,.5),(402,69),(365,69),'1±0,1×45°±1°',3.5)
    # Roughness on actual cylindrical wall and inclined reference plane.
    tip=slope_local(-8,11);s.leader(tip,(383,108),(361,108),'',arrow=True)
    s.rough(361,108,'3,2' if mutation=='rough_swap' else '1,6')
    # Slope Ra uses actual near-low side of top surface.
    (px,py)=A((27,26+7*math.tan(math.pi/6)))
    s.rough(px,py,'3,2',rot=30)
    # Datum underside; controlled left end face perpendicular to A.
    x,y=A((24,0))
    s.poly([(x,y),(x-1.7,y+3.1),(x+1.7,y+3.1)] if mutation=='inverted_planar_datum' else [(x,y+3.1),(x-1.7,y),(x+1.7,y)],fill=1)
    s.line((x,y+3.1),(x,y+8),.22);s.rect(x-4,y+8,x+4,y+15,.24);s.text(x,y+13.5,'А',3.5)
    s.frame(295,137,'0,05',A((0,6)),(329,153),kind='perp')
    # Additional view B, actual normal orthographic projection, not top ellipse.
    p,tt,n=seat_basis();uc=p.dot(tt);u0=cq.Vector(20,10,26).dot(tt)
    bx,by=B((uc,35))
    s.center((bx-32,by),(bx+32,by),anchors=[(bx,by)])
    s.center((bx,by-32),(bx,by+32),anchors=[(bx,by)])
    # True positioning from low edge along plane, and from wedge front edge.
    x0,_=B((u0,35));_,yb=B((uc,60))
    s.hd(x0,bx,207,yb,by-32,'35±0,1' if mutation!='wrong_aux_offset' else '36±0,1')
    _,yf=B((uc,10))
    s.vd(550,by,yf,bx+32,B((u0+60/math.cos(math.pi/6),10))[0],'25±0,1')
    # Two distinct diameter leaders on the actual visible circle radii.
    fit_r=16 if mutation!='wrong_fit_target' else 26
    fit_lead(s,(bx+fit_r/math.sqrt(2),by+fit_r/math.sqrt(2)),(532,330),(580,330),'⌀16H7',.018 if mutation!='wrong_fit' else .027)
    t2=(bx+26/math.sqrt(2),by-26/math.sqrt(2))
    s.leader(t2,(532,233),(580,233),'',arrow=True)
    draw_dimension_text(s.c,556,s.h-233+1.6,'⌀26',.2,0,font='Drawing',cap_ratio=CAP)
    # Unspecified roughness, parenthesised conventional symbol.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    s.text(134,346,'Координаты центров от левого, переднего торцов и подошвы, мм',3.2)
    cols=[26,51,95,139,177,243];ys=[350,360,370,380,390]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Z±0,1','⌀, мм'),('1','10','35','—','9 +0,15'),('2','90','35','—','9 +0,15'),('3','30','—','21','8 +0,1')]
    if mutation=='wrong_table':rows[2]=('2','89','35','—','9 +0,15')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(26,398,'1, 2 — сквозные через основание; 3 — через скос в направлении Y.',3.1,False)
    s.text(26,407,'Предельные отклонения отверстий в таблице: нижние 0.',3.1,False)
    # Two text columns on A2 above the stamp; gap 15 mm, no heading.
    for yy,txt in [(342,'1. Неуказанные предельные отклонения: линейных ±0,2 мм, угловых ±1°.'),(346,'2. Ось гнезда нормальна к скосу. Глубины от наклонной поверхности.'),(350,'3. Дно гнезда плоское.'),(354,'4. Заусенцы удалить.'),(358,'5. Учебное задание. Не для производства.')]:
        s.text(405,yy,txt,3.15,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0071.step',ROOT/'SPURV-0071.pdf')
