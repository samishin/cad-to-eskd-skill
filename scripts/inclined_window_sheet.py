"""Однолистовой чертёж наклонного окна и проверка конечных линий разреза."""

from hashlib import sha256
from pathlib import Path
import fitz

from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1

LEFT=55
TOP,BOTTOM=57,105
Y0=205
Z=(0,6,12,18,24)


def dimensions(req):
    if (req["size_mm"]!=[70,48,24] or req["window_mm"]!=[6,12,.5]
            or req["lower_center_from_edges_mm"]!=[32,24] or req["top_shift_x_mm"]!=6
            or req["window_ra_um"]!=1.6 or req["other_ra_um"]!=6.3
            or req["name"]!="Плита" or req["material"]!="Сталь 45 ГОСТ 1050-2013"
            or req["revision"]!="01" or req["manufacturing_release_allowed"] is not False):
        raise ValueError("Неподдерживаемые требования учебного профиля.")


def vline(s,x,a,b,label):
    s.line((x,a),(x,b),.22)
    s.arrow(x,a,0,-1);s.arrow(x,b,0,1)
    s.c.saveState();s.c.translate(*s.p(x-1.6,(a+b)/2));s.c.rotate(90)
    s.c.setFont("Drawing",3.75*U);s.c.drawCentredString(0,0,label);s.c.restoreState()


def hline(s,x0,x1,y,label,out=False):
    s.line((x0-4 if out else x0,y),(x1+4 if out else x1,y),.22)
    s.arrow(x0,y,1 if out else -1,0);s.arrow(x1,y,-1 if out else 1,0)
    s.text((x0+x1)/2,y-1.5,label,3.75)


def dash(s,a,b):
    s.c.setDash([6*U,1.3*U,1*U,1.3*U])
    s.line(a,b,.20);s.c.setDash()


def draw(path,g,req,defect=""):
    dimensions(req)
    s=Sheet(path,420,297)
    s.c.setTitle(req["designation"]+" • Плита с наклонным окном")
    s.rect(20,5,415,292,.50)
    sections=g["sections_mm"]
    if defect=="kink":
        sections=[v.copy() for v in sections]
        for j in (0,1):sections[2][j]+=2
    xr=[(125+2*x[0],125+2*x[1]) for x in sections]
    walls=[[(x[i],BOTTOM-2*z) for x,z in zip(xr,Z)] for i in (0,1)]
    s.text(93,39,"А–А",4.7)
    for i,wiggle in enumerate(walls):
        edge=LEFT+140*i
        points=[(edge,BOTTOM),*wiggle,(edge,TOP)] if defect=="kink" else [(edge,BOTTOM),wiggle[0],wiggle[-1],(edge,TOP)]
        s.hatch(points,1,4)
        if defect=="wall_gap" and i==1:
            for a,b in zip(points,points[1:]+points[:1]):
                if (a,b)==(wiggle[0],wiggle[-1]):
                    s.line(a,wiggle[1],.6);s.line(wiggle[3],b,.6)
                else:s.line(a,b,.6)
        else:
            s.poly(points,.6)
    lower=125+sum(sections[0][:2])
    upper=125+sum(sections[-1][:2])
    dash(s,(lower-1,BOTTOM+4),(upper+1,TOP-4))
    # Смещение центров устьев: один независимый продольный размер.
    for x,y in ((lower,BOTTOM),(upper,TOP)):
        s.line((x,y),(x,33),.22)
    hline(s,lower+(2 if defect=="shift_anchor" else 0),upper,34,"6 ±0,05",True)
    # От центра нижнего устья откладывается 32, не размер от верхнего устья.
    for x in (LEFT,lower):
        s.line((x,BOTTOM+1),(x,124),.22)
    hline(s,LEFT,lower,122,"32 ±0,10")
    for y in (TOP,BOTTOM):
        s.line((LEFT,y),(38,y),.22)
    vline(s,40,TOP,BOTTOM,"24 ±0,10")
    # От точки стенки до полки через полость и свободное поле.
    y=81
    x=(walls[0][0][0]+walls[0][-1][0])/2 if defect!="ra_swap" else 115
    elbow=(121,112)
    end=(150,132)
    s.line((x,y),elbow,.24)
    s.line(elbow,end,.24)
    from math import hypot
    length=hypot(x-elbow[0],y-elbow[1])
    s.arrow(x,y,(x-elbow[0])/length,(y-elbow[1])/length)
    for a,b in (((147.4,127.6),end),(end,(154.4,124)),((151.3,124),(174,124))):
        s.line(a,b,.29)
    s.text(158,123.2,"Ra 1,6",3.6,False)

    # Вид сверху в проекционной связи: видимый верхний контур устья.
    s.rect(55,Y0-48,195,Y0+48,.6)
    mid=(sections[-1][0]+sections[-1][1])/2
    ca=125+2*(mid-3);cb=125+2*(mid+3)
    s.c.setLineWidth(.6*U)
    s.c.roundRect(*s.p(ca,Y0+12),(cb-ca)*U,24*U,1*U,stroke=1,fill=0)
    for k in (47,203):
        s.line((k-3,Y0),(k+3,Y0),.74)
        s.line((k,Y0+9),(k,Y0),.3);s.arrow(k,Y0,0,-1)
        s.text(k,Y0+15,"А",4)
    dash(s,(57,Y0),(163,Y0));dash(s,(174,Y0),(193,Y0))
    dash(s,(upper,Y0-15),(upper,Y0+15))
    for x in (ca,cb):
        s.line((x,Y0-12),(x,Y0-26),.22)
    hline(s,ca,cb,Y0-24,"6 +0,05",True)
    for y in (Y0-12,Y0+12):
        s.line((cb,y),(173,y),.22)
    vline(s,171,Y0-12,Y0+12,"12 +0,10")
    s.line((ca+.293,Y0+11.707),(110,Y0+20),.22)
    s.line((110,Y0+20),(77,Y0+20),.22)
    s.arrow(ca+.293,Y0+11.707,.88,-.48)
    s.text(78,Y0+18.5,"4×R0,50 ±0,05",3.5,False)
    for y,start in ((Y0,195),(Y0+48,195)):
        s.line((start,y),(216,y),.22)
    vline(s,214,Y0,Y0+48,"24 ±0,10")
    for y in (Y0-48,Y0+48):
        s.line((55,y),(33,y),.22)
    vline(s,35,Y0-48,Y0+48,"48 ±0,15")
    for x in (55,195):
        s.line((x,Y0+49),(x,272),.22)
    hline(s,55,195,269,"70 ±0,20")

    s.text(231,66,"Технические требования",4.5,False)
    tt=(
        "1. Окно сквозное. Верхнее устье смещено",
        "    вправо относительно нижнего, см. А–А.",
        "2. Контур по толщине сохраняет форму и размеры.",
        "    Положение контура изменяется прямолинейно",
        "    вдоль образующих, параллельных друг другу.",
        "3. Размеры 6 +0,05, 12 +0,10 и R0,50 ±0,05",
        "    относятся к сечениям, параллельным торцам.",
        "4. Ra 1,6 мкм на всех стенках окна.",
        "    Остальные обработанные поверхности: Ra 6,3 мкм.",
        "5. Острые кромки притупить, не более 0,15 мм.",
    )
    for i,t in enumerate(tt):s.text(231,78+i*8,t,3.65,False)
    s.text(231,194,"Учебный образец. Не для производства.",3.7,False)
    form1(s,designation=req["designation"],name=req["name"],material=req["material"],scale="2:1",
          page_format="А3",revision=req["revision"],auxiliary=False)
    s.finish()


def audit(path,g,req):
    dimensions(req)
    with fitz.open(path) as d:
        page,=d
        verify_form1(page,page_format="А3",designation=req["designation"],name=req["name"],
                     material=req["material"],scale="2:1",revision=req["revision"])
        segments=[]
        for p in page.get_drawings():
            if p["color"] is None or max(p["color"])>.1:continue
            for op,*q in p["items"]:
                if op=="l":
                    a,b=[(round(t.x/U,3),round(t.y/U,3)) for t in q]
                    segments.append((tuple(sorted((a,b))),(p["width"] or 0)/U))

        def ink(x,y,delta=.26):
            clip=fitz.Rect(*[(x-delta)*U,(y-delta)*U,(x+delta)*U,(y+delta)*U])
            return any(v<110 for v in page.get_pixmap(matrix=fitz.Matrix(4,4),
                       clip=clip,colorspace=fitz.csGRAY).samples)

        def line(a,b,width,error):
            key=tuple(sorted((a,b)))
            if (not any(key==k and abs(w-width)<.025 for k,w in segments)
                    or not all(ink(a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])) for k in (.10,.30,.50,.70,.90))):
                raise ValueError(error)

        lower,upper=g["sections_mm"][0],g["sections_mm"][-1]
        for i in (0,1):
            line((125+2*lower[i],BOTTOM),(125+2*upper[i],TOP),.60,"PDF_RULED_WALL")
        line((125+sum(lower)-4,34),(125+sum(upper)+4,34),.22,"PDF_SHIFT_ANCHOR")
        line((LEFT,122),(125+sum(lower),122),.22,"PDF_BOTTOM_ANCHOR")
        line((119,81),(121,112),.24,"PDF_RA_WALL")
        line((121,112),(150,132),.24,"PDF_RA_LEADER")
        # На верхнем устье должны остаться 4 дуги и 4 прямые при 2:1.
        curves=[p for p in page.get_drawings() if abs((p["width"] or 0)/U-.6)<.025
                and len(p["items"])==8 and sum(i[0]=="c" for i in p["items"])==4
                and max(abs(k/U-v) for k,v in zip(p["rect"],(125,Y0-12,137,Y0+12)))<.04]
        if len(curves)!=1:
            raise ValueError("PDF_UPPER_PROFILE")
        words=page.get_text("words")
        for a,b,c,e,t in ((110,25,151,35,"6 ±0,05"),(70,113,102,122,"32 ±0,10"),
                          (157,119,178,124.5,"Ra 1,6"),(226,128,410,142,"4. Ra 1,6 мкм на всех стенках окна.")):
            found=[w for w in words if a<=w[0]/U and b<=w[1]/U and w[2]/U<=c and w[3]/U<=e]
            if (" ".join(w[4] for w in found)!=t or any(not any(
                    ink((w[0]+u*(w[2]-w[0]))/U,(w[1]+v*(w[3]-w[1]))/U,.5)
                    for u in (.2,.45,.7) for v in (.35,.55,.72)) for w in found)):
                raise ValueError("PDF_LABEL "+t)
        return dict(pdf_sha256=sha256(Path(path).read_bytes()).hexdigest(),checked_section_walls=2,
                    normalized_shift_mm=(sum(upper[:2])-sum(lower[:2]))/2)
