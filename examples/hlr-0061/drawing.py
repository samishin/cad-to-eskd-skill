"""One A2 nominal working-drawing demonstration; native HLR and actual BRep cross-sections."""
import math
from pathlib import Path
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from geometry import ROOT,R,nrm,tan,v,section,loops,sample,visible_edges
from reportlab.pdfbase import pdfmetrics
import sys
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from drawing_numbers import deviation_display
from roughness_symbol import general_finish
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


PX=67; PYM=82; PYA=173; PYB=270
CA=(370,117); CB=(474,267); K=5
def mainproj(p): return (PX+2*p[0],PYM-2*p[1])
def viewAproj(p): return (PX+2*p[0],PYA-2*p[1])
def auxproj(p): return (PX+2*p[0],PYB-2*p[1])
def Aproj(p): return (CA[0]-K*p[2],CA[1]-K*p[1])
def Bproj(p): return (CB[0]-K*p[2],CB[1]-K*p[1])
def proj(s,edges,fn):
    for e in edges:
        p=[fn(q) for q in sample(e)]
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
def cross(s,edges,fn):
    for ps in [[fn(q) for q in l] for l in loops(edges)]:
        s.hatchpoly(ps[:-1])
def axviews(solid):
    return [visible_edges(solid,nrm(a),(1,0,0)) for a in (90,0,67)]
def sections(solid):
    return [section(solid,(k['section_x'],0,0),(1,0,0)) for k in R["keyways"]]
def arrow(s,a,b):
    s.line(a,b,.3);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);s.arrow(*b,dx/m,dy/m)
def view_arrow(s,a,b,mutation=None):
    m=math.dist(a,b);ux,uy=(b[0]-a[0])/m,(b[1]-a[1])/m
    head=2.7 if mutation=='old_view_arrow' else 5.5
    half=.55 if mutation=='old_view_arrow' else head*math.tan(math.radians(17.5/2))
    if mutation=='reverse_view_arrow':ux,uy=-ux,-uy
    if mutation=='short_view_stem':m=8
    tail=(b[0]-m*ux,b[1]-m*uy);base=(b[0]-head*ux,b[1]-head*uy)
    s.line(tail,b,.22);s.poly([b,(base[0]-half*uy,base[1]+half*ux),(base[0]+half*uy,base[1]-half*ux)],fill=1)
def axis_datum(s,x,y,t,mutation=None):
    # §6.6 and fig25a: base edge on diameter line extension.
    if mutation=='old_axis_triangle':return s.datum(x,y,t)
    if mutation=='axis_off_dimension':x+=5
    h=3.1 if mutation=='old_triangle_size' else 3.5
    half=1.7 if mutation=='old_triangle_size' else h*math.tan(math.pi/6)
    s.poly([(x-half,y),(x+half,y),(x,y-h)],fill=1)
    s.line((x,y-h),(x,y-8),.22);s.rect(x-3.5,y-15,x+3.5,y-8,.24);s.text(x,y-9.75,t,3.5)
def cutmark(s,x,y,letter):
    # Section viewed along -X, consistently for A and B.
    for sign in (-1,1):
        p=(x,y+sign*37);s.line((x,y+sign*32),(x,y+sign*41),.65)
        arrow(s,(x+11,p[1]),p);s.text(x+15,p[1]+(4 if sign<0 else (4 if letter=="А" else 3)),letter,7)
def vec(a,b):
    m=math.dist(a,b);return ((b[0]-a[0])/m,(b[1]-a[1])/m)
def odim(s,p1,p2,off,t,dev,short=False):
    """Dimension along an arbitrary segment, signed deviation stack remains legible."""
    a=(p1[0]+off[0],p1[1]+off[1]);b=(p2[0]+off[0],p2[1]+off[1]);d=vec(a,b)
    e=vec(p1,a); ext=(e[0]*2,e[1]*2)
    s.line(p1,(a[0]+ext[0],a[1]+ext[1]),.22)
    s.line(p2,(b[0]+ext[0],b[1]+ext[1]),.22)
    s.line(a,b,.22)
    s.arrow(*a,-d[0],-d[1]);s.arrow(*b,*d)
    cx=(a[0]+b[0])/2;cy=(a[1]+b[1])/2
    # Normalize rotation to reading direction. Offset text on upper-left side of line.
    angle=math.degrees(math.atan2(-d[1],d[0]))
    if angle>90:angle-=180
    if angle<=-90:angle+=180
    rad=math.radians(angle);dx,dy=-math.sin(rad),-math.cos(rad)
    cx+=2*dx;cy+=2*dy
    s.c.saveState();s.c.translate(*s.p(cx,cy));s.c.rotate(angle)
    s.dtext(0,s.h,t,dev=dev)
    s.c.restoreState()
def xy(fn,u,t,a):
    q=v(0,u,t,a);return fn((q.x,q.y,q.z))
def fmt(x):return ('%g'%x).replace('.',',')
def dev(x):return tuple(('+' if q>0 else '')+fmt(q) for q in x)
def angle(s,center,ang,wrong=False,mutation=None):
    a=math.radians(ang);cx,cy=center;r=93
    # Real reference: A slot pointing upwards, B points clockwise-left in end view.
    s.center((cx,cy),(cx,cy-101))
    tip=(cx-r*math.sin(a),cy-r*math.cos(a))
    s.center((cx,cy),(cx-101*math.sin(a),cy-101*math.cos(a)))
    s.arc(cx,cy,r,90,ang,.22)
    s.arrow(cx,cy-r,1,0)
    s.arrow(*tip,-math.cos(a),math.sin(a))
    s.text(cx-44,cy-87,('77°' if wrong else '67°')+'±0,5°',3.6 if mutation=='wrong_angle_font' else 3.5)
def mass_contract(solid):
    return {"designation":R["designation"],"revision":R["revision"],"stage":"prototype","drawing_kind":"part",
            "source":"calculated","context_ref":"Авторский учебный образец СПУРВ.0061",
            "volume_ref":"Объём повторно импортированного STEP, мм³","density_ref":"Учебный паспорт: 7850 кг/м³",
            "volume_mm3":f"{solid.Volume():.6f}","density_kg_m3":str(R["density_kg_m3"]),"display_unit":"кг","decimal_places":3}
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();views=axviews(solid);secs=sections(solid)
    s=S(pdf);s.c.setTitle('СПУРВ.0061 - Вал с двумя шпоночными пазами')
    s.rect(20,5,589,415,.6)
    X=lambda x:PX+2*x
    proj(s,views[0],mainproj);proj(s,views[1],viewAproj);proj(s,views[2],auxproj)
    for y in(PYM,PYA,PYB):s.center((PX-6,y),(X(90)+6,y))
    # Main view: projection from +Z, vertical +Y. Both section traces are on this view.
    s.hd(X(0),X(90),20,PYM-28,PYM-30,'90±0,10')
    s.hd(X(0),X(45),32,PYM-28,PYM-30,'45±0,05')
    s.vd(45,PYM-30,PYM+30,X(6),X(6),'⌀30h6',bound_dev(0,-.013,True,mutation))
    s.vd(268,PYM-32,PYM+32,X(88),X(88),'⌀32h6',bound_dev(0,-.016,True,mutation))
    axis_datum(s,45,PYM-30,'А',mutation)
    s.leader((X(.5),PYM-29),(58,43),(95,43),'1×45°')
    s.leader((X(89.5),PYM-31),(254,42),(285,42),'1×45°')
    s.leader((X(45.2),PYM-31.8),(177,38),(215,38),'0,4×45°')
    s.rough(63,128,'0,8');s.line((49,128),(63,128),.22);s.line((49,128),(X(4),PYM+30),.22);s.rough(X(53),PYM-32,'1,6')
    # View V from slot A, direction on main; G from slot B, direction on section B.
    view_arrow(s,(103,36),(103,49),mutation);s.text(107,40,'В',7)
    s.text(PX+90,134,'В',7)
    s.hd(X(0),X(10),215,PYA+28,PYA,'10±0,10')
    s.hd(X(10),X(38),226,PYA,PYA,'28H15',bound_dev(.84,0,True,mutation))
    s.text(PX+90,236,'Г',7)
    s.hd(X(0),X(57),313,PYB+28,PYB,'57±0,10')
    s.hd(X(57),X(85),324,PYB,PYB,'28H15',bound_dev(.84,0,True,mutation))
    cutmark(s,X(24),PYM,'А');cutmark(s,X(71),PYM,'Б')
    # The same looking direction for both removed sections. Section B is not mirrored.
    cross(s,secs[0],Aproj);cross(s,secs[1],Bproj)
    for c,label in [(CA,'А-А (5:1)'),(CB,'Б-Б (5:1)' if mutation!='ref' else 'А-А (5:1)')]:
        s.text(c[0] if c==CA else c[0]+51,(15 if c==CA else 171),label,7)
        s.center((c[0]-82,c[1]),(c[0]+82,c[1]),anchors=[c])
        s.center((c[0],c[1]-82),(c[0],c[1]+82),anchors=[c])
    a=R['keyways'][0];b=R['keyways'][1]
    # A true tangent at the nominal cylinder crown (not the lower chord / visible edge).
    # Flat floor nominal is u=11; extension lines end at true tangent and floor.
    x,y=CA
    y0=y-5*15;y1=y-5*11
    s.line((x-19,y0),(x+31,y0),.22)
    s.hd(x-20,x+20,26,y-5*math.sqrt(15**2-4**2),y-5*math.sqrt(15**2-4**2),'8N9',bound_dev(0,-.036,True,mutation))
    s.vd(458,y-5*math.sqrt(15**2-4**2) if mutation=='chord' else y0,y1,x+20,x+10,'4' if mutation!='depthA' else '3,46',bound_dev(.2,0,False,mutation))
    s.rough(x-10,y1,'3,2' if mutation!='ra' else '6,3')
    # Actual floor/side-fillet is 0.2; dimension radius along arc.
    s.leader((x+5*(4-.2+.2/math.sqrt(2)),y-5*(11+.2-.2/math.sqrt(2))),(458,81),(505,81),'R0,2±0,03')
    # B common orientation. d-t1 from actual opposite cylindrical tangent (u=-16) to floor (u=11).
    p1=xy(Bproj,-16,0,67);p2=xy(Bproj,10.6 if mutation=='wrongBanchor' else 11,0,67)
    # positive perpendicular to ray, choose same extension toward upper-right.
    ang=math.radians(67);off=(90*math.cos(ang),-90*math.sin(ang))
    odim(s,p1,p2,off,'27' if mutation!='depthB' else '26',bound_dev(0,-.2,False,mutation) if mutation!='sign' else bound_dev(.2,0,False,mutation))
    # Width measured along tangent at the two upper side-wall edges.
    u=math.sqrt(16**2-5**2);p1=xy(Bproj,u,-5,67);p2=xy(Bproj,u,5,67)
    off=(-32*math.sin(ang),-32*math.cos(ang))
    odim(s,p1,p2,off,'10N9' if mutation!='swap_width' else '8N9',bound_dev(0,-.036,True,mutation))
    # Actual root R0.3 at +t.
    tip=xy(Bproj,11+.3-.3/math.sqrt(2),5-.3+.3/math.sqrt(2),67)
    s.leader(tip,(367,305),(319,305),'R0,3±0,05')
    # Distinct signed angle verified against source normal, independent of projected volume.
    angle(s,CB,67,wrong=(mutation=='angle'),mutation=mutation)
    # Arrow V on B section, normal to slot opening, matching auxiliary HLR direction.
    a=xy(Bproj,27,0,67);bb=xy(Bproj,24,0,67)
    view_arrow(s,a,bb,mutation);s.text(a[0]-5,a[1]+7,'Г',7)
    if mutation=='duplicate':
        s.text(421,337,'5 +0,2',3.5)
    # Ra grouping and inspection requirements tied to geometric surface classes of both slots.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    for yy,txt in [
        (346,'1. Пазы под призматические шпонки, ГОСТ 23360-78.'),
        (354,'    Торцы пазов — полуокружности; Ra боковых стенок 1,6.'),
        (362,'    Ra дна обоих пазов 3,2. Радиусы у дна — по сечениям.'),
        (370,'2. Угол на Б-Б отсчитывать от направления выхода паза А-А'),
        (378,'    против часовой стрелки; направление взгляда одинаковое.'),
        (386,'3. Неуказанные предельные отклонения: линейных ±0,2 мм,'),
        (394,'    углов ±1°. Заусенцы удалить.'),
        (407,'    Учебное задание. Не для производства.')]:
        s.text(455,98+(yy-346)*.85,txt,3.5,False)
    # Radial runout and shoulder perpendicularity authored in request, not from STEP.
    s.frame(205,123,'0,04',(X(87),PYM+32),(250,119),kind='runout',mutation=mutation)
    s.frame(164,117,'0,05',(X(45),PYM+(30 if mutation=='old_shoulder_corner' else 30.6)),(160,120),kind='perp',mutation=mutation)
    # Title block uses cap-height corrected text scaling.
    t=s.text
    def st(x,y,w,k=3.45,center=True):t(x,y,w,k*CAP,center)
    s.text=st
    form1(s,designation='СПУРВ.0061',name='Вал с двумя пазами',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'] if mutation!='mass' else '0,5170')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0061.step',ROOT/'SPURV-0061.pdf')
