"""А2 учебного стакана: торец, А–А, канавка I и схема цементации."""
import argparse
from hashlib import sha256
import json
from math import hypot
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

def drawing(path,g,shift=False,*,wrong_face=False,wrong_datum=False,front_factor=2,detail_xfactor=5,section_shift=0):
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
            s.line((k,0),(k-420,420),.18)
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
        s.arrow(cut,yy,1,0);label(cx-13,yy+1,"А",4.2)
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
    label(328,22,"А–А",5.5)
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
    s.poly([(tx,by),(tx-1.6,by+3),(tx+1.6,by+3)],fill=1)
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
    circ(ox+g["g0"]+g["g1"],oy-2*rg,11,.25)
    s.line((ox+c+d+8,oy-2*rg-8),(ox+c+d+19,oy-2*rg-21))
    label(ox+c+d+20,oy-2*rg-22,"I",4.2)
    label(513,72,"I (5:1)",5.5)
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
    leader("Участок С",(sum(line)/2,y+.9),(135,371),(176,371),3.1)
    label(411,280,"Технические требования",4.8)
    for yy,t in ((291,"1. Цементировать только участок С по схеме."),
                 (300,"2. После шлифования: h 0,70…0,90 мм; 58…62 HRC."),
                 (309,"3. h — эффективная глубина слоя."),
                 (316,"    Метод контроля не утверждён."),
                 (325,"4. ⌀44 +0,025 относится к обоим посадочным пояскам."),
                 (334,"5. Остальные обрабатываемые поверхности: Ra 6,3."),
                 (342,"6. Заусенцы удалить."),
                 (353,"Учебные допуски. Не для производства.")):
        s.text(306,yy,t,3.9,False)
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
            and triangle((x,hi+2),(x-1.6,hi+5),(x+1.6,hi+5))
            and line((x,hi+5),(x,hi+13))
            and word((x-3,hi+13,x+3,hi+19),"А")):
        raise ValueError("PDF_DATUM_TARGET: знак А не привязан к размерной линии наружного Ø60.")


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
                    305<u<584 if x is None else abs(u-x)<max(len(t)*1.3,9))
            ordered=sorted(filter(in_zone,words),key=lambda r:r[0])
            if " ".join(r[4] for r in ordered)!=t:
                raise ValueError(f"PDF: отсутствует или пересекается надпись {t!r}.")
        scales=verify_cup_scales(page,g)
        trace=cup_trace(page,g)
        coverage=verify_dimensions(page,g)
        verify_gdt(page,g)
        for x,y,t,vertical in dimlabels:
            rect=(x-7,y-14,x+4,y+14) if vertical else (x-15,y-7,x+15,y+4)
            content=page.get_text(clip=fitz.Rect(*(v*U for v in rect)))
            if any(part not in content for part in t.split()):
                raise ValueError(f"PDF: размер или отклонение отсутствует в зоне {t!r}.")
    return {"pdf_sha256":sha256(pdf.read_bytes()).hexdigest(),"labels_checked":len(labels)+len(dimlabels),
            "section_treatment_zone":zone,"geometry_gap_mm3":g["gap_mm3"],
            "sheet_format":form,"drawing_scales":scales,"section_trace":trace,"dimension_coverage":coverage,"roughness_trace":cup_roughness_trace(g),"release_allowed":False}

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
