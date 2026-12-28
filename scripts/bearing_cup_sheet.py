"""А2 учебного стакана: торец, А–А, канавка Б и схема цементации."""
import argparse
from hashlib import sha256
import json
from math import hypot,sqrt
import os
from pathlib import Path
import tempfile

import fitz
from assembly_sheet import Sheet, U
from treatment_audit import graphic_zone
from form1_layout import form1, verify_form1
from roughness_trace import cup_roughness_trace
from bearing_cup_dimensions import verify_dimensions
from pdf_scale import verify_cup_scales
from pdf_sections import cup_trace

def n(v):
    return f"{v:g}".replace(".",",")

def drawing(path,g,shift=False,*,wrong_face=False,wrong_datum=False,front_factor=2,detail_xfactor=5,section_shift=0,detail_mutation=None,datum_mutation=None):
    s=Sheet(path,594,420)
    s.rect(20,5,589,415,.70)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont('CupOblique',str(Path(os.environ.get("ESKD_DEJAVU_DIR","/usr/share/fonts/truetype/dejavu"))/"DejaVuSansCondensed-Oblique.ttf")))
    labels=[]
    def label(x,y,t,k=4):
        s.text(x,y,t,k)
        labels.append((x,y,t))
    def hatch(pts,pitch=5):
        s.c.saveState();s.c.clipPath(s.path(pts),stroke=0,fill=0)
        for k in range(0,1020,pitch):
            s.line((k,0),(k-420,420),.24)
        s.c.restoreState()
    def dash(a,b,style=(7,2,1,2),width=.22):
        s.c.setDash([k*U for k in style]);s.line(a,b,width);s.c.setDash()
    def circ(x,y,r,width=.65,dashed=False):
        if dashed:s.c.setDash([7*U,2*U,U,2*U])
        s.c.setLineWidth(width*U);s.c.circle(*s.p(x,y),r*U,stroke=1,fill=0)
        s.c.setDash()
    dimlabels=[]
    def dimension_text(x,y,t,vertical=False):
        s.c.saveState()
        s.c.translate(*s.p(x,y))
        if vertical:s.c.rotate(90)
        s.c.setFont("CupOblique",4.2*U)
        parts=t.split(" ")
        unilateral=len(parts)==2 and parts[1][0] in "+−"
        if unilateral:
            value,deviation=parts
            tw=pdfmetrics.stringWidth(value,"CupOblique",4.2*U)
            dw=pdfmetrics.stringWidth(deviation,"CupOblique",2.75*U)
            base=-(tw+dw+.45*U)/2
            s.c.drawString(base,0,value)
            s.c.setFont("CupOblique",2.75*U)
            s.c.drawString(base+tw+.45*U,(1.9 if deviation[0]=="+" else -.75)*U,deviation)
        else:
            s.c.drawCentredString(0,0,t)
        s.c.restoreState()
        dimlabels.append((x,y,t,vertical))
    def hdim(x0,x1,y,start,t):
        for x,start0 in zip((x0,x1),start):
            s.line((x,start0),(x,y+(-2 if y<start0 else 2)))
        s.line((x0,y),(x1,y));s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0)
        dimension_text((x0+x1)/2,y-1.6,t)
    def vdim(x,y0,y1,start,t):
        for y in (y0,y1):s.line((start,y),(x+(2 if x>start else -2),y))
        s.line((x,y0),(x,y1));s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
        dimension_text(x-1.6,(y0+y1)/2,t,True)
    def leader(t,a,b,c,k=3.8):
        s.line(a,b);s.line(b,c)
        dx,dy=a[0]-b[0],a[1]-b[1]
        mag=(dx*dx+dy*dy)**.5;s.arrow(*a,dx/mag,dy/mag)
        label((b[0]+c[0])/2,b[1]-1.4,t,k)
    def ra(x,y,side,value):
        # Свой знак на конкретной образующей, не на оси или дне канавки.
        s.line((x-2.4,y+side*3.1),(x,y))
        s.line((x,y),(x+3.8,y+side*6.6))
        s.line((x+3.8,y+side*6.6),(x+24,y+side*6.6))
        label(x+12,y+side*6.6-1.4,value,3.2)
    a,b,c,d,e=(g[k] for k in ("st","fl","g0","g1","end"))
    ro,rf,ri,rs,rg,p,h=(g[k] for k in ("rear","front","small","seat","groove","p","h"))
    expected=(30,45,18,22,24,24,38,44,48,58,3.5,37)
    if tuple(g[k] for k in ("rear","front","small","seat","groove","st","fl","g0","g1","end","h","p"))!=expected:
        raise ValueError("Эти учебные требования нельзя переносить на другую геометрию.")
    # Правый торец: только видимые окружности; канавка видна на разрезе.
    cx,cy=142,141
    for r in (rf,rs,ri):circ(cx,cy,front_factor*r)
    circ(cx,cy,2*p,.21,True)
    for dx,dy in ((2*p,0),(0,2*p),(-2*p,0),(0,-2*p)):
        circ(cx+dx,cy+dy,2*h)
        dash((cx+dx-10,cy+dy),(cx+dx+10,cy+dy))
        dash((cx+dx,cy+dy-10),(cx+dx,cy+dy+10))
    dash((cx-98,cy),(cx+98,cy))
    dash((cx,cy-99),(cx,cy+99))
    for yy in (cy-98,cy+98):
        cut=cx+section_shift
        s.line((cut,yy-3),(cut,yy+3),.65);s.line((cut-10,yy),(cut,yy),.35)
        s.arrow(cut,yy,1,0);label(cx-15,yy+1,"А",8.4)
    # Четыре отверстия одного массива: размер, тип и положение раздельно.
    t=(cx-5,cy-2*p-5); bend=(103,39)
    s.line(t,bend);s.line(bend,(43,39))
    dx,dy=t[0]-bend[0],t[1]-bend[1];m=hypot(dx,dy)
    s.arrow(*t,dx/m,dy/m)
    label(72,28,"4 отв. сквозные",3.9)
    dimension_text(72,37,f"⌀{n(2*h)} +0,15")
    # Позиционный допуск связан с обозначением группы сквозных отверстий.
    s.line((56,39),(56,45))
    s.rect(43,45,75,53,.30)
    for k in (50,69):s.line((k,45),(k,53))
    circ(46.5,49,1.35,.24)
    s.line((44.1,49),(48.9,49),.24)
    s.line((46.5,46.6),(46.5,51.4),.24)
    s.text(56,50.4,"⌀0,20",3.5)
    circ(65.5,49,1.8,.24);s.text(65.5,50.0,"А",2.7)
    s.text(72,50.4,"А",3.5)
    # Теоретически точные диаметр окружности центров и шаг.
    leader(f"⌀{n(2*p)}",(cx-2*p*0.7071,cy+2*p*0.7071),(34,248),(66,248),3.8)
    s.rect(42,241,58,247.6,.24)
    label(103,246,"Окружность центров",3.7)
    label(75,258,"Шаг",3.75)
    label(90,258,"90°",3.75)
    s.rect(83,252.5,97,260,.24)
    label(151,258,"Поворот группы не нормирован",3.25)
    # Ось разреза; материал возле осевых отверстий разбит на два реальных контура.
    ox,oy=270,141
    def sec(poly,sign):
        pts=[(ox+2*z,oy+sign*2*r) for z,r in poly]
        s.poly(pts,.65);hatch(pts)
    main=[(0,ro),(b,ro),(b,p-h),(e,p-h),(e,rs),(d,rs),(d,rg),(c,rg),(c,rs),(a,rs),(a,ri),(0,ri)]
    lip=[(b,p+h),(b,rf),(e,rf),(e,p+h)]
    for sign in (-1,1):
        sec(main,sign);sec(lip,sign)
    for lo,hi in ((ox-11,288),(298,394),(404,410)):
        dash((lo,oy),(hi,oy))
    label(328,23,"А–А",8.4)
    hdim(ox,ox+2*e,37,(oy-2*ro,oy-2*rf),f"{n(e)} ±0,15")
    hdim(ox+2*b,ox+2*e,45,(oy-2*rf,oy-2*rf),f"{n(e-b)} ±0,10")
    hdim(ox,ox+2*a,242,(oy+2*ro,oy+2*rs),f"{n(a)} ±0,10")
    hdim(ox+2*d,ox+2*e,252,(oy+2*rg,oy+2*rf),f"{n(e-d)} ±0,08")
    vdim(254,oy-2*ro,oy+2*ro,ox,f"⌀{n(2*ro)} −0,12")
    vdim(296,oy-2*ri,oy+2*ri,ox,f"⌀{n(2*ri)} +0,12")
    vdim(402,oy-2*rs,oy+2*rs,ox+2*e,f"⌀{n(2*rs)} +0,025")
    vdim(418,oy-2*rf,oy+2*rf,ox+2*e,f"⌀{n(2*rf)} ±0,20")
    # Базовая ось задана диаметром заднего наружного цилиндра.
    bx,by=254,oy+2*ro+2
    tx=254+16 if wrong_datum else bx
    # §6.6, рис.25: производная ось наружного Ø60; не знак полной плоскости.
    # Продолжение диаметральной размерной линии соединяет её стрелку с основанием.
    if datum_mutation not in ("detached","legacy_detached"):
        s.line((bx,by-2),(tx,by))
    if datum_mutation in ("inverted","legacy_detached"):
        s.poly([(tx,by),(tx-1.6,by+3),(tx+1.6,by+3)],fill=1)
    else:
        s.poly([(tx,by+3),(tx-1.6,by),(tx+1.6,by)],fill=1)
    s.line((tx,by+3),(bx,by+11))
    s.rect(bx-3,by+11,bx+3,by+17,.30);label(bx,by+15.4,"А",3.6)
    # Перпендикулярность переднего фланцевого торца к базовой оси.
    fx,fy=458,227
    s.rect(fx,fy,fx+30,fy+8,.30)
    for dx in (7,23):s.line((fx+dx,fy),(fx+dx,fy+8))
    s.line((fx+1.5,fy+5.9),(fx+5.5,fy+5.9),.29)
    s.line((fx+3.5,fy+2.1),(fx+3.5,fy+5.9),.29)
    s.text(fx+15,fy+5.7,"0,06",3.55)
    s.text(fx+26.5,fy+5.7,"А",3.55)
    t=(ox+2*(b if wrong_face else e),oy+2*(p+h)+4); q=(444,fy+4)
    s.line(t,q);s.line(q,(fx,fy+4))
    dx,dy=t[0]-q[0],t[1]-q[1];m=(dx*dx+dy*dy)**.5
    s.arrow(*t,dx/m,dy/m)
    # Радиальное биение задано для каждого из двух поясков относительно А.
    for fx,fy,tip in ((316,118,(349,97)),(332,151,(379,185))):
        s.rect(fx,fy,fx+29,fy+8,.30)
        for k in (7,22):s.line((fx+k,fy),(fx+k,fy+8))
        s.line((fx+1.6,fy+6.2),(fx+5.4,fy+1.8),.24)
        s.line((fx+5.4,fy+1.8),(fx+3.1,fy+2.2),.24)
        s.line((fx+5.4,fy+1.8),(fx+5.3,fy+4.0),.24)
        s.text(fx+14.5,fy+5.45,"0,05",3.45);s.text(fx+25.5,fy+5.45,"А",3.45)
        edge=(fx+29,fy+4)
        s.line(edge,tip)
        dx,dy=tip[0]-edge[0],tip[1]-edge[1];m=hypot(dx,dy)
        s.arrow(*tip,dx/m,dy/m)
    ra(ox+2*a+4,oy-2*rs,1,"Ra 0,8")
    ra(ox+2*d+5,oy-2*rs,1,"Ra 0,8")
    # Выносной элемент: фактический участок разреза, а не вновь заданная геометрия.
    # Б — буквенное обозначение в порядке после разреза А–А.
    # Окружность, выноска и полка адресуются фактическому пазу.
    gx,gy=ox+g["g0"]+g["g1"],oy-2*rg
    circ(gx+(3 if detail_mutation=="wrong_circle" else 0),gy,11,.25)
    k=11/sqrt(2)
    s.line((gx+k,gy-k),(gx+19,gy-21))
    if detail_mutation!="missing_shelf":s.line((gx+19,gy-21),(gx+35,gy-21))
    marker="I" if detail_mutation=="roman" else "Б"
    title="В" if detail_mutation=="mismatch" else marker
    label(gx+27,gy-22.6,marker,4.2 if detail_mutation=="small" else 8.4)
    label(513,73,title+" (5:1)",8.4)
    mx,my=497,131
    w=(d-c)*5; depth=(rg-rs)*5
    poly=[(mx-23,my-31),(mx+w+23,my-31),(mx+w+23,my),(mx+w,my),
          (mx+w,my-depth),(mx,my-depth),(mx,my),(mx-23,my)]
    visible_poly=[(mx+(x-mx)*detail_xfactor/5 if mx<=x<=mx+w else x,y) for x,y in poly]
    s.poly(visible_poly,.65);hatch(visible_poly,4)
    hdim(mx,mx+w,151,(my,my),f"{n(d-c)} +0,10")
    leader(f"⌀{n(2*rg)} ±0,12",(mx+w/2,my-depth),(535,93),(573,93),4)

    # Упрощённое изображение: верхняя половина с внутренней поверхностью.
    tx,ty=82,398
    points=[(tx+2*z,ty-2*r) for z,r in
            [(0,ro),(b,ro),(b,rf),(e,rf),(e,rs),(d,rs),(d,rg),(c,rg),(c,rs),(a,rs),(a,ri),(0,ri)]]
    s.poly(points,.65);hatch(points);dash((tx-6,ty),(tx+2*e+6,ty))
    label(141,296,"Схема цементации",5.0)
    y=ty-2*rs
    line=(tx+2*a,tx+2*c)
    if shift:dash((tx,ty-2*ri+.9),(tx+2*a,ty-2*ri+.9),(8,2,1,2),.55)
    else:dash((line[0],y+.9),(line[1],y+.9),(8,2,1,2),.55)
    leader("Участок В",(sum(line)/2,y+.9),(135,371),(176,371),3.1)
    if detail_mutation=="tt_header":label(478,280,"Технические требования",4.8)
    for yy,t in ((291,"1. Цементировать только участок В по схеме."),
                 (300,"2. После шлифования: h 0,70…0,90 мм; 58…62 HRC."),
                 (309,"3. h — эффективная глубина слоя."),
                 (316,"    Метод контроля не утверждён."),
                 (325,"4. ⌀44 +0,025 мм относится к обоим посадочным пояскам."),
                 (334,"5. Остальные обрабатываемые поверхности: Ra 6,3."),
                 (342,"6. Заусенцы удалить."),
                 (353,"Учебные допуски. Не для производства.")):
        s.text(407,yy,t,3.9,False)
        labels.append((None,yy,t.strip()))
    form1(s,designation="СПУРВ.0018",name="Стакан подшипника",
          material="Сталь 20Х",scale="2:1",page_format="А2",revision="03")
    s.finish()
    return labels,dimlabels,dict(surface="seat_inner_before_groove",axial_mm=line,
                                 y_surface_mm=y,scheme_mm=(74,300,202,364))

def verify_gdt(page,g):
    """Проверка двух привязок профиля А2 по векторной геометрии PDF."""
    lines,triangles,rectangles,curves=[],[],[],[]
    for path in page.get_drawings():
        edges=[((a.x/U,a.y/U),(b.x/U,b.y/U)) for kind,*pts in path["items"]
               if kind=="l" for a,b in [pts]]
        if path["type"]=="s" and path.get("width"):
            lines.extend((a,b,path["width"]/U) for a,b in edges)
        rectangles.extend(tuple(v/U for v in item[1]) for item in path["items"] if item[0]=="re")
        if sorted(item[0] for item in path["items"])==["c"]*4:
            curves.append(tuple(v/U for v in path["rect"]))
        if path["type"]=="f" and len(edges)==3:
            triangles.append(tuple(a for a,_ in edges))

    def near(p,q):
        return hypot(p[0]-q[0],p[1]-q[1])<.04  # Погрешность PDF, не допуск детали.

    def line(p,q,thick=False):
        return any((w>=.6 if thick else w<=.35) and
                   ((near(a,p) and near(b,q)) or (near(b,p) and near(a,q)))
                   for a,b,w in lines)

    def triangle(*pts):
        return any(all(any(near(p,q) for q in t) for p in pts) for t in triangles)

    def word(rect,value):
        return page.get_text(clip=fitz.Rect(*(v*U for v in rect))).strip()==value

    # Положение рамки фиксировано профилем. Торец и диапазон его
    # материала получаются из импортированного STEP, а не из генератора выносок.
    x=270+2*g["end"]
    y=141+2*(g["p"]+g["h"])
    tip,knee,entry=(x,y+4),(444,231),(458,231)
    dx,dy=tip[0]-knee[0],tip[1]-knee[1]
    h=hypot(dx,dy)
    dx,dy=dx/h,dy/h
    a,b=tip[0]-2.7*dx,tip[1]-2.7*dy
    if not (line((x,y),(x,141+2*g["front"]),thick=True)
            and line(tip,knee) and line(knee,entry)
            and triangle(tip,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx))
            and line((459.5,232.9),(463.5,232.9))
            and line((461.5,229.1),(461.5,232.9))
            and word((465,227,481,235),"0,06") and word((481,227,488,235),"А")):
        raise ValueError("PDF_GDT_TARGET: рамка ⊥ 0,06 | А не привязана к переднему торцу.")

    lo,hi=141-2*g["rear"],141+2*g["rear"]
    x=254
    # Проверяем обе выносные линии от наружного Ø60 и совмещение
    # знака базы с продолжением той же диаметральной размерной линии.
    if not (line((x,lo),(x,hi))
            and all(line((270,y0),(x-2,y0)) for y0 in (lo,hi))
            and line((x,hi),(x,hi+2))
            and triangle((x,hi+5),(x-1.6,hi+2),(x+1.6,hi+2))
            and line((x,hi+5),(x,hi+13))
            and any(all(abs(a-b)<.04 for a,b in zip(box,(x-3,hi+13,x+3,hi+19))) for box in rectangles)
            and word((x-3,hi+13,x+3,hi+19),"А")):
        raise ValueError("PDF_DATUM_TARGET: знак А не соединён с продолжением размерной линии наружного Ø60 (§6.6).")
    # Физическая видимость соединения и ориентации; извлекаемые пути не доказывают
    # отсутствие белой маски PDF. 600dpi в отдельных малых окрестностях, без OCR.
    def datum_dark(px,py):
        z=page.get_pixmap(matrix=fitz.Matrix(600/72,600/72),colorspace=fitz.csGRAY,alpha=False,
            clip=fitz.Rect((px-.08)*U,(py-.08)*U,(px+.08)*U,(py+.08)*U))
        return sum(v<128 for v in z.samples)/len(z.samples)
    black=[datum_dark(x,hi+t) for t in (.4,1,1.6,2.4,4.4,5.5,9,12.5)]
    black += [datum_dark(x+dx,hi+2.6) for dx in (-.9,.9)]
    white=[datum_dark(x+dx,hi+4.4) for dx in (-.9,.9)]
    if not (min(black)>.65 and max(white)<.2):
        raise ValueError("PDF_DATUM_TARGET: фактический растр символа или соединения отсутствует/инвертирован.")


    def match_box(items,expected):
        return any(all(abs(a-b)<.04 for a,b in zip(box,expected)) for box in items)

    def arrow(tip,start):
        dx,dy=tip[0]-start[0],tip[1]-start[1]
        h=hypot(dx,dy)
        dx,dy=dx/h,dy/h
        a,b=tip[0]-2.7*dx,tip[1]-2.7*dy
        return triangle(tip,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx))

    for fx,fy,tip in ((316,118,(349,141-2*g["seat"])),(332,151,(379,141+2*g["seat"]))):
        edge=(fx+29,fy+4)
        if not (match_box(rectangles,(fx,fy,fx+29,fy+8)) and line(edge,tip) and arrow(tip,edge)
                and line((fx+1.6,fy+6.2),(fx+5.4,fy+1.8))
                and word((fx+7,fy,fx+22,fy+8),"0,05") and word((fx+22,fy,fx+29,fy+8),"А")):
            raise ValueError("PDF_GDT_TARGET: не подтверждено биение посадочного пояска.")
    hole_tip=(137,141-2*g["p"]-5)
    if not (all(match_box(rectangles,box) for box in ((43,45,75,53),(42,241,58,247.6),(83,252.5,97,260)))
            and match_box(curves,(63.7,47.2,67.3,50.8))
            and match_box(curves,(45.15,47.65,47.85,50.35))
            and line((56,39),(56,45)) and line((103,39),(43,39))
            and line(hole_tip,(103,39)) and arrow(hole_tip,(103,39))
            and word((50,45,63,53),"⌀0,20") and word((69,45,75,53),"А")):
        raise ValueError("PDF_GDT_TARGET: не подтверждены рамка положения осей отверстий или точные размеры.")
    return {"role":"derived_axis","source":"rear_outer_diameter","diameter_mm":2*g["rear"],"dimension_line_mm":[[254,lo],[254,hi]],"collinear_extension_mm":[[254,hi],[254,hi+2]],"triangle_base_mm":[[252.4,hi+2],[255.6,hi+2]],"triangle_apex_mm":[254,hi+5],"raster_dark_fractions":black,"raster_white_fractions":white}

def verify_detail_labels(page,g):
    """Independent PDF geometry + label glyph witnesses for this fixed profile."""
    from fontTools.ttLib import TTFont
    EPS=.07
    gx,gy=270+g["g0"]+g["g1"],141-2*g["groove"]
    paths=page.get_drawings()
    circle=[]
    for p in paths:
        if p["type"]=="s" and len(p["items"])==4 and all(i[0]=="c" for i in p["items"]):
            x,y,X,Y=[q/U for q in p["rect"]]
            if max(abs(x-gx+11),abs(X-gx-11),abs(y-gy+11),abs(Y-gy-11))<EPS and .15<(p["width"] or 0)/U<.35 and p["dashes"]=="[] 0":circle.append(p)
    if len(circle)!=1:raise ValueError("PDF_DETAIL: неверная замкнутая окружность выноски.")
    k=11/sqrt(2);expected=[((gx+k,gy-k),(gx+19,gy-21)),((gx+19,gy-21),(gx+35,gy-21))]
    lines=[(tuple((v.x/U,v.y/U) for v in i[1:])) for p in paths if p["type"]=="s" for i in p["items"] if i[0]=="l"]
    def near(a,b):return hypot(a[0]-b[0],a[1]-b[1])<EPS
    if not all(any(near(a,p) and near(b,q) or near(a,q) and near(b,p) for p,q in lines) for a,b in expected):
        raise ValueError("PDF_DETAIL: нет связи окружности и полки выносного элемента.")
    # Raw character records with their actual font identity and point size.
    chars=[(ch,sp["size"],sp["font"]) for block in page.get_text("rawdict")["blocks"] if block["type"]==0
           for line in block["lines"] for sp in line["spans"] for ch in sp["chars"]]
    def in_zone(ch,box):
        x,y,X,Y=ch["bbox"];a,b,c,d=box
        return a<(x+X)/2/U<c and b<(y+Y)/2/U<d
    dims=[(ch,sz,font) for ch,sz,font in chars if ch["c"]=="5" and in_zone(ch,(318,29,323,37))]
    if len(dims)!=1:raise ValueError("PDF_DETAIL: нет свидетеля размерной цифры 5.")
    def glyph_h(ch,sz,font):
        path=(str(Path(os.environ.get("ESKD_DEJAVU_DIR","/usr/share/fonts/truetype/dejavu"))/"DejaVuSansCondensed-Oblique.ttf") if "Obli" in font
              else str(Path(os.environ.get("ESKD_DEJAVU_DIR","/usr/share/fonts/truetype/dejavu"))/"DejaVuSans.ttf"))
        with TTFont(path) as tt:
            glyph=tt["glyf"][tt.getBestCmap()[ord(ch["c"])]]
            return (glyph.yMax-glyph.yMin)/tt["head"].unitsPerEm*sz/U
    dim_h=glyph_h(*dims[0])
    def raster_h(ch,sz,font):
        # Restrict to cap region of the witness glyph, excluding its shelf/nearby geometry.
        h=glyph_h(ch,sz,font); baseline=ch["origin"][1]/U
        clip=fitz.Rect(ch["bbox"][0],(baseline-h-.25)*U,ch["bbox"][2],(baseline+.15)*U)
        scale=8
        px=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        buf=px.samples_mv
        rows=[i for i in range(px.height) if any(v<145 for v in buf[i*px.stride:i*px.stride+px.width])]
        if not rows:return 0.0
        return (max(rows)-min(rows)+1)/(U*scale)
    dim_raster=raster_h(*dims[0])
    if not abs(dim_raster-dim_h)<.25:raise ValueError("PDF_DETAIL: несоответствие фактической высоты размерной цифры.")
    zones=[("Б", (gx+19,gy-33,gx+35,gy-21)),("Б",(487,61,512,76)),
           ("А",(118,32,134,46)),("А",(118,229,134,243)),("А",(315,12,328,25)),("А",(328,12,342,25))]
    result=[]
    for letter,box in zones:
        matches=[(ch,sz,font) for ch,sz,font in chars if ch["c"]==letter and in_zone(ch,box)]
        if len(matches)!=1:raise ValueError("PDF_DETAIL: отсутствует или не связана буква "+letter)
        ch,sz,font=matches[0];h=glyph_h(ch,sz,font)
        if not 1.8<=h/dim_h<=2.2:raise ValueError("PDF_DETAIL: высота буквы не приблизительно вдвое размерной цифры.")
        clip=fitz.Rect(ch["bbox"])
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        if not any(v<145 for v in pix.samples_mv):raise ValueError("PDF_DETAIL: буква невидима.")
        actual=raster_h(ch,sz,font)
        if abs(actual-h)>.25 or not 1.8<=actual/dim_raster<=2.2:
            raise ValueError("PDF_DETAIL: фактическая растровая высота буквы не подтверждена.")
        result.append({"letter":letter,"glyph_height_mm":round(h,3),
                       "raster_height_mm":round(actual,3),"ratio_to_dimension":round(actual/dim_raster,3)})
    if "Б (5:1)" not in page.get_text() or "Технические требования" in page.get_text():
        raise ValueError("PDF_DETAIL: неправильное обозначение/заголовок ТТ.")
    # Confirm all numbered clauses and the reserve immediately above stamp; no invented material.
    import re
    numbered=[]
    for block in page.get_text("dict")["blocks"]:
        if block.get("type")!=0:continue
        for line in block["lines"]:
            text="".join(sp["text"] for sp in line["spans"]).strip()
            if re.match(r"^[1-6]\. ",text):
                x,y,X,Y=[q/U for q in line["bbox"]]
                if not (404<=x<X<=589 and 280<=y<Y<=355):
                    raise ValueError("PDF_DETAIL: ТТ не над штампом.")
                numbered.append(text)
    if [t[:2] for t in numbered]!=["1.","2.","3.","4.","5.","6."] or "⌀44 +0,025 мм" not in numbered[3]:
        raise ValueError("PDF_DETAIL: неполные ТТ или единицы.")
    return {"designation":"Б","source_center_mm":[gx,gy],"shelf_checked":True,
            "dimension_digit_height_mm":round(dim_h,3),"dimension_digit_raster_height_mm":round(dim_raster,3),
            "letters":result,"TT_over_stamp":True,"TT_numbered_clauses":6}

def verify(pdf,g,meta):
    labels,dimlabels,zone=meta
    issue=graphic_zone(pdf,**zone)
    if issue:raise ValueError(json.dumps(issue,ensure_ascii=False))
    with fitz.open(pdf) as doc:
        page=doc[0]
        form=verify_form1(page,page_format="А2",designation="СПУРВ.0018",
                          name="Стакан подшипника",material="Сталь 20Х",scale="2:1",revision="03")
        words=page.get_text("words")
        for x,y,t in labels:
            def in_zone(r):
                u=(r[0]+r[2])/2/U
                return y-5<(r[1]+r[3])/2/U<y and (
                    406<u<587 if x is None else abs(u-x)<(24 if t=="Б (5:1)" else max(len(t)*1.3,9)))
            ordered=sorted(filter(in_zone,words),key=lambda r:r[0])
            if " ".join(r[4] for r in ordered)!=t:
                raise ValueError(f"PDF: отсутствует или пересекается надпись {t!r}.")
        scales=verify_cup_scales(page,g)
        detail=verify_detail_labels(page,g)
        trace=cup_trace(page,g)
        coverage=verify_dimensions(page,g)
        datum=verify_gdt(page,g)
        for x,y,t,vertical in dimlabels:
            rect=(x-7,y-14,x+4,y+14) if vertical else (x-15,y-7,x+15,y+4)
            content=page.get_text(clip=fitz.Rect(*(v*U for v in rect)))
            if any(part not in content for part in t.split()):
                raise ValueError(f"PDF: размер или отклонение отсутствует в зоне {t!r}.")
    return {"pdf_sha256":sha256(pdf.read_bytes()).hexdigest(),"labels_checked":len(labels)+len(dimlabels),
            "section_treatment_zone":zone,"geometry_gap_mm3":g["gap_mm3"],
            "sheet_format":form,"drawing_scales":scales,"detail_labels":detail,"section_trace":trace,"dimension_coverage":coverage,"roughness_trace":cup_roughness_trace(g),"derived_axis_datum":datum,"release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("output",type=Path)
    p=cli.parse_args()
    g=json.loads(p.geometry.read_text())
    if p.output.exists():cli.error("Не перезаписываю существующий PDF.")
    with tempfile.TemporaryDirectory(dir=p.output.parent) as tmp:
        target=Path(tmp)/"drawing.pdf"
        out=verify(target,g,drawing(target,g))
        target.rename(p.output)
    print(json.dumps(out,ensure_ascii=False,indent=2))
