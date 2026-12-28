"""Single A2 native HLR and actual cross sections; equal-diameter seats with distinct fits."""
import math
from terminal_tick import draw_tick
import cadquery as cq
from geometry import ROOT,R,section,loops,sample,visible_edges
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
import sys
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from drawing_numbers import deviation_display
from roughness_symbol import general_finish
def unilateral(upper,lower,fit=False):
    a=deviation_display(upper,lower,with_fit=fit)
    assert a["layout"]=="stack" and not a["outer_parentheses"]
    return a["upper"],a["lower"]
# Independent view mappings: +Z top, bottom -Z with x positive, A/B looking from -Y.
def top(p):return (45+2*p[0],185-2*p[1])
def bottom(p):return (80+p[0],225-p[1])
def A(p):return (332+2*p[0],125-2*p[2])
def B(p):return (332+2*p[0],267-2*p[2])
def views(s):return [visible_edges(s,(0,0,1),(1,0,0)),visible_edges(s,(0,0,-1),(1,0,0))]
def sections(s):return [section(s,(0,y,0),(0,1,0)) for y in (35,10)]
def proj(s,edges,fn):
    for e in edges:
        p=[fn(q) for q in sample(e)]
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
def cross(s,edges,fn):
    for loop in loops(edges):s.hatchpoly([fn(q) for q in loop[:-1]])
def arrow(s,a,b):
    s.line(a,b,.22);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);s.arrow(*b,dx/m,dy/m)
def cutmark(s,x,y,t,mutation=None):
    draw_tick(s,(x,y),(-1 if x<100 else 1,0),3.5,mutation,first=(x,y)==(37,115));arrow(s,(x,y+9),(x,y));s.text(x+3,y-7,t,7) if x<100 else s.text(x-4,y+11,t,7)
def id_callout(s,tip,bend,end,label):
    s.leader(tip,bend,end,label,3.8)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0064','volume_ref':'Повторно импортированный STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();s=S(pdf);s.c.setTitle('СПУРВ.0064 - Плита установочная с двумя посадками');s.rect(20,5,589,415,.6)
    if mutation=='arrow_flip':
        orig=s.arrow
        def flip(x,y,dx,dy):orig(x,y,-dx if abs(x-372)<.001 and abs(y-145)<.001 else dx,dy)
        s.arrow=flip
    v=views(solid);sec=sections(solid);proj(s,v[0],top);proj(s,v[1],bottom);cross(s,sec[0],A);cross(s,sec[1],B)
    # top face labels and actual axes. Bottom is separate named view, direction from B section.
    for q in R['seats']+R['mounts']:
        x,y=q['x'],q['y'];r=(q['counterbore_diameter'] if q['entry']=='top' else q['diameter']+2*q['chamfer']) if 'fit' in q else 7
        a,b=top((x,y,0));s.center((a-r-3,b),(a+r+3,b),anchors=[(a,b)]);s.center((a,b-r-3),(a,b+r+3),anchors=[(a,b)])
        a,b=bottom((x,-y,0));r2=((q['counterbore_diameter'] if q['entry']=='bottom' else q['diameter']+2*q['chamfer'])/2) if 'fit' in q else 3.5
        s.center((a-r2-3,b),(a+r2+3,b),anchors=[(a,b)],solid=r2==3.5);s.center((a,b-r2-3),(a,b+r2+3),anchors=[(a,b)],solid=r2==3.5)
    s.hd(45,285,24,45,45,'120±0,2');s.vd(31,45,185,45,45,'70±0,2')
    for x in (37,293):
        cutmark(s,x,115,'А',mutation);cutmark(s,x,165,'Б',mutation)
    # Number leaders to the actually visible edge; table sets X and Y from lower-left corner.
    # Top bore 1 has visible Ø32 ring, bore 2 has opposite chamfer ring.
    id_callout(s,(105-(20 if mutation=='tip1_inner' else 32)/math.sqrt(2),115-(20 if mutation=='tip1_inner' else 32)/math.sqrt(2)),(60,79),(75,79),'1')
    id_callout(s,(225+21/math.sqrt(2),115-21/math.sqrt(2)),(267,88),(282,88),'2')
    for (x,y,label,dx,dy) in [(69,165,'3',1,-1),(261,165,'4',-1,-1),(69,65,'5',-1,-1),(261,65,'6',1,-1)]:
        tip=(x+dx*7/math.sqrt(2),y+dy*7/math.sqrt(2));bend=(x+dx*13,y+dy*12);end=(bend[0]+(-11 if dx>0 else 11),bend[1]);id_callout(s,tip,bend,end,label)
    # origin and directions; not functional datum identifiers
    s.text(41,195,'0',3.3);arrow(s,(45,192),(63,192));s.text(66,190,'X',3.5)
    arrow(s,(41,190),(41,176));s.text(38,174,'Y',3.5)
    s.text(140,207,'В (1:1)',7)
    # A-A section. Both fits are explicitly assigned to actual walls on respective sides.
    s.text(452,32,'А-А' if mutation!='ref' else 'Б-Б',7)
    for x in (392,512):s.center((x,68),(x,134))
    fit1='20H7' if mutation!='swap_fit' else '20H8';fit2='20H8' if mutation!='swap_fit' else '20H7'
    dev1=unilateral(.021 if mutation not in ('swap_fit','wrong_limit') else .033,0,True)
    dev2=unilateral(.033 if mutation!='swap_fit' else .021,0,True)
    if mutation=='extra_zero':dev1=('(+0,021)','0')
    if mutation=='no_fit_parens':dev1=('+0,021','')
    # Φ at real cylindrical walls, not chamfer boundary; two unique texts in specific regions.
    s.hd(372,412,145,124,124,'⌀'+fit1,dev1)
    s.hd(492,532,60,78,78,'⌀'+fit2,dev2)
    s.hd(360,424,49,77,77,'⌀32',unilateral(.2,0))
    s.hd(480,544,158,125,125,'⌀32',unilateral(.2,0))
    s.vd(321,77,85 if mutation!='wrong_depth_anchor' else 87,332,360,'4±0,1' if mutation!='depth_swap' else '6±0,1',outside_y=None if mutation=='old_depth_text' else 68.5,continuation=mutation!='depth_text_detached')
    s.vd(581,113,125,544,572,'6±0,1' if mutation!='depth_swap' else '4±0,1')
    s.vd(310,77,125,332,332,'24±0,1')
    # Roughness marks must root on the intended small bore wall.
    s.rough(412 if mutation!='rough_wrong_wall' else 532,110,'0,8' if mutation!='swap_ra' else '1,6',rot=90)
    s.rough(492,88,'1,6' if mutation!='swap_ra' else '0,8',rot=-90)
    # Two opposite entry chamfers are explicitly identified by individual leader tips.
    s.leader((372,120) if mutation=='chamfer_wrong_tip' else (371.5,124.5),(350,168),(380,168),'0,5±0,1×45°')
    s.leader((532.5,77.5),(550,60),(575,60),'0,5±0,1×45°')
    # A-to-B parallelism datum on lower continuous land (not an axis).
    s.text(452,205,'Б-Б',7)
    for x in (356,548):s.center((x,212),(x,275))
    s.hd(349,363,207.5,219,219,'⌀7',unilateral(.1,0),short=True)
    s.text(438,215,'4 отв. 3–6 сквозные',3.5)
    # bottom projection designation from section B-B, datum A symbol to middle lower plane.
    arrow(s,(456,293),(456,279));s.text(462,291,'В',7)
    bx,by=420,219 if mutation=='datum_wrong' else 267;s.poly([(bx,by),(bx-1.7,by+3.1),(bx+1.7,by+3.1)] if mutation=='old_datum_orientation' else [(bx,by+3.1),(bx-1.7,by),(bx+1.7,by)],fill=1)
    s.line((bx,by+3.1),(bx,by+8),.22);s.rect(bx-4,by+8,bx+4,by+15,.24);s.text(bx,by+13.5,'А',3.5)
    fx,fy=470,190
    s.rect(fx,fy,fx+29,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24);s.line((fx+22,fy),(fx+22,fy+7),.24)
    s.line((fx+1.1,fy+5.6),(fx+4.9,fy+1.3),.25);s.line((fx+2.9,fy+5.6),(fx+6.7,fy+1.3),.25)
    s.text(fx+14.5,fy+5.35,'0,05',3.3);s.text(fx+25.5,fy+5.35,'А',3.3)
    s.line((fx+29,fy+3.5),(515,fy+3.5),.22);arrow(s,(515,fy+3.5),(530,219))
    # Coordinate table: positions and all centre coordinates, each id explicit.
    xx=[45,84,148,212,285];ys=[310+11*i for i in range(8)]
    s.text(165,303,'Координаты центров отверстий',4.2)
    for y0 in ys:s.line((xx[0],y0),(xx[-1],y0),.22)
    for x0 in xx:s.line((x0,ys[0]),(x0,ys[-1]),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Назначение')]
    for q in R['seats']+R['mounts']:
        xval=q['x']
        if mutation=='table_swap' and q['id'] in ('1','2'):xval=120-xval
        rows.append((q['id'],str(xval),str(q['y']),'Посадочное' if 'fit' in q else 'Крепёжное'))
    for i,row in enumerate(rows):
        for j,t in enumerate(row):s.text((xx[j]+xx[j+1])/2,ys[i]+7.5,t,3.5)
    s.text(45,398,'Координаты X, Y от нуля главного вида.',3.5,False)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    for y,t in [(308,'1. Цековка места 1 со стороны главного вида.'),(315,'    Цековка места 2 со стороны вида В.'),(322,'2. Ra 1,6 на нижней плоскости А.'),(329,'3. Допуск параллельности относится к верхней плоскости.'),(336,'4. Углы указанных фасок ±1°. Заусенцы удалить.'),(343,'5. Неуказанные предельные отклонения: ±0,2 мм, ±1°.'),(351,'Учебное задание. Не для производства.')]:s.text(405,y,t,3.5,False)
    t=s.text
    def st(x,y,w,k=3.45,center=True):t(x,y,w,k*CAP,center)
    s.text=st
    form1(s,designation=R['designation'],name='Плита установочная',material=R['material'],scale='2:1',page_format='А2',revision=R['revision'],mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0064.step',ROOT/'SPURV-0064.pdf')
