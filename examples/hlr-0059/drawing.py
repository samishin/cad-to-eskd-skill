"""Re-import STEP and produce geometrically derived A-A cut / B-B section.
Only for this declared educational topology and author requirements."""
from pathlib import Path
import math
from terminal_tick import draw_tick
import cadquery as cq
from sheet_style import S,U,CAP
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from roughness_symbol import general_finish
from form1_layout import form1
from geometry import ROOT,section,loops,sample,visible_edges,end_projection
from reportlab.pdfbase import pdfmetrics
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


OX,CY=225,125
BX,BY=502,117
TX,TY=OX,312
EX,EY=111,CY
SCALE=2
def A(p):return (OX+2*p[0],CY-2*p[2])
def B(p):return (BX+2*p[1],BY-2*p[2])
def section_draw(s,edges,transform):
    paths=[[transform(p) for p in ll] for ll in loops(edges)]
    # One even-odd clipping path: the bore is an actual void, not white paint.
    combined=s.c.beginPath()
    for ps in paths:
        combined.moveTo(*s.p(*ps[0]))
        for p in ps[1:]:combined.lineTo(*s.p(*p))
        combined.close()
    s.c.saveState();s.c.clipPath(combined,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for ps in paths:s.poly(ps[:-1],.6)
def flange_outline(s,r):
    a=math.degrees(math.acos(35/r))
    s.arc(EX,EY,2*r,a,180-2*a,.6);s.arc(EX,EY,2*r,180+a,180-2*a,.6)
def clip_polygon(poly,axis,bound,sign):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ai=sign*(a[axis]-bound)>=-1e-8;bi=sign*(b[axis]-bound)>=-1e-8
        if ai:out.append(a)
        if ai!=bi:
            t=(bound-a[axis])/(b[axis]-a[axis])
            out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    return out
def local_groove(s,ea,xx,yy):
    # Crop the actual positive Z section loop; no second hand-authored profile.
    poly=[(p[0],p[2]) for ll in loops(ea) if max(p[2] for p in ll)>0 for p in ll[:-1]]
    for axis,bound,sign in ((0,15.2,1),(0,29.2,-1),(1,14.1,1),(1,25,-1)):
        poly=clip_polygon(poly,axis,bound,sign)
    points=[(xx+5*(x-20),yy-5*(z-18.5)) for x,z in poly]
    assert len(points)>=8
    s.c.saveState();s.c.clipPath(s.path(points),stroke=0,fill=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for a,b,p,q in zip(points,points[1:]+points[:1],poly,poly[1:]+poly[:1]):
        crop=any(abs(p[ax]-v)<1e-6 and abs(q[ax]-v)<1e-6 for ax,v in ((0,15.2),(0,29.2),(1,14.1)))
        s.line(a,b,.22 if crop else .6)
def projection_draw(s,edges,transform):
    for e in edges:
        p=[transform(q) for q in sample(e)]
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
def endview(s,solid,mutation=None):
    projection_draw(s,end_projection(solid),lambda q:(EX+2*q[0],EY-2*q[1]))
    v=2*math.sqrt(42**2-35**2)
    if mutation!="missing_thread_arc":
        s.arc(EX,EY,29 if mutation=="wrong_thread_arc_radius" else 30,
              0 if mutation=="arc_on_axis" else (50 if mutation=="shift_reference_arc" else 40),360 if mutation=="full_thread_circle" else 270,
              .6 if mutation=="thick_thread_arc" else .22)
    s.center((EX-75,EY),(EX+75,EY),anchors=[(EX,EY)]);s.center((EX,EY-89),(EX,EY+89),anchors=[(EX,EY)])
    for dy in (-40,40):
        for dx in (-40,40):
            s.center((EX+dx-11,EY+dy),(EX+dx+11,EY+dy),anchors=[(EX+dx,EY+dy)])
            s.center((EX+dx,EY+dy-11),(EX+dx,EY+dy+11),anchors=[(EX+dx,EY+dy)])
    # A-A through the centre, normal to Y.
    for y in (EY-92,EY+92):
        draw_tick(s,(EX,y),(0,-1 if y<EY else 1),4,mutation,first=y==EY-92);s.line((EX-10,y),(EX,y),.35)
        s.arrow(EX,y,-1 if mutation=="reverse_A_arrow" else 1,0);s.text(EX-14,y+1.6,"А",7)
    # Hole coordinates from the central axes, not a closed redundant chain.
    s.hd(EX-40,EX,27,EY-40,EY-90,"20±0,05")
    s.hd(EX,EX+40,27,EY-90,EY-40,"20±0,05")
    s.vd(29,EY-40,EY,EX-40,EX-70,"20±0,05")
    s.vd(29,EY,EY+40,EX-70,EX-40,"20±0,05")
    s.hd(EX-70,EX+70,230,EY+v,EY+v,"70±0,10")
    s.leader((EX+40,EY+48),(159,190),(118,190),"4 отв. ⌀8 +0,15")
    s.text(138.5,195,"сквозные",3.5)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val()
    if not solid.isValid() or len(solid.Solids())!=1:raise ValueError("invalid input")
    ea=section(solid,(0,0,0),(0,1,0))
    eb=section(solid,(45,0,0),(1,0,0))
    s=S(pdf);s.c.setTitle("СПУРВ.0059 - Втулка с пазом")
    s.rect(20,5,589,415,.6)
    endview(s,solid,mutation)
    section_draw(s,ea,A)
    X=lambda x:OX+2*x;Y=lambda r:CY-2*r
    s.center((X(0)-7,CY),(X(88)+7,CY));s.text(313,13,"А-А",7)
    for sign in (-1,1):
        # Thread lines are conditional author requirements, not inferred from cylinders.
        s.line((X(.08),Y(sign*19.08)),(X(20),Y(sign*19.08)),.22)
        s.line((X(66),Y(sign*15)),(X(87.5),Y(sign*15)),.22)
        s.line((X(66),Y(sign*14)),(X(66),Y(sign*15)),.55)
    s.hd(X(0),X(88),22.5,Y(19),Y(40),"88±0,10")
    s.hd(X(66),X(88),34 if mutation=="old_spacing_upper" else 30.5,Y(40),Y(40),"22±0,05" if mutation!="swap_tolerance" else "22±0,10")
    s.hd(X(0),X(20),59,Y(19),Y(20),"20±0,10")
    s.hd(X(58),X(88),225.5 if mutation=="tight_parallel_lower" else 228,Y(-14),Y(-40),"30±0,10")
    s.hd(X(66),X(88),216 if mutation=="old_spacing_lower" else 219.5,Y(-15),Y(-40),"22±0,10" if mutation!="swap_tolerance" else "22±0,05")
    s.vd(195,Y(24),Y(-24),X(27),X(27),"⌀48h6",bound_dev(0,-.016,True,mutation))
    s.datum(195,Y(24),"А")
    s.vd(207,Y(20),Y(-20),X(1),X(1),"M40×1,5-6g")
    s.vd(218,Y(10),Y(-10),X(1),X(1),"⌀20H7",bound_dev(.021,0,True,mutation))
    s.vd(413,Y(15),Y(-15),X(87.5),X(87.5),"M30×2-6H" if mutation!="thread" else "M30×1,5-6H")
    s.vd(425,Y(42),Y(-42),X(70),X(70),"⌀84±0,15")
    # Smooth cylindrical land before thread (distinct from nominal designation).
    s.leader((X(61),Y(14)),(350,115),(393,115),"⌀28±0,10")
    s.leader((X(37),Y(-24)),(307,186),(334,186),"",arrow=True)
    s.rough(309,186,"0,8" if mutation!="rough" else "3,2")
    s.rough(X(32),Y(-10),"1,6")
    s.leader((X(.5),Y(19.5)),(233,75),(251,75),"1×45°")
    s.leader((X(.5),Y(-10.5)),(232,133),(255,133),"1×45°")
    s.leader((X(67),Y(41)),(337,39),(317,39),"2×45° 2 фаски")
    a,b=(X(87),Y(41)),(337,39)
    s.line(a,b,.22);dx,dy=a[0]-b[0],a[1]-b[1];m=math.hypot(dx,dy);s.arrow(*a,dx/m,dy/m)
    s.leader((X(87.25),Y(14.75)),(386,103),(362,103),"1,5×45°")
    s.frame(254,195,"0,04",(X(12),Y(-10)),(264,184))
    s.frame(434,172,"0,05",(X(88),Y(-36)),(429,175.5),kind="perp")
    # Enlarged groove I, cropped locally; shown again at 5:1.
    s.circle(X(22),Y(21),12,.22)
    s.leader((X(22)+8,Y(21)-9),(278,68),(286,68),("I" if mutation=="old_detail_letter" else "В"),7,False)
    # B-B section true at x45, slot and bore from reimported STEP.
    s.text(BX,48,"Б-Б",7)
    
    if mutation!="missing_b":section_draw(s,eb,B)
    s.center((BX-52,BY),(BX+52,BY),anchors=[(BX,BY)]);s.center((BX,BY-53),(BX,BY+53),anchors=[(BX,BY)])
    # Dimension from slot sidewalls at actual intersection with outer diameter.
    wallz=math.sqrt(24**2-4**2)
    s.hd(BX-8,BX+8,59,BY-2*wallz,BY-2*wallz,"8",bound_dev(.025,0,False,mutation),short=True)
    s.vd(562,BY-42,BY+48,BX+8,BX,"45±0,05" if mutation!="slotdim" else "44±0,05")
    # Roughness on the floor, placed on leader to the face rather than in hatching.
    a=(BX,BY-42);b=(532,54);e=(553,54)
    s.leader(a,b,e,"",arrow=True);s.rough(534,54,"3,2")
    # Upper general finish symbol beyond the local section.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value="Ra 6,3",brackets=(565,586,17))
    # Top projection in first angle (placed below the main cut).
    V=lambda y:TY+2*y
    projection_draw(s,visible_edges(solid,(0,0,1),(1,0,0)),lambda q:(X(q[0]),V(q[1])))
    for sign in(-1,1):s.line((X(.08),V(sign*19.08)),(X(20),V(sign*19.08)),.22)
    s.center((X(0)-7,TY),(X(88)+5,TY),anchors=[(X(45),TY)])
    # Slot placement and end radius.
    s.hd(X(0),X(30),TY+81,V(19),TY+8,"30±0,10")
    s.hd(X(30),X(60),TY+69,TY,TY,"30±0,10")
    s.leader((X(56)+8/math.sqrt(2),TY+8/math.sqrt(2)),(344,TY+22),(327,TY+22),"R4*")
    # Mark B-B on true projection; same direction as viewing from negative X.
    xx=X(45)
    for y in (TY-57,TY+57):
        draw_tick(s,(xx,y),(0,-1 if y<TY else 1),4,mutation);s.line((xx-10,y),(xx,y),.35)
        s.arrow(xx,y,1,0);s.text(xx-14,y+1.5,"А" if mutation=="wrong_B_label" else "Б",7)
    s.center((xx,TY-50),(xx,TY+50),anchors=[(xx,TY)])
    # Local groove detail (actual 4-mm groove, radius 18.5)
    s.text(103,265,("I (5:1)" if mutation=="old_detail_letter" else "В (5:1)"),7)
    xx,yy=88,309
    local_groove(s,ea,xx,yy);s.line((xx-24,yy-2.9),(xx,yy-2.9),.22)
    s.hd(xx,xx+20,274,yy-7.5,yy-27.5,"4 +0,10",short=True)
    s.leader((xx+11,yy),(137,343),(170,343),"⌀37±0,10")
    s.leader((xx+6,yy),(64,340),(39,340),"");s.rough(41,340,"3,2")
    # Technical requirements — author controlled, not attributed to the STEP.
    if mutation=="old_tt_heading":s.text(409,240,"Технические требования",4.2,False)
    for y,t in [
        (198,"1. Неуказанные предельные отклонения:"),
        (205,"    линейных размеров ±0,2 мм, углов ±1°."),
        (212,"2. Резьбы правые; Ra 3,2 на резьбах."),
        (219,"3. Ra 1,6 торца со стороны резьбы M30."),
        (226,"4. Ra 3,2 на обеих лысках и в пазу."),
        (233,"5. Смещение средней плоскости паза"),
        (240,"    относительно средней плоскости лысок"),
        (247,"    не более 0,10 мм."),
        (254,"6. Смещение средней плоскости лысок"),
        (261,"    относительно оси А не более 0,05 мм."),
        (268,"7. Заусенцы удалить. Острые кромки"),
        (275,"    притупить 0,1-0,3 мм, кроме фасок."),
        (282,"8. * Размер для справок."),
        (296,"Учебное задание. Не для производства.")]:
        s.text(409,y+56,t,3.5,False)
    # Author reference nominal mass (simplified threads) reported separately.
    custom=s.text
    def st(x,y,t,k=3.45,center=True):custom(x,y,t,k*CAP,center)
    s.text=st
    form1(s,designation="СПУРВ.0059",name="Втулка с пазом",material="Сталь 45 ГОСТ 1050-2013",scale="2:1",page_format="А2",revision="01")
    s.finish()
if __name__=="__main__":render(ROOT/"SPURV-0059.step",ROOT/"SPURV-0059.pdf")
