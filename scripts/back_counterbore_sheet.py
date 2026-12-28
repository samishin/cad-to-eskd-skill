"""Фиксированный учебный лист корпуса и независимые проверки зон PDF."""
from hashlib import sha256
from pathlib import Path
from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1
from z_bracket_sheet import dim, leader
from early_roughness import draw_basic,general,S41

SPEC={
    "designation":"СПУРВ.0041","name":"Корпус","revision":"01",
    "material":"Сталь 45 ГОСТ 1050-2013", "manufacturing_release_allowed":False,
    "outline_mm_tol":[[110,.2],[74,.2],[72,.2]],
    "side_pocket_mm_tol":[[30,.2],[48,.15],[14,.15],[50,.15],[58,.2],[4,.15]],
    "bore_axis_yz_mm_tol":[[28,.1],[39,.1]],
    "bore_mm_limits":[11,0,.1],
    "counterbore_mm_tol":[[24,.05],[8,.1]],
    "counterbore_side":"pocket_x30",
    "mounting_mm_tol":[[9,.1],[95,.15],[18,.15],[56,.15]],
    "roughness_um":{"counterbore_shoulder":1.6,"other":6.3},
    "edge_break_max_mm":.15,
}


def validate(req):
    if set(req)!=set(SPEC)|{"step_sha256","protocol_sha256"} or any(req.get(k)!=v for k,v in SPEC.items()):
        raise ValueError("COUNTERBORE_REQUIREMENTS: только утверждённые учебные значения.")


def draw(path,g,req,defect=""):
    validate(req)
    if [tuple(k) for k in g["bore_cylinders"]]!=[(5.5,0,22,28,39),(12,22,30,28,39)]:
        raise ValueError("COUNTERBORE_INTAKE")
    s=Sheet(path,594,420)
    s.c.setTitle("СПУРВ.0041 • Корпус с обратной цековкой")
    s.rect(20,5,589,415,.5)
    # Общее обозначение для остальных поверхностей — в правом верхнем углу.
    general(s,(533,26),S41,value="Ra 6,3",bracket_tip=(574,26),brackets=(567,582,25),bracket_size=4.4,general_text_size=3.3)


    def xz(ox, oy, scale):
        return lambda x, z: (ox + x * scale, oy - z * scale)


    def block(proj, x0, z0, x1, z1):
        a=proj(x0,z1); b=proj(x1,z0)
        s.rect(*a,*b,.55)


    def hdim(a,b,y,label):
        dim(s,a,b,(a[0],y),(b[0],y),label)


    def vdim(a,b,x,label):
        # Стрелки вверх и вниз; надпись читается снизу.
        p,q=sorted((a,b),key=lambda p:-p[1])
        dim(s,p,q,(x,p[1]),(x,q[1]),label)


    def center(a,b):
        s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
        s.line(a,b,.18); s.c.setDash()


    def circle(x,y,r):
        s.c.setLineWidth(.48*U); s.c.circle(*s.p(x,y),r*U)


    def rough(tip, elbow, value):
        x,y=elbow; s.line(tip,elbow,.2)
        draw_basic(s,(x,y),S41,value=value)


    p=xz(58,191,2)
    block(p,0,0,110,72)
    s.c.setLineWidth(.5*U)
    s.c.roundRect(*s.p(*p(30,14)),96*U,100*U,8*U)
    hdim(p(0,72),p(110,72),33,"110 ±0,20")
    vdim(p(0,0),p(0,72),38,"72 ±0,20")
    hdim(p(30,64),p(78,64),47,"48 ±0,15")
    hdim(p(0,0),p(30,14),202,"30 ±0,20")
    vdim(p(78,14),p(78,64),236,"50 ±0,15")
    vdim(p(78,14),p(110,0),289,"14 ±0,15")
    leader(s,p(32,63.4),(141,82),"4 скругл. R4 ±0,15")
    # След А–А изображён на торцевом виде, не на плоскости самого разреза.
    q=xz(337,191,2)
    block(q,0,0,74,72)
    x,y=q(46,39)
    circle(x,y,11)
    center((x-15,y),(x+15,y)); center((x,y-15),(x,y+15))
    hdim(q(0,72),q(74,72),36,"74 ±0,20")
    hdim(q(46,39),q(74,0),202,"28 ±0,10")
    vdim(q(0,0),q(46,39),316,"39 ±0,10")
    for yy in (40,198):
        s.line((x,yy-3),(x,yy+3),.60)
        s.line((x,yy),(x-7,yy),.26); s.arrow(x-7,yy,-1,0)
        s.text(x+8,46 if yy==40 else 199.3,"А",7.27)
    # Главный разрез: X по горизонтали, Z вверх; отверстие и полость не штриховать.
    r=xz(58,375,2)
    zones=[
        [(0,0),(110,0),(110,72),(0,72),(0,44.5),(22,44.5),(22,51),
         (30,51),(30,64),(78,64),(78,14),(30,14),(30,27),(22,27),(22,33.5),(0,33.5)]
    ]
    # Полость и отверстие вместе образуют разомкнутый боковой вырез стенки.
    for z in zones:
        pts=[r(*t) for t in z]
        s.c.saveState(); s.c.clipPath(s.path(pts),stroke=0,fill=0)
        for k in range(0,850,6): s.line((k,0),(k-430,430),.19)
        s.c.restoreState(); s.poly(pts,.54)
    center(r(-6,39),r(43,39))
    s.text(166,222,"А–А",7.27)
    ax,ay=r(16,54); bx,by=r(34,24)
    s.c.setLineWidth(.24*U)
    s.c.ellipse(*s.p(ax,by),*s.p(bx,ay))
    # Preserve ellipse target, relocate shelf into white cavity to clear the wall.
    from math import hypot
    tip=r(34,39);elbow=(147,260);dx,dy=tip[0]-147,tip[1]-260;h=hypot(dx,dy)
    s.line(tip,elbow,.24);s.arrow(*tip,dx/h,dy/h)
    s.line(elbow,(147+s.c.stringWidth("Б","Drawing",7.27*U)/U+3,260),.24)
    s.text(148,258.4,"Б",7.27,False)
    s.text(344,218,"Б (5:1)",7.27)
    # Выносной элемент: перенос цилиндров 0–22 и 22–30 с общими гранями.
    d=xz(314,302,5)
    detail=(((0,5.5),(5,5.5),(5,12),(13,12),(13,15)),
            ((0,-5.5),(5,-5.5),(5,-12),(13,-12),(13,-15)))
    if defect=="side":
        detail=tuple(tuple((13-x,z) for x,z in row) for row in detail)
    if defect!="side":
        for row,outer in zip(detail,(15,-15)):
            pts=[d(*v) for v in (*row,(0,outer))]
            s.c.saveState(); s.c.clipPath(s.path(pts),stroke=0,fill=0)
            for k in range(0,850,6): s.line((k,0),(k-430,430),.19)
            s.c.restoreState()
            # Тонкие плавные линии обрыва отличают выносной элемент от полной детали.
            yy=d(0,outer)[1]
            path=s.c.beginPath(); path.moveTo(*s.p(314,yy))
            path.curveTo(*s.p(334,yy-2),*s.p(353,yy+2),*s.p(379,yy))
            s.c.setLineWidth(.21*U); s.c.drawPath(path)
    for pts in detail:
        for a,b in zip(pts,pts[1:]):s.line(d(*a),d(*b),.54)
    center(d(-1,0),d(15,0))
    hdim(d(0 if defect=="depth" else 5,12),d(13,12),259,"8 ±0,10")
    leader(s,d(10,12),(381,242),"⌀24 ±0,05")
    leader(s,d(1,5.5),(397,263),"⌀11         ")
    s.text(406,258.8,"+0,10",2.5,False)
    s.text(406,262,"0",2.5,False)
    rough(d(9,-12) if defect=="rough" else d(5,-9),(382,333),"Ra 1,6")
    # Вид сверху развернут в отдельном масштабе для группы крепёжных отверстий.
    a,b=453,260
    s.text(a+55,238,"В (1:1)",7.27)
    s.rect(a,b,a+110,b+74,.5)
    s.c.setDash([3*U,1.3*U])
    s.line((a+30,b+74),(a+30,b+16),.2)
    s.line((a+30,b+16),(a+78,b+16),.2)
    s.line((a+78,b+16),(a+78,b+74),.2)
    s.c.setDash()
    vdim((a+30,b+16),(a,b+74),447,"58 ±0,20")
    for v in (18,56):
        px,py=a+95+(.7 if defect=="mounting" and v==56 else 0),b+74-v
        circle(px,py,4.5); center((px-7,py),(px+7,py)); center((px,py-7),(px,py+7))
    # Направление взгляда сверху на главном виде.
    s.line((292,52),(292,61),.28); s.arrow(292,61,0,1)
    s.text(292,48,"В",7.27)
    # Положение обоих отверстий от левого и переднего торцов; таблица ниже.
    s.text(461,351,"2 отв. ⌀9 ±0,10 сквозные; X от левого торца 95 ±0,15",3.1,False)
    s.text(461,356,"Y от плоскости входа 18 ±0,15 и 56 ±0,15",3.1,False)

    s.text(500,55,"1. Цековка со стороны полости.",3.35,False)
    s.text(500,62,"    Ra уступа цековки 1,6 мкм.",3.35,False)
    s.text(500,69,"2. Притупить острые кромки до 0,15 мм.",3.35,False)
    s.text(500,83,"Учебный образец.",3.35,False)
    s.text(500,90,"Не для производства.",3.35,False)
    form1(s,designation=req["designation"],name=req["name"],material=req["material"],
          scale="2:1",page_format="А2",revision=req["revision"],auxiliary=False)
    s.finish()


def mounting_coverage(page,geometry,req):
    """Связь фиксированной группы из CAD с действительными окружностями на виде В."""
    import fitz
    note_area=fitz.Rect(*(v*U for v in (457,346,586,359)))
    note=" ".join(page.get_text(clip=note_area).split())
    expected=("2 отв. ⌀9 ±0,10 сквозные; X от левого торца 95 ±0,15 "
              "Y от плоскости входа 18 ±0,15 и 56 ±0,15")
    if note!=expected:
        raise ValueError("COUNTERBORE_MOUNTING_DIMENSIONS")
    found=[]
    for d in page.get_drawings(extended=True):
        if d["type"]!="s" or d["level"]!=0 or [i[0] for i in d["items"]]!=["c"]*4:
            continue
        x0,y0,x1,y1=[q/U for q in d["rect"]]
        if 453<x0<x1<563 and 260<y0<y1<334:
            found.append((round((x0+x1)/2,3),round((y0+y1)/2,3),
                          round(x1-x0,3),round(y1-y0,3)))
    features=geometry["mounting_through_z"]
    if len(features)!=2:
        raise ValueError("COUNTERBORE_MOUNTING_CAD")
    expected=[]
    rows=[]
    for f in features:
        x,y=f["center_xy_mm"]
        diameter=f["diameter_mm"]
        if f["ends_z_mm"]!=[0,72]:
            raise ValueError("COUNTERBORE_MOUNTING_CAD")
        expected.append((453+x,334-y,diameter,diameter))
        rows.append({"feature":f"mount_Z_{x:g}_{y:g}", "view":"В",
                     "cad_xy_mm":[x,y],"cad_diameter_mm":diameter,
                     "requirement_diameter_mm_tol":req["mounting_mm_tol"][0]})
    if sorted(found)!=sorted(expected):
        raise ValueError("COUNTERBORE_MOUNTING_PROJECTION")
    return rows


ANNOTATION_ZONES={
    "4 скругл. R4 ±0,15":[120,69,178,89],
    "Б (5:1)":[320,206,370,224],
    "⌀24 ±0,05":[380,234,414,246],
}


def audit(path,g,req):
    import fitz
    from pdf_annotation_clearance import inspect
    validate(req)
    with fitz.open(path) as doc:
        if len(doc)!=1:
            raise ValueError("COUNTERBORE_PAGE_COUNT")
        p=doc[0]
        from pdf_early_roughness import check_early
        check_early(p,"0041")
        verify_form1(p,page_format="А2",designation=req["designation"],name=req["name"],
                     scale="2:1",material=req["material"],revision=req["revision"])
        text=" ".join(p.get_text().split())
        for token in ("А–А","Б (5:1)","В (1:1)","110 ±0,20","74 ±0,20","72 ±0,20",
                      "48 ±0,15","30 ±0,20","50 ±0,15","14 ±0,15","58 ±0,20",
                      "R4 ±0,15","28 ±0,10","39 ±0,10","⌀24 ±0,05","⌀11","+0,10",
                      "8 ±0,10","⌀9 ±0,10","95 ±0,15","18 ±0,15 и 56 ±0,15",
                      "Ra 1,6","Ra 6,3","до 0,15","Не для производства."):
            if token not in text:
                raise ValueError("COUNTERBORE_ANNOTATION: "+token)
        def cell(x0,y0,x1,y1):
            return " ".join(p.get_text(clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U)).split())
        if cell(405.5,255.7,419,259.7)!="+0,10" or cell(405.5,259.5,419,263)!="0":
            raise ValueError("COUNTERBORE_DIAMETER_DEVIATIONS")
        line_set=set()
        def key(x,y):
            return round(x/U,2),round(y/U,2)
        for obj in p.get_drawings():
            for it in obj["items"]:
                if it[0]=="l":
                    line_set.add(frozenset((key(*it[1]),key(*it[2]))))
        def ensure(a,b,error):
            if frozenset((a,b)) not in line_set:
                raise ValueError(error)
        # Независимо от текста, положение уступа следует из цилиндров STEP и масштаба.
        bore,cb=g["bore_cylinders"]
        cad_x=lambda x: 58+2*x
        cad_z=lambda z: 375-2*z
        ensure((cad_x(cb[1]),cad_z(cb[4]+cb[0])),
               (cad_x(cb[2]),cad_z(cb[4]+cb[0])),"COUNTERBORE_SECTION_SIDE")
        detail_x=lambda x: 314+5*(x-17)
        detail_z=lambda z: 302-5*(z-cb[4])
        l,r=detail_x(cb[1]),detail_x(cb[2])
        yb,yc=detail_z(bore[4]+bore[0]),detail_z(cb[4]+cb[0])
        ensure((l,yb),(l,yc),"COUNTERBORE_DETAIL_SIDE")
        ensure((l,yc),(r,yc),"COUNTERBORE_DETAIL_SIDE")
        ensure((l,259),(r,259),"COUNTERBORE_DEPTH_ORIGIN")
        ensure((l,detail_z(cb[4]-9)),(382,333),"COUNTERBORE_ROUGHNESS_TARGET")
        coverage=mounting_coverage(p,g,req)
        layout=inspect(p,ANNOTATION_ZONES)
        failed=[r for r in layout["results"] if r["state"]!="clear_for_checked_strokes"]
        if failed:
            raise ValueError(f'COUNTERBORE_PDF_LAYOUT: {failed[0]["label"]} ({failed[0]["state"]})')
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"page_format":"А2",
            "counterbore_side":req["counterbore_side"],"annotation_layout_zones":len(ANNOTATION_ZONES),"feature_coverage":coverage,
            "manufacturing_release_allowed":False}
