"""А2 прямобочного шлицевого вала: полный профиль не равен длине со сбегом."""

from decimal import Decimal
from hashlib import sha256
from math import hypot
from pathlib import Path

import fitz

from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1

NAME="Вал шлицевой"
X,Y=57,128
CX,CY=133,264
TARGET=(294,168)


def design(g,r):
    if (r.get("step_sha256")!=g["step_sha256"] or r.get("designation")!="СПУРВ.0026" or
            r.get("source")!="Авторское учебное задание" or r.get("revision")!="01"):
        raise ValueError("SPLINE_PAIR: неподтверждённая привязка модели или ревизии.")
    if (r["centering"]!="d" or r["fields"]!=["f7","a11","f9"] or r["std"]!="ГОСТ 1139-80"):
        raise ValueError("SPLINE_FIT: не подтверждено назначение полей вала и центрирования.")
    if (g["axial"]!=[0,16,166,174,196,212] or g["diameters"]!=[30,36,40,35,28]
            or g["teeth"]!=8 or g["width"]!=7 or g["flank_faces"]!=16):
        raise ValueError("SPLINE_SHAPE: геометрия учебного профиля не подтверждена.")
    if (set(r["deviations"])!={"16","150","8","196","212","d30","d35","d28"}
            or any(Decimal(t.replace(",","."))<=0 for t in r["deviations"].values())
            or r["flank_parallel_mm_per_100"]!="0,05"):
        raise ValueError("SPLINE_LIMIT: не подтверждены пределы рабочих размеров.")
    f7,a11,f9=r["fields"]
    return f'{r["centering"]}–{g["teeth"]}×36 {f7}×40 {a11}×7 {f9} {r["std"]}'


def x(z):
    return X+2*z


def outline(g):
    _,start,full,run,shoulder,end=g["axial"]
    l,d,D,t,r=g["diameters"]
    steps=[(0,l),(start,l),(start,D),(full,D),(run,d),(run,t),(shoulder,t),(shoulder,r),(end,r)]
    return [(x(z),Y-y) for z,y in steps]+[(x(z),Y+y) for z,y in reversed(steps)]


def section(g):
    return [[(CX+2*a,CY-2*b) for a,b in e] for e in g["edges"]]


def zmarker(s,z,y,letter):
    xx=x(z)
    s.line((xx,y-3),(xx,y+3),.80)
    s.line((xx-9,y),(xx,y))
    s.arrow(xx,y,1,0)
    s.text(xx-12,y+1.5,letter,4.2)


def axis(s,p,q):
    s.c.setDash([7*U,2*U,U,2*U])
    s.line(p,q,.21)
    s.c.setDash()


def num(r,key):
    return ("⌀" if key.startswith("d") else "")+key.lstrip("d")+" ±"+r["deviations"][key]


def dims(r):
    return {
        "212":(0,212,27,30,28),
        "196":(0,196,40,30,35),
        "16":(0,16,55,30,40),
        "150":(16,166,71,40,40),
        "8":(166,174,71,40,36),
    }


def hdim(s,aa,bb,y,r1,r2,label):
    a,b=x(aa),x(bb)
    s.line((a,Y-r1),(a,y-1.6))
    s.line((b,Y-r2),(b,y-1.6))
    s.line((a,y),(b,y))
    s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
    s.text((a+b)/2,y-1.6,label,3.55)


def vdim(s,k,xx,witness,label):
    a,b=Y-k,Y+k
    s.line((witness,a),(xx,a))
    s.line((witness,b),(xx,b))
    s.line((xx,a),(xx,b))
    s.arrow(xx,a,0,-1);s.arrow(xx,b,0,1)
    s.c.saveState();s.c.translate(*s.p(xx-1.6,Y));s.c.rotate(90)
    s.c.setFont("Drawing",3.55*U);s.c.drawCentredString(0,0,label);s.c.restoreState()


def technical(r):
    return [
        "1. Впадины шлицев: Ra "+r["root_ra"]+"; боковые стороны шлицев: Ra "+r["flank_ra"]+".",
        "2. Шейки ⌀30, ⌀35, ⌀28: Ra "+r["journals_ra"]+". Неуказанная шероховатость: Ra "+r["general_ra"]+".",
        "3. Допуск параллельности боковых сторон относительно оси ⌀36 f7:",
        "    "+r["flank_parallel_mm_per_100"]+" мм на длине 100 мм.",
        "4. Сбег: коническая огибающая от ⌀40 к ⌀36 между границами сбега.",
        "5. Заусенцы удалить.",
    ]


def draw(path,g,r,mode=""):
    designation=design(g,r)
    s=Sheet(path,594,420)
    s.c.setTitle(r["designation"]+" "+NAME)
    s.rect(20,5,589,415,.60)
    p=outline(g)
    s.poly(p,.60)
    axis(s,(X-7,Y),(429,Y))
    axis(s,(443,Y),(x(212)+7,Y))
    for k in (-1,1):
        s.line((x(16),Y+k*36),(x(174),Y+k*36))
    marker=x(161) if mode=="wrong_boundary" else x(166)
    if mode!="no_boundary":
        s.line((marker,Y-40),(marker,Y+40),.61 if mode=="thick_boundary" else .23)
    for k,a in dims(r).items():
        if mode=="wrong_anchor" and k=="150":a=(16,174,*a[2:])
        hdim(s,*a,num(r,k))
    for key,diam,xx,src in (("d30",30,34,X),("d35",35,438,x(184)),("d28",28,509,x(212))):
        vdim(s,diam,xx,src,num(r,key))
    for yp in (Y-45,Y+45):
        zmarker(s,80,yp,"А")
    # Полка обозначения у наружного контура шлицев, выше техтребований.
    s.line(TARGET,(312,187))
    if mode=="wrong_centering":designation="D"+designation[1:]
    if mode=="wrong_fields":designation=designation.replace("7 f9","7 H9")
    s.line((312,187),(446,187))
    s.text(314,185.1,designation,4.2,False)
    sec=section(g)
    poly=[p for edge in sec for p in edge[:-1]]
    s.hatch(poly,1,3)
    for e in sec:
        root=all(abs(hypot(a-CX,b-CY)-36)<.00001 for a,b in e)
        for a,b in zip(e,e[1:]):
            if not (mode=="lost_profile" and e==sec[0]):s.line(a,b,.23 if root else .60)
    axis(s,(CX-46,CY),(CX+46,CY))
    axis(s,(CX,CY-46),(CX,CY+46))
    s.text(CX,CY-53,"А–А",4.8)
    s.text(217,222,"Технические требования",4.2,False)
    for i,t in enumerate(technical(r)):
        s.text(217,236+9*i,t,3.65,False)
    s.text(217,313,"Учебный лист. Не для производства.",3.8,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],
          page_format="А2",scale="2:1",revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,g,r):
    expected=design(g,r)
    with fitz.open(path) as doc:
        page,=doc
        verify_form1(page,page_format="А2",designation=r["designation"],name=NAME,
                     material=r["material"],scale="2:1",revision=r["revision"])
        pix=page.get_pixmap(matrix=fitz.Matrix(2.5,2.5),colorspace=fitz.csGRAY)
        def ink(x,y,rad=1):
            a,b=round(x*U*2.5),round(y*U*2.5)
            return any(pix.pixel(i,j)[0]<150 for i in range(a-rad,a+rad+1)
                       for j in range(b-rad,b+rad+1))
        lines=[(tuple((p.x/U,p.y/U) for p in a[1:]),(obj.get("width") or 0)/U)
               for obj in page.get_drawings() for a in obj["items"] if a[0]=="l"]
        def segment(p,q,width=None):
            def same(a,b):return hypot(a[0]-b[0],a[1]-b[1])<.045
            return any((width is None or abs(w-width)<.03) and
                       ((same(a,p) and same(b,q)) or (same(a,q) and same(b,p))) for (a,b),w in lines)
        if not segment((x(166),Y-40),(x(166),Y+40),.23) or not ink(x(166),Y+20):
            raise ValueError("SPLINE_PDF_BOUNDARY: не подтверждена тонкая граница сбега.")
        for k,(a,b,y,sy1,sy2) in dims(r).items():
            if (not segment((x(a),y),(x(b),y),.24)
                    or not segment((x(a),Y-sy1),(x(a),y-1.6),.24)
                    or not segment((x(b),Y-sy2),(x(b),y-1.6),.24)):
                raise ValueError("SPLINE_PDF_ANCHOR: размер привязан не к своей плоскости.")
        zone=fitz.Rect(*(v*U for v in (312,178,446,187)))
        if expected not in page.get_text(clip=zone) or not segment(TARGET,(312,187),.24):
            raise ValueError("SPLINE_PDF_FIT: потерян вид центрирования, поле или ссылка.")
        if not any(ink(i,184) for i in range(315,332)):
            raise ValueError("SPLINE_PDF_FIT: обозначение закрыто на листе.")
        p=outline(g)
        if not all(segment(a,b,.60) for a,b in zip(p,p[1:]+p[:1])):
            raise ValueError("SPLINE_PDF_OUTLINE: основной контур неверен.")
        n=0
        for e in section(g):
            root=all(abs(hypot(a-CX,b-CY)-36)<.00001 for a,b in e)
            for a,b in zip(e,e[1:]):
                if not segment(a,b,.23 if root else .60):
                    raise ValueError("SPLINE_PDF_SECTION: утрачен зуб или впадина.")
                n+=1
        text=page.get_text()
        if any(num(r,k) not in text for k in r["deviations"]) or any(t.strip() not in text for t in technical(r)):
            raise ValueError("SPLINE_PDF_DATA: утрачен размер, шероховатость или контроль на 100 мм.")
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"teeth":8,
            "projected_edges":n,"full_mm":150,"runout_mm":8,"centering":"d","release_allowed":False}
