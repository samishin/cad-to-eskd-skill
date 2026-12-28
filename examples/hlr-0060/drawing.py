"""One educational A2, true HLR projections and two addressed radial cuts."""
from pathlib import Path
import math
import cadquery as cq
from sheet_style import S,U,CAP
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from roughness_symbol import general_finish,draw_symbol
from form1_layout import form1
from geometry import ROOT,section,loops,sample,visible_edges,nrm,tangent,A,B
import sys
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from drawing_numbers import deviation_display
def bound_dev(upper,lower,fit=False,mutation=None):
    a=deviation_display(upper,lower,with_fit=fit)
    assert a["layout"]=="stack" and not a["outer_parentheses"]
    if mutation=="printed_zero":
        return a["upper"] or "0",a["lower"] or "0"
    if mutation=="wrong_deviation_row":
        return a["lower"],a["upper"]
    if mutation=="missing_parentheses":
        return a["upper"].strip("()"),a["lower"].strip("()")
    return a["upper"],a["lower"]

EX,EY=106,125
AX,AY=224,125
BX,BY=430,125
VX,VY=47,300
GX,GY=240,300
def transform_cut(theta,ox,oy,p):
    c,s,_=nrm(theta)
    return (ox+2*p[2],oy-2*(p[0]*c+p[1]*s))
def cutA(p):return transform_cut(A,AX,AY,p)
def cutB(p):return transform_cut(B,BX,BY,p)
def section_draw(s,edges,transform):
    paths=[[transform(p) for p in ll] for ll in loops(edges)]
    combined=s.c.beginPath()
    for ps in paths:
        combined.moveTo(*s.p(*ps[0]))
        for p in ps[1:]:combined.lineTo(*s.p(*p))
        combined.close()
    s.c.saveState();s.c.clipPath(combined,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for ps in paths:s.poly(ps[:-1],.6)
def projection_draw(s,edges,transform):
    for e in edges:
        p=[transform(q) for q in sample(e)]
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
def end_edges(solid):return visible_edges(solid,(0,0,1),(1,0,0))
def aux_edges(solid,ang,thread=False):
    es=visible_edges(solid,nrm(ang),(0,0,1))
    if not thread:return es
    keep,omit=[],[]
    for e in es:
        bb=e.BoundingBox()
        if e.geomType()=="CIRCLE" and max(abs(bb.xmin-(28-4.1)),abs(bb.xmax-(28+4.1)),abs(bb.ymin+4.1),abs(bb.ymax-4.1))<1e-5:omit.append(e)
        else:keep.append(e)
    assert len(omit)==1,"thread chamfer not uniquely addressed"
    return keep
def arrow_from(s,a,b,w=.35):
    s.line(a,b,w);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);s.arrow(*b,dx/m,dy/m)
def view_arrow(s,tip,direction,length=12,mutation=None):
    ux,uy=direction; head=2.7 if mutation=='old_view_arrow' else 5.5
    half=.55 if mutation=='old_view_arrow' else head*math.tan(math.radians(17.5/2))
    if mutation=='reverse_view_arrow':ux,uy=-ux,-uy
    if mutation=='short_view_stem':length=8
    tail=(tip[0]-length*ux,tip[1]-length*uy);base=(tip[0]-head*ux,tip[1]-head*uy)
    s.line(tail,tip,.22);s.poly([tip,(base[0]-half*uy,base[1]+half*ux),(base[0]+half*uy,base[1]-half*ux)],fill=1)
def endview(s,solid,mutation=None):
    projection_draw(s,end_edges(solid),lambda p:(EX+2*p[0],EY-2*p[1]))
    s.center((EX-76,EY),(EX+77,EY),anchors=[(EX,EY)]);s.center((EX,EY-76),(EX,EY+76),anchors=[(EX,EY)])
    # Angular cut locations from the +X index flat. For each cut the
    # viewing normal is the same one used by the radial BRep intersection frame.
    for ang,letter,view in ((A,"А","В"),(B,"Б","Г")):
        a=math.radians(ang);dx,dy=math.cos(a),-math.sin(a);tx,ty=-math.sin(a),-math.cos(a)
        s.center((EX-78*dx,EY-78*dy),(EX+78*dx,EY+78*dy),anchors=[(EX,EY)])
        for sign in (-1,1):
            p=(EX+sign*79*dx,EY+sign*79*dy)
            s.line((p[0]-3.4*dx,p[1]-3.4*dy),(p[0]+3.4*dx,p[1]+3.4*dy),.65)
            # Viewer along +t, arrows point -t.
            q=(p[0]+9*tx,p[1]+9*ty)
            arrow_from(s,q,p)
            # On the two lower diagonal arrows, retain the exact arrow and
            # place the larger letter in exterior white space, not on the outline.
            if q[1]>EY:
                s.text(38 if letter=="А" else 180,178 if letter=="А" else 181,letter,7)
            else:s.text(q[0]+3,q[1]-1,letter,7)
        # Additional normal view: incoming direction towards centre (normal to pad).
        p=(EX+94*dx,EY+94*dy);q=(EX+86*dx,EY+86*dy)
        view_arrow(s,q,(-dx,-dy),mutation=mutation);s.text(p[0]+5,p[1]+1,view,7)
    # Angular dimensions kept separate from trace arrows and identified by the index normal.
    for ang in (45,-45):
        start=min(0,ang);r=82
        s.arc(EX,EY,r,start,45,.22)
        p0=(EX+r,EY);p1=(EX+r/math.sqrt(2),EY+(-1 if ang>0 else 1)*r/math.sqrt(2))
        if ang>0:
            s.arrow(*p0,0,1);s.arrow(*p1,-.707,-.707)
            s.text(EX+83,EY-39,"45°±0,25°",3.1 if mutation=="wrong_angle_font" else 3.5)
        else:
            s.arrow(*p0,0,-1);s.arrow(*p1,-.707,.707)
            s.text(EX+83,EY+43,"45°±0,25°",3.1 if mutation=="wrong_angle_font" else 3.5)
    # Index plane distance relative to centre axis, no invented mounting coordinates.
    s.hd(EX,EX+64,207,EY+72,EY+2*math.sqrt(36**2-32**2),"32±0,10")

def draw_aux(s,solid,ang,ox,oy,label,thread=False,wrong_role=False,wrong_ra=False,thread_mutation=None):
    edges=aux_edges(solid,ang,thread)
    projection_draw(s,edges,lambda p:(ox+2*p[0],oy-2*p[1]))
    X=lambda z:ox+2*z;Y=lambda v:oy-2*v
    s.center((ox-5,oy),(ox+125,oy),anchors=[(X(28),oy)]);s.center((X(28),oy-38),(X(28),oy+38),anchors=[(X(28),oy)])
    s.text(ox+105,223,label,7)
    if thread:
        s.arc(X(28),oy,8,35,270,.22)
        designation="M8×1-6H" if not wrong_role else "⌀7 +0,10"
        if thread_mutation=="thread_old_leader":
            s.leader((X(28)+5,oy-5),(X(28)+17,oy-26),(ox+114,oy-26),designation)
        else:
            # ГОСТ 2.311-68 п.12, черт.22: наружный (тонкий) диаметр внутренней резьбы.
            rr=(7 if thread_mutation=="thread_minor_target" else 8)/math.sqrt(2)
            a,b=(X(28)+rr,oy-rr),(X(28)-rr,oy+rr)
            q,e=(X(28)+26,oy-26),(166,oy-26)
            s.line(a,b,.22);s.arrow(*a,1/math.sqrt(2),-1/math.sqrt(2))
            if thread_mutation!="thread_missing_opposite_arrow":s.arrow(*b,-1/math.sqrt(2),1/math.sqrt(2))
            s.line(a,q,.22);s.line(q,e,.22);s.text(152,q[1]-1.5,designation,3.5)
        # Both pad widths are set by diameter and centre-plane distance,
        # not redundant dimensions. Axial center from base is common to both.
        s.hd(X(0),X(18),oy+83,oy+70,oy+33.17,"18±0,10")
        s.hd(X(18),X(38),oy+73,oy+33.17,oy+33.17,"20±0,10")
        s.hd(X(0),X(28),oy-84,oy-70,oy,"28±0,05")
        s.rough(X(34),Y(16.583),"3,2" if not wrong_ra else "1,6")
    else:
        s.leader((X(28)+5,oy+5),(ox+94,oy+24),(ox+119,oy+24),"⌀7 +0,10" if not wrong_role else "M8×1-6H")
        s.rough(X(34),Y(16.583),"3,2")
        # Same plane distance given in section B, and common pad extents separately in TT.
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val()
    ea=section(solid,(0,0,0),tangent(A));eb=section(solid,(0,0,0),tangent(B))
    s=S(pdf);s.c.setTitle("СПУРВ.0060 - Втулка с площадками")
    s.rect(20,5,589,415,.6);endview(s,solid,mutation)
    section_draw(s,ea,cutA);section_draw(s,eb,cutB)
    for ox,cy,lab in ((AX,AY,"А-А"),(BX,BY,"Б-Б" if mutation!="sectionref" else "А-А")):
        s.text(ox+60,14,lab,7);s.center((ox-5,cy),(ox+125,cy))
    X=lambda z:AX+2*z;Y=lambda u:AY-2*u
    # Shared rotational dimensions on A-A.
    s.hd(X(0),X(60),25,Y(35),Y(23),"60±0,10")
    s.hd(X(0),X(12),38,Y(35),Y(35),"12±0,05")
    s.hd(X(46),X(60),38,Y(24),Y(23),"14±0,10")
    s.hd(X(48),X(60),211,Y(-14),Y(-23),"12±0,10")
    s.vd(200,Y(36),Y(-36),X(1),X(1),"⌀72±0,15")
    s.vd(212,Y(10),Y(-10),X(1),X(1),"⌀20H7",bound_dev(.021,0,True,mutation))
    s.vd(355,Y(14),Y(-14),X(59),X(59),"⌀28±0,10")
    s.vd(368,Y(24),Y(-24),X(55),X(55),"⌀48h6",bound_dev(0,-.016,True,mutation))
    # Graphic-only correction of existing A on diameter line; functional authority unresolved.
    ay=Y(24);ax=368+(5 if mutation=='axis_off_dimension' else 0)
    if mutation=='old_axis_triangle':s.datum(ax,ay,"А")
    else:
        h=3.1 if mutation=='old_triangle_size' else 3.5
        half=1.7 if mutation=='old_triangle_size' else h*math.tan(math.pi/6)
        s.poly([(ax-half,ay),(ax+half,ay),(ax,ay-h)],fill=1)
        s.line((ax,ay-h),(ax,ay-8),.22);s.rect(ax-3.5,ay-15,ax+3.5,ay-8,.24);s.text(ax,ay-9.75,"А",3.5)
    s.leader((X(42),Y(30)),(320,55),(340,55),"⌀60±0,10")
    # Thread convention opening: cylinder minor line is actual, major lines thin.
    for sign in (-1,1):
        x=X(28+sign*4)
        s.line((x,Y(24.9)),(x,Y(18)),.22)
        s.line((x,Y(18)),(X(28+sign*3.5),Y(18)),.55)
    s.vd(X(28)+2,Y(25),Y(18),X(28)+7.5,X(28)+8,"7±0,10")
    # Port center line, through connection.
    s.center((X(28),Y(31)),(X(28),Y(26)));s.center((X(28),Y(17)),(X(28),Y(8)))
    s.leader((X(28)-7.6,Y(24.8)),(265,57),(247,57),"0,6×45°")
    s.leader((X(.5),Y(35.5)),(231,46),(247,46),"1×45°")
    s.leader((X(11.5),Y(35.5)),(257,45),(274,45),"1×45°")
    s.leader((X(.5),Y(-10.5)),(232,137),(252,137),"1×45°")
    s.leader((X(59.5),Y(-23.5)),(341,184),(322,184),"1×45°")
    s.leader((X(59.5),Y(14.5)),(341,105),(322,105),"1×45°")
    s.rough(X(8),Y(-10),"1,6")
    s.rough(X(50),Y(24),"0,8")
    # Face perpendicularity to datum A, clear placement.
    s.frame(230,204,"0,05",(X(0),Y(-31)),(219,207.5),kind="perp",mutation=mutation)
    XB=lambda z:BX+2*z;YB=lambda u:BY-2*u
    # Smooth blind bore: the separate depth ends at the conical shoulder.
    s.center((XB(28),YB(31)),(XB(28),YB(26)));s.center((XB(28),YB(14)),(XB(28),YB(12)))
    
    d_x=XB(28)+2
    s.line((XB(28)+7.5,YB(25)),(d_x-2,YB(25)),.22)
    s.line((XB(28)+7,YB(15)),(d_x-2,YB(15)),.22)
    s.line((d_x,YB(25)),(d_x,YB(15)),.22);s.arrow(d_x,YB(25),0,-1);s.arrow(d_x,YB(15),0,1)
    s.line((d_x,YB(25)),(d_x,45),.22)
    s.dtext(d_x-1.8,53,"10±0,10" if mutation!="depth" else "11±0,10",True)

    s.leader((XB(28)-7.6,YB(24.8)),(470,57),(451,57),"0,6×45°")
    # 25 from axis to each pad. The same number is referenced in the requirements for A.
    s.vd(564,YB(25),BY,XB(38),XB(60),"25±0,05")
    # Detail I marks the actual conical bottom of the blind port.
    s.circle(XB(28),YB(15),11,.22)
    s.leader((XB(28)+11/math.sqrt(2),YB(15)-11/math.sqrt(2)) if mutation!="old_detail_tip" else (XB(28)+8,YB(15)-8),(508,52),(520,52),("I" if mutation=="old_detail_letter" else "Д"),5.85,False)
    draw_aux(s,solid,A,VX,VY,"В",thread=True,wrong_role=mutation=="roles",wrong_ra=mutation=="ra",thread_mutation=mutation)
    draw_aux(s,solid,B,GX,GY,"Г",thread=False,wrong_role=mutation=="roles")
    # Detail I: crop section B around blind bottom. The port walls and cone are actual lines.
    s.text(481,230,("I (5:1)" if mutation=="old_detail_letter" else "Д (5:1)"),5.85)
    # Transform local radial section geometry by scale 5 about blind cone shoulder.
    # Crop positive-radial wall loop against z=22..34, u=11..20; the concavity is the port.
    def clip(poly,axis,bound,sign):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            ai=sign*(a[axis]-bound)>=-1e-8;bi=sign*(b[axis]-bound)>=-1e-8
            if ai:out.append(a)
            if ai!=bi:
                t=(bound-a[axis])/(b[axis]-a[axis]);out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
        return out
    co,si,_=nrm(B)
    pp=[[(p[2],p[0]*co+p[1]*si) for p in ll[:-1]] for ll in loops(eb)]
    pp=max(pp,key=lambda p:max(y for _,y in p))
    for aa,bb,sg in ((0,22,1),(0,34,-1),(1,11,1),(1,20,-1)):pp=clip(pp,aa,bb,sg)
    xx,yy=481,266
    pts=[(xx+5*(z-28),yy-5*(u-15)) for z,u in pp]
    s.c.saveState();s.c.clipPath(s.path(pts),stroke=0,fill=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for a,b,p,q in zip(pts,pts[1:]+pts[:1],pp,pp[1:]+pp[:1]):
        crop=any(abs(p[ax]-v)<1e-5 and abs(q[ax]-v)<1e-5 for ax,v in ((0,22),(0,34),(1,11),(1,20)))
        s.line(a,b,.22 if crop else .6)
    # Real cone angle, angular dimension inside the material/void around peak.
    peak=yy+5*3.5/math.tan(math.radians(59))
    s.center((xx,yy-28),(xx,peak+6))
    # Dimension arc within the open conical void (angle 118°).
    s.arc(xx,peak,14,31,118,.22)
    p1=(xx+14*math.cos(math.radians(31)),peak-14*math.sin(math.radians(31)))
    p2=(xx+14*math.cos(math.radians(149)),peak-14*math.sin(math.radians(149)))
    s.arrow(*p1,.515,.857);s.arrow(*p2,-.515,.857)
    s.leader((xx+10,peak-10),(518,255),(545,255),"118°±1°")
    # General Ra and addressing requirements.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value="Ra 6,3",brackets=(565,586,17))
    if mutation=="old_tt_heading":s.text(409,295,"Технические требования",4.2,False)
    for y,t in [(302,"1. Неуказанные предельные отклонения:"),(308,"    линейных размеров ±0,2 мм, углов ±1°."),(314,"2. Обе площадки: начало 18, длина 20,"),(320,"    от оси до плоскости 25; оси отверстий 28 от торца."),(326,"3. Углы от нормали к лыске фланца."),(332,"4. Резьба правая в отверстии В; Ra 3,2."),(338,"5. Заусенцы удалить. Острые кромки притупить."),(350,"    Учебное задание. Не для производства.")]:
        s.text(409,y,t,3.5,False)
    cu=s.text
    def st(x,y,t,k=3.45,center=True):cu(x,y,t,k*CAP,center)
    s.text=st
    form1(s,designation="СПУРВ.0060",name="Втулка с площадками",material="Сталь 45 ГОСТ 1050-2013",scale="2:1",page_format="А2",revision="01")
    s.finish()
if __name__=="__main__":render(ROOT/"SPURV-0060.step",ROOT/"SPURV-0060.pdf")
