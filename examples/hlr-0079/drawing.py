from roughness_symbol import general_finish
"""A2 drawing for authored indexing fixture pin."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);assert a['layout']=='stack';return a['upper'],a['lower']
def front(p):return (55+2*p[0],90-2*p[1])
def end(p):return (375+2*p[0],90-2*p[1])
def A(p):return (55+2*p[0],230-2*p[1])
def detail(p):return (365+5*(p[0]-66),235-5*p[1])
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
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def precise_volume(s):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-8,True,False)
    assert err<1e-7
    return p.Mass()
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0079','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{precise_volume(s):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def dia_direct(s,x,y0,y1,label,dev):
    s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-1.8,(y0+y1)/2,label,True,dev)
def axial_chamfer(s,x0,x1,y0,y1,y,label,end_x):
    s.line((x0,y0),(x0,y-2),.22);s.line((x1,y1),(x1,y-2),.22)
    s.line((x0-6,y),(end_x,y),.22)
    s.arrow(x0,y,1,0);s.arrow(x1,y,-1,0);s.text((x1+6+end_x)/2,y-2,label,3.5)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0079 - Палец фиксирующий')
    solid=cq.importers.importStep(str(step)).val();f,e,a=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,e,end);cut(s,a,A,only=mutation=='section_only')
    s.text(151,173,'А-А',5 if mutation=='small_image_labels' else 7)
    X=lambda x:55+2*x;Z=lambda z:90-2*z;Y=lambda y:230-2*y
    # Overall and stepped axial lengths, explicitly tied to front end.
    s.hd(X(0),X(96),24,Z(17),Z(8),'96±0,2')
    s.hd(X(0),X(42),31,Z(17),Z(11.2),'42±0,1')
    s.hd(X(0),X(10),45,Z(17),Z(17),'10±0,1')
    s.vd(37,Z(17),Z(-17),X(0),X(0),'⌀34±0,2')
    # Actual cylindrical diameters, with an independently addressed text gap
    # in the centreline at both vertical size annotations.
    dia_direct(s,123,Z(12),Z(-12),'⌀24h6',dev(0,-.013,True))
    dia_direct(s,179,Z(9),Z(-9),'⌀18h6',dev(0,-.011 if mutation!='wrong_fit' else -.013,True))
    s.center((48,90),(111,90));s.center((128,90),(167,90));s.center((184,90),(222,90));s.center((223,90),(239,90),anchors=[(231,90)],solid=mutation!='wrong_small_center');s.center((240,90),(254,90))
    s.center((231,81),(231,99),anchors=[(231,90)],solid=mutation!='wrong_small_center')
    s.rough(X(20),Z(12),'1,6')
    s.rough(X(49),Z(9),'0,8' if mutation!='wrong_ra' else '3,2')
    s.rough(X(78),Z(9),'0,8')
    # Groove from head seating shoulder X=10, not front face X=0.
    s.hd(X(10),X(70),139,Z(-17),Z(-7),'60±0,1' if mutation!='wrong_groove_offset' else '70±0,1')
    s.hd(X(88),X(96),139,99,Z(-8),'8±0,1',short=True)
    for x in (47,255):mark(s,x,90,'А',-1 if mutation=='reverse_cut_arrow' else 1)
    # End view from -X in direct first-angle alignment. The flat dimension
    # witnesses the actual vertical flank ends rather than a circumscribed circle.
    yy=90+2*math.sqrt(17**2-14**2)
    s.hd(347,403,139,yy,yy,'28',dev(0,-.2))
    s.center((335,90),(415,90),anchors=[(375,90)])
    s.center((375,50),(375,130),anchors=[(375,90)])
    s.text(375,148,'Размер между лысками',3.3)
    # Real full section through pin axis and transverse hole axis.
    # Chamfers of shoulder and tip are shown: actual axial size witnesses,
    # outside opposing arrows, continuous dimension line and label extension.
    axial_chamfer(s,X(41.2),X(42),Y(12),Y(11.2),190,'0,8±0,1×45°',180)
    axial_chamfer(s,X(95),X(96),Y(9),Y(8),202,'1±0,1×45°' if mutation!='wrong_tip_chamfer' else '0,8±0,1×45°',291)
    # Section centreline aligned to the longitudinal axis and bore centre.
    s.center((48,230),(254,230),anchors=[(231,230)])
    s.center((231,207),(231,253),anchors=[(231,230)])
    l,r=X(85.5),X(90.5);y=270
    for x in (l,r):s.line((x,Y(-9)),(x,y+2),.22)
    s.line((l-6,y),(265,y),.22);s.arrow(l,y,1,0);s.arrow(r,y,-1,0)
    s.dtext(252,y-1.6,'⌀5',dev=dev(.1,0));s.text(252,279,'Сквозное',3.3)
    # Datum A: seating face of head at X=10 (shown as planar shoulder, not axis).
    dx,dy=75,256
    s.poly([(dx,dy),(dx+3.1,dy-1.7),(dx+3.1,dy+1.7)],fill=1)
    s.line((dx+3.1,dy),(83,dy),.22);s.line((83,dy),(83,271),.22);s.rect(79,271,87,278,.24);s.text(83,276.5,'А' if mutation=='repeat_datum' else 'В',3.5)
    # Parallelism of X=42 shoulder face to head seating face.
    x,y=150,268
    s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7))
    s.line((x+1.8,y+5.4),(x+4.0,y+1.6),.25);s.line((x+3.7,y+5.4),(x+5.9,y+1.6),.25)
    s.text(x+14.5,y+5.35,'0,05',3.3);s.text(x+25.5,y+5.35,'А' if mutation=='repeat_datum' else 'В',3.3)
    s.line((150,271.5),(143,263),.22);s.line((143,263),(139,250),.22)
    dd=math.hypot(4,13);s.arrow(139,250,-4/dd,-13/dd)
    # The enlarged groove is the real section cropped between X=66 and 78,
    # not a redrawn nominal sketch.
    s.circle(199,230,22,.22)
    s.leader((199,208),(199,180),(215,180),'I' if mutation=='latin_detail' else 'Б',7,False)
    s.text(395,169,'I (5:1)' if mutation=='latin_detail' else 'Б (5:1)',7)
    if mutation!='missing_detail':
        left=[(365,189),(367,209),(363,232),(367,256),(365,281)];right=[(425,189),(427,209),(423,232),(427,256),(425,281)]
        s.c.saveState();cp=s.path(left+right[::-1]);s.c.clipPath(cp,stroke=0,fill=0)
        cut(s,a,detail,only=True)
        s.c.restoreState()
        # Thin break lines at the two clipping edges.
        for x in (365,425):
            for p,q in zip([(x,190),(x+2,209),(x-2,232),(x+2,256)],[(x+2,209),(x-2,232),(x+2,256),(x,280)]):s.line(p,q,.22)
        s.center((359,235),(431,235))
        s.hd(385,405,180,190,190,'4±0,1')
        s.vd(447,200,270,405,405,'⌀14',dev(0,-.1))
        rough_lead(s,(395,270),(395,295),'3,2')
    # Unspecified surfaces and drawing form.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
    if mutation=='TT_heading':s.text(409,299,'Технические требования',3.3,False)
    for yy,txt in [(306,'1. Общие допуски по ГОСТ 30893.1-2002 - m.'),(314,'2. Ось поперечного отверстия перпендикулярна лыскам головки, отклонение ±1°.'),(322,'3. Расстояние между осями отверстия и шейки ⌀18 не более 0,1 мм.'),(330,'4. Заусенцы удалить. Ra 0,8 на обоих участках шейки ⌀18.'),(338,'5. Учебное задание. Не для производства.')]:
        s.text(27 if mutation=='TT_wrong_place' else 409,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Палец фиксирующий',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0079.step',ROOT/'SPURV-0079.pdf')
