"""One-sheet A2 for an asymmetric fixture-rail undercut. All geometry from reopened STEP."""
import math
import cadquery as cq
from geometry import ROOT,R,section,loops,sample,visible_edges
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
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

PX=62;TY=110;BY=280;AX=445;AZ=155;BX=332;BZ=279
# Views: top +Z and bottom -Z, common +X. Cross sections viewed +X and -Y.
def top(p):return (PX+2*p[0],TY-2*p[1])
def bottom(p):return (112+p[0],BY-p[1])
def A(p):return (AX+2.5*p[1],AZ-2.5*p[2])
def B(p):return (BX+2*p[0],BZ-2*p[2])
def views(s):return [visible_edges(s,(0,0,1),(1,0,0)),visible_edges(s,(0,0,-1),(1,0,0))]
def sections(s):return [section(s,(50,0,0),(1,0,0)),section(s,(0,-23,0),(0,1,0))]
def proj(s,edges,fn):
    for e in edges:
        pts=[fn(p) for p in sample(e)]
        for a,b in zip(pts,pts[1:]):s.line(a,b,.6)
def cross(s,edges,fn):
    for loop in loops(edges):s.hatchpoly([fn(q) for q in loop[:-1]])
def arr(s,a,b):
    s.line(a,b,.25);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);s.arrow(*b,dx/m,dy/m)
def mark(s,letter,x,y,direction):
    dx,dy=direction;s.line((x,y),(x-dy*7,y+dx*7),.65);arr(s,(x-dx*10,y-dy*10),(x,y));s.text(x+16,y+(1 if y<100 else 4),letter,7) if letter=="А" else s.text(x-dx*10-4,y-dy*10-2,letter,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0063','volume_ref':'Повторно импортированный STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();s=S(pdf);s.c.setTitle('СПУРВ.0063 - Планка с Т-образным пазом');s.rect(20,5,589,415,.6)
    v=views(solid);sec=sections(solid)
    proj(s,v[0],top);proj(s,v[1],bottom);cross(s,sec[0],A);cross(s,sec[1],B)
    # Top and bottom views, explicit axis of both hole centers.
    X=lambda x:PX+2*x;T=lambda y:TY-2*y;Y=lambda y:BY+y
    for x in (20,80):
        xx=X(x)
        for xx,yy,r in ((X(x),T(-23),8.5),(112+x,BY-23,7)):
            if yy!=T(-23):s.center((xx-r-4,yy),(xx+r+4,yy),anchors=[(xx,yy)])
            s.center((xx,yy-r-4),(xx,yy+r+4),anchors=[(xx,yy)])
    s.center((X(20)-13,T(-23)),(X(80)+13,T(-23)),anchors=[(X(20),T(-23)),(X(80),T(-23))])
    s.hd(X(0),X(100),25,40,40,'100±0,2')
    s.vd(38,40,180,62,62,'70±0,15')
    s.hd(X(0),X(20),192,180,T(-23),'20±0,1')
    s.hd(X(0),X(80),204,180,T(-23),'80±0,1')
    s.vd(287,T(-23),180,X(80),262,'12±0,1')
    # Cutting traces A at X50 looking from +X: arrows left; B at Y=-23 from -Y: arrows towards top.
    for x,y in [(X(50),33),(X(50),185)]:mark(s,'А',x,y,(-1,0))
    for x in (55,270):mark(s,'Б',x,T(-23),(0,-1))
    s.text(162,238,'В (1:1)',7);s.text(AX,28,'А-А (2,5:1)' if mutation!='ref' else 'Б-Б (2,5:1)',7);s.text(430,216,'Б-Б',7)
    # A true section of the undercut; left datum surface at y=-35.
    y=lambda z:AZ-2.5*z;xx=lambda p:AX+2.5*p
    # Width and independently dimensioned left offsets. Chamfer excluded from mouth dimension.
    s.hd(xx(-35),xx(-4),43,y(24),y(20),'31±0,1')
    s.hd(xx(-4),xx(10),56,y(20),y(20),'14H9',bound_dev(.043,0,True,mutation))
    s.hd(xx(-35),xx(-10),178,y(0),y(6),'25±0,1')
    s.hd(xx(-10),xx(20),166,y(6),y(6),'30±0,1' if mutation!='width' else '28±0,1')
    s.vd(340,y(24),y(0),xx(-35),xx(-35),'24±0,1')
    s.vd(552,y(24),y(16),xx(35),xx(20),'8±0,1')
    s.vd(552,y(6),y(0),xx(20),xx(35),'6±0,1' if mutation!='floor' else '7±0,1')
    s.leader((xx(-4.25),y(23.75)),(406,77),(368,77),'2 фаски 0,5±0,1×45°')
    s.rough(xx(10),y(21),'1,6' if mutation!='ra' else '3,2',rot=90)
    s.rough(xx(5),y(6),'3,2')
    # Datum shown on B section with its triangle pointing at lower surface.
    # B: bottom entry, diameter dimension anchored to actual cylindrical walls.
    s.center((BX+40,BZ-53),(BX+40,BZ+6));s.center((BX+160,BZ-53),(BX+160,BZ+6))
    s.hd(BX+40-8.5,BX+40+8.5,230,BZ-36,BZ-36,'⌀8,5',bound_dev(.1,0,False,mutation),short=True)
    s.hd(BX+160-14,BX+160+14,295,BZ,BZ,'⌀14',bound_dev(.2,0,False,mutation))
    s.vd(554,BZ-8 if mutation!='anchor' else BZ-10,BZ,BX+174,BX+200,'4±0,1')
    s.text(436,306,'2 отв. одинаковые; цековки со стороны В.',3.5)
    arr(s,(438,BZ+20),(438,BZ+8));s.text(444,BZ+18,'В',7)
    # bottom roughness and top parallelism referenced to base A, via explicit TT with datum symbol on bottom.
    # Triangle attached to an extension below the base, not inside part.
    # Datum A at base and parallelism on both top lands; remove redundant rotated text.
    bx=BX+75;by=BZ
    s.poly([(bx,by),(bx-1.7,by+3.1),(bx+1.7,by+3.1)] if mutation=='datum_old_orientation' else [(bx-1.7,by),(bx+1.7,by),(bx,by+3.1)],fill=1)
    s.line((bx,by+3.1),(bx,by+8),.22);s.rect(bx-4,by+8,bx+4,by+15,.24);s.text(bx,by+13.5,'А',3.5)
    fx,fy=494,65
    s.rect(fx,fy,fx+29,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24);s.line((fx+22,fy),(fx+22,fy+7),.24)
    s.line((fx+1.7,fy+5.6),(fx+5.5,fy+1.3),.25);s.line((fx+3.3,fy+5.6),(fx+7,fy+1.3),.25)
    s.text(fx+14.5,fy+5.35,'0,05',3.3);s.text(fx+25.5,fy+5.35,'А',3.3)
    # Leader to top right land, outside section profile around right edge.
    s.line((fx+29,fy+3.5),(530,fy+3.5),.22);arr(s,(530,fy+3.5),(522,95))
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    for yy,txt in [(359,'1. Паз Т-образный, сквозной по всей длине, нестандартный.'),(367,'    Ra боковых стенок горловины 1,6; поднутрения 3,2.'),(375,'2. Ra нижней опорной плоскости 1,6.'),(383,'    Допуск параллельности распространяется на обе площадки.'),(391,'3. Неуказанные предельные отклонения: линейных ±0,2 мм,'),(398,'    углов ±1°. Заусенцы удалить.'),(408,'    Учебное задание. Не для производства.')]:s.text(405,315+(yy-359)*.8,txt,3.3,False)
    # No claim of approved datum scheme: named bottom plane in textual requirement.
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Планка с Т-образным пазом',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0063.step',ROOT/'SPURV-0063.pdf')
