"""Втулка А3: видимые привязки требования о направлении следов."""

from hashlib import sha256
from math import cos,hypot,radians,sin
from pathlib import Path
import fitz

from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1

OX,CY=60,112
SCHEMES=((78,242),(165,242))


def validate(r):
    if (r["band_intervals_mm"]!=[[0,27],[33,60]] or r["bore_mm"]!=45
            or r["bore_deviation_mm"]!=[0,.025] or r["finish"]!="crossed"
            or r["ra_um"]!=.4 or r["reference"]!="circumferential"
            or r["angles_deg"]!=[30,60] or r["angle_tolerance_deg"]!=3
            or r["name"]!="Втулка" or r["material"]!="Сталь 45 ГОСТ 1050-2013"
            or r["revision"]!="01" or r["manufacturing_release_allowed"] is not False):
        raise ValueError("Не подтверждён контракт учебных поясков.")


def target(x,r):
    return OX+2*x,CY+2*r


def sign(s,center,tip,letter,no_cross=False):
    x,y=center
    s.line(tip,(x,y),.25)
    dx,dy=tip[0]-x,tip[1]-y
    norm=hypot(dx,dy)
    s.arrow(*tip,dx/norm,dy/norm)
    for a,b in (((x-2.6,y-4.4),(x,y)),((x,y),(x+4.4,y-8)),((x+1.3,y-8),(x+28,y-8))):
        s.line(a,b,.30)
    s.text(x+7,y-9.2,"Ra 0,4",3.7,False)
    s.text(x+22,y-1.6,letter,4.0,False)
    if not no_cross:
        for a,b in (((x+7,y-6.2),(x+11,y-2.2)),((x+11,y-6.2),(x+7,y-2.2))):
            s.line(a,b,.28)


def hd(s,x0,x1,start,y,label,out=False,label_center=None):
    for x,z in zip((x0,x1),start):
        s.line((x,z),(x,y+1 if y>z else y-1),.22)
    s.line((x0-4 if out else x0,y),(x1+4 if out else x1,y),.22)
    s.arrow(x0,y,1 if out else -1,0);s.arrow(x1,y,-1 if out else 1,0)
    center=(x0+x1)/2 if label_center is None else label_center
    if label_center is not None:s.line((x1+4,y),(label_center+12,y),.22)
    s.text(center,y-1.55,label,3.55)


def vd(s,x,y0,y1,start,label):
    if start is not None:
        for y in (y0,y1):
            s.line((start,y),(x+1 if x>start else x-1,y),.22)
    s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
    s.c.saveState();s.c.translate(*s.p(x-1.4,(y0+y1)/2))
    s.c.rotate(90);s.c.setFont("Drawing",3.65*U);s.c.drawCentredString(0,0,label);s.c.restoreState()


def endpoints(x,y,ang,span=12):
    rad=radians(ang)
    a=round(span*cos(rad),3)
    b=round(span*sin(rad),3)
    return (round(x-a,3),round(y-b,3)),(round(x+a,3),round(y+b,3))


def draw(path,g,r,defect=""):
    validate(r)
    if g["cylinders"]!=[[0,10,64],[0,27,45],[10,60,58],[27,33,48],[33,60,45]]:
        raise ValueError("Не подтверждены интервалы поясков из STEP.")
    s=Sheet(path,420,297)
    s.c.setTitle(r["designation"]+" • Два пояска")
    s.rect(20,5,415,292,.50)
    for flip in (-1,1):
        p=[target(x,d*flip) for x,d in ((0,32),(10,32),(10,29),(60,29),(60,22.5),
                                       (33,22.5),(33,24),(27,24),(27,22.5),(0,22.5))]
        s.hatch(p,1,4);s.poly(p,.6)
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
    s.line((52,CY),(112,CY),.2);s.line((124,CY),(185,CY),.2);s.c.setDash()
    s.text(120,12,"Осевой разрез",4.4)
    hd(s,60,80,(48,48),39,"10 ±0,10")
    hd(s,60,114,(48,67),25,"27 ±0,10")
    hd(s,114,126,(67,67),43,"6 ±0,10",True,145)
    hd(s,60,180,(176,170),192,"60 ±0,15")
    vd(s,43,48,176,60,"⌀64 ±0,10")
    vd(s,192,54,170,180,"⌀58 ±0,10")
    vd(s,212,67,157,180,"2 пояска ⌀45 +0,025")
    vd(s,120,64,160,None,"⌀48 ±0,10")

    targets=[target(14,22.5),target(47,22.5)]
    if defect=="swap_leads":targets.reverse()
    if defect=="groove":targets[0]=target(30,24)
    for i,(center,tip) in enumerate(zip(((75,135),(147,135)),targets)):
        sign(s,center,tip,"АБ"[i],no_cross=defect=="hide_cross" and i==1)

    s.text(121,211,"Схемы развёртки поясков (условно)",4,True)
    for i,(x,y) in enumerate(SCHEMES):
        s.rect(x-31,y-20,x+35,y+21,.22)
        s.text(x+2,y-22,f"Поясок {'АБ'[i]}",3.5)
        s.line((x-20,y+13),(x+24,y+13),.24)
        s.arrow(x+24,y+13,1,0)
        s.line((x-20,y+13),(x-20,y-12),.24)
        s.arrow(x-20,y-12,0,-1)
        if defect=="swap_axes" and i==1:
            s.text(x+27,y+14,"z",3.7);s.text(x-20,y-13,"s",3.7)
        else:
            s.text(x+27,y+14,"s",3.7);s.text(x-20,y-13,"z",3.7)
        angle=r["angles_deg"][i]
        if defect=="swap_traces":angle=r["angles_deg"][1-i]
        s.line(*endpoints(x,y,angle),.34)
        if not (defect=="single_trace" and i==1):
            s.line(*endpoints(x,y,-angle),.34)
        s.text(x+11,y-13.2,("60°" if defect=="acute_only" else f"±{angle}°"),3.65)
    s.text(121,274,"s — окружное направление; z — вдоль оси втулки",3.55)

    s.text(242,48,"Технические требования",4.5,False)
    tt=(
        "1. Оба пояска ⌀45: Ra 0,4 мкм, направление",
        "    неровностей перекрещивающееся.",
        "2. Поясок А — со стороны фланца; поясок Б —",
        "    за разгрузочной канавкой, см. осевой разрез.",
        "3. Угол каждого семейства следов отсчитывать",
        "    от окружного направления s на развёртке.",
        "4. Поясок А: +30° и −30°; поясок Б: +60° и −60°.",
        "    Отклонение каждого угла не более 3°.",
        "5. Ra остальных обработанных поверхностей",
        "    не более 6,3 мкм.",
        "6. Острые кромки притупить, не более 0,15 мм.",
    )
    for i,t in enumerate(tt):s.text(242,60+i*8,t,3.65,False)
    s.text(242,176,"Учебный образец. Не для производства.",3.7,False)
    form1(s,designation=r["designation"],name=r["name"],material=r["material"],scale="2:1",
          page_format="А3",revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,g,r):
    validate(r)
    with fitz.open(path) as d:
        page,=d
        verify_form1(page,page_format="А3",designation=r["designation"],name=r["name"],material=r["material"],
                     scale="2:1",revision=r["revision"])
        segments=[]
        for p in page.get_drawings():
            if p["color"] is None or max(p["color"])>.1:continue
            for op,*q in p["items"]:
                if op=="l":
                    a,b=[(round(t.x/U,3),round(t.y/U,3)) for t in q]
                    segments.append((tuple(sorted((a,b))),(p["width"] or 0)/U))

        def ink(x,y,delta=.24):
            clip=fitz.Rect(*[(x-delta)*U,(y-delta)*U,(x+delta)*U,(y+delta)*U])
            return any(v<110 for v in page.get_pixmap(matrix=fitz.Matrix(4,4),
                       clip=clip,colorspace=fitz.csGRAY).samples)

        def line(a,b,width,error):
            key=tuple(sorted((a,b)))
            if (not any(key==k and abs(w-width)<.025 for k,w in segments)
                    or not all(ink(a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])) for k in (.10,.30,.50,.70,.90))):
                raise ValueError(error)

        def words(box,t):
            a,b,c,e=box
            found=page.get_text("words",clip=fitz.Rect(a*U,b*U,c*U,e*U))
            if (" ".join(w[4] for w in found)!=t or any(not any(
                    ink((w[0]+u*(w[2]-w[0]))/U,(w[1]+v*(w[3]-w[1]))/U,.45)
                    for u in (.2,.45,.7) for v in (.35,.55,.72)) for w in found)):
                raise ValueError("PDF_LABEL "+t)

        internal=[(l,h,diameter) for l,h,diameter in g["cylinders"] if diameter<=48]
        for lo,hi,diameter in internal:
            for flip in (-1,1):
                line(target(lo,flip*diameter/2),target(hi,flip*diameter/2),.60,"PDF_BAND")
        for i,((x,y),tip) in enumerate(zip(((75,135),(147,135)),(target(14,22.5),target(47,22.5)))):
            line(tip,(x,y),.25,"PDF_FINISH_TARGET")
            line((x+7,y-6.2),(x+11,y-2.2),.28,"PDF_CROSSED_SYMBOL")
            line((x+11,y-6.2),(x+7,y-2.2),.28,"PDF_CROSSED_SYMBOL")
            words((x+6,y-13,x+22,y-8),"Ra 0,4")
            words((x+21,y-6,x+28,y),"АБ"[i])
        for (x,y),ang in zip(SCHEMES,r["angles_deg"]):
            line((x-20,y+13),(x+24,y+13),.24,"PDF_TEXTURE_AXES")
            line((x-20,y+13),(x-20,y-12),.24,"PDF_TEXTURE_AXES")
            words((x+24,y+10,x+31,y+16),"s")
            words((x-24,y-18,x-16,y-11.5),"z")
            line(*endpoints(x,y,ang),.34,"PDF_TRACE_DIRECTION")
            line(*endpoints(x,y,-ang),.34,"PDF_TRACE_DIRECTION")
            words((x+3,y-18,x+20,y-12),f"±{ang}°")
        words((241,103,412,120),"4. Поясок А: +30° и −30°; поясок Б: +60° и −60°. Отклонение каждого угла не более 3°.")
    return dict(pdf_sha256=sha256(Path(path).read_bytes()).hexdigest(),texture_bands=2,texture_measured=False)
