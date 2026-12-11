"""Однолистовой учебный профиль двух круговых массивов с независимым лучом."""
import argparse
from hashlib import sha256
import json
from math import dist, hypot
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz

from assembly_sheet import Sheet,U,publish_directory
from form1_layout import form1,verify_form1
from polar_pattern import check_group

X,Y,Z=181,262,64
NAME="Фланец индексируемый"
COLS=(343,357,382,422,463,509,546,580)
ROWS=(147,160,175,190)


def requirement_rows(g,r):
    a,b=r["groups"]
    return [
        ("№","Кол.","⌀ отв.","⌀ центров","Угол от O–У","Шаг","Глубина"),
        ("1",str(a["count"]),f"⌀{a['diameter']:g} {a['dev']}",
         f"⌀{2*a['radius']:g} {a['pitch_dev']}",f"+{a['angle']:g}° {r['angle_dev']}",
         f"{360/a['count']:g}°*","Сквоз."),
        ("2",str(b["count"]),f"⌀{b['diameter']:g} {b['dev']}",
         f"⌀{2*b['radius']:g} {b['pitch_dev']}",f"−{abs(b['angle']):g}° {r['angle_dev']}",
         f"{360/b['count']:g}°*","Сквоз."),
    ]


def nominal_check(g,r):
    if (r["step_sha256"]!=g["step_sha256"] or r["designation"]!="СПУРВ.0021"
        or r["revision"]!="01" or r["normal_sign"]!=1):
        raise ValueError("POLAR_PAIR: другой STEP, вид или ревизия.")
    if [g[k] for k in ("diameter","height","central","pin_diameter")]!=[140,18,30,5] or g["pin"]!=[22,0]:
        raise ValueError("POLAR_PART: не совпали габариты, расточка или установочное отверстие.")
    phases=[]
    for role,req,d in zip(("outer","inner"),r["groups"],(8,6)):
        if req["diameter"]!=d:
            raise ValueError("POLAR_PART: не совпал диаметр отверстия.")
        phases.append(check_group(g[role],center=g["center"],pin=g["pin"],normal_sign=r["normal_sign"],
                                  count=req["count"],radius=req["radius"],angle=req["angle"]))
    if len(phases)!=2:
        raise ValueError("POLAR_PART: требуется две группы.")
    return [p-360/q["count"] if q["angle"]<0 else p for p,q in zip(phases,r["groups"])]


def draw(path,g,r,*,wrong_group=False,wrong_cut=False,omit_tolerance=False,wrong_ra=False):
    nominal_check(g,r)
    s=Sheet(path,594,420)
    s.rect(20,5,589,415,.6)
    def proj(p):
        return X+2*p[0],Y-2*p[1]
    def circle(p,rad):
        s.c.setLineWidth(.6*U);s.c.circle(*s.p(*proj(p)),2*rad*U,stroke=1,fill=0)
    def axis(p,q):
        s.c.setDash([7*U,2*U,U,2*U]);s.line(p,q,.22);s.c.setDash()
    def leader(tip,bend,end,label):
        s.line(tip,bend);s.line(bend,end)
        dx,dy=tip[0]-bend[0],tip[1]-bend[1]
        h=hypot(dx,dy)
        s.arrow(*tip,dx/h,dy/h)
        s.text((bend[0]+end[0])/2,bend[1]-2,label,4.2)

    circle(g["center"],70);circle(g["center"],15);circle(g["pin"],2.5)
    for role,rad in (("inner",3),("outer",4)):
        s.c.setLineWidth(.22*U)
        s.c.setDash([7*U,2*U,U,2*U])
        s.c.circle(*s.p(X,Y),(64 if role=="inner" else 100)*U,stroke=1,fill=0)
        s.c.setDash()
        for p in g[role]:
            circle(p,rad)
    axis((X-145,Y),(X+145,Y));axis((X,Y-145),(X,Y+145))
    for role,rad,label,dy in (("outer",4,"1",26),("inner",3,"2",-30)):
        p=max(g[role],key=lambda q:q[0])
        x,y=proj(p)
        s.line((X,Y),(x,y),.22)
        other=("inner" if role=="outer" else "outer")
        tx,ty=proj(max(g[other],key=lambda q:q[0])) if wrong_group else (x,y)
        tip=(tx+rad*1.414,ty+(1 if dy<0 else -1)*rad*1.414)
        leader(tip,(x+18,y-dy),(x+31,y-dy),label)
    s.text(X-8,Y-4,"O",4.1)
    x,y=proj(g["pin"])
    leader((x+5,y),(x+26,y+10),(x+39,y+10),"У")
    for x in (X-151,X+151):
        s.line((x-3,Y),(x+3,Y),.8)
        s.line((x,Y+9),(x,Y),.34);s.arrow(x,Y,0,-1)
        s.text(x,Y+15,"А",4.2)
    s.text(X+20,389,"Вид сверху",4.1,False)
    s.text(X,43,"А–А",5)
    t=g["height"]
    base=Z+2*t
    for lo,hi in ((-70,-15),(15,19.5 if not wrong_cut else 18.5),(24.5,70)):
        polygon=[(X+lo*2,Z),(X+hi*2,Z),(X+hi*2,base),(X+lo*2,base)]
        s.hatch(polygon,1,4);s.poly(polygon,.6)
    for x in (X,X+44):
        axis((x,Z-4),(x,base+4))
    for x in (X-140,X+140):
        s.line((x,Z),(x,18));s.arrow(x,20,-1 if x<X else 1,0)
    s.line((X-140,20),(X+140,20))
    s.text(X,17.7,"⌀140 "+r["outer_dev"],4.5)
    for y in (Z,base):
        s.line((X-140,y),(26,y))
    s.line((28,Z),(28,base));s.arrow(28,Z,0,-1);s.arrow(28,base,0,1)
    s.c.saveState();s.c.translate(*s.p(26.5,(Z+base)/2));s.c.rotate(90)
    s.c.setFont("Drawing",4.0*U);s.c.drawCentredString(0,0,"18 "+r["height_dev"]);s.c.restoreState()

    for x in (X-30,X+30):
        s.line((x,base),(x,116));s.arrow(x,113,-1 if x<X else 1,0)
    s.line((X-30,113),(X+30,113))
    s.text(X,110.5,"⌀30 "+r["central_dev"],4)
    # Выноска находится в расточке, а наконечник на цилиндрической стенке.
    tx=X+30 if not wrong_ra else X+39
    corner=(X+12,48)
    s.line((tx,Z+12),corner);s.line(corner,(X+76,48))
    dx,dy=tx-corner[0],Z+12-corner[1]
    h=hypot(dx,dy);s.arrow(tx,Z+12,dx/h,dy/h)
    s.line((X+45,45),(X+47,48));s.line((X+47,48),(X+51,40))
    s.text(X+53,45,"Ra "+r["local_ra"],3.8,False)

    s.text(461,130,"Круговые массивы сквозных отверстий",4.7)
    for y in ROWS:
        s.line((COLS[0],y),(COLS[-1],y),.28)
    for x in COLS:
        s.line((x,ROWS[0]),(x,ROWS[-1]),.28)
    rows=requirement_rows(g,r)
    if omit_tolerance:
        rows[1]=(*rows[1][:4],"+12°",*rows[1][5:])
    for row,y in zip(rows,(156,170,185)):
        for i,label in enumerate(row):
            s.text((COLS[i]+COLS[i+1])/2,y,label,3.8)

    notes=[
        (207,"У: ⌀5 "+r["pin_dev"]+", сквозное; O–У = 22 "+r["pin_radius_dev"]+"."),
        (218,"O — ось расточки. У задаёт направление отсчёта."),
        (229,"Углы: «+» против часовой стрелки на виде сверху."),
        (240,"Допуск угла относится к каждому отверстию от его номинала."),
        (249,"* Размеры для справок."),
        (275,"1. Прочие поверхности: Ra "+r["general_ra"]+"."),
        (286,"2. Заусенцы удалить."),
        (305,"Учебный лист. Не для производства."),
    ]
    s.text(343,263,"Технические требования",4.5,False)
    for y,label in notes:
        s.text(343,y,label,4.0,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],scale="2:1",
          page_format="А2",revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,g,r):
    phases=nominal_check(g,r)
    with fitz.open(path) as doc:
        page,=doc
        form=verify_form1(page,page_format="А2",designation=r["designation"],name=NAME,
                          material=r["material"],scale="2:1",revision=r["revision"])
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
        samples=pix.samples_mv
        def cells(a,b,c,d,expected,code):
            area=fitz.Rect(a*U,b*U,c*U,d*U)
            words=[w for w in page.get_text("words") if area.contains(fitz.Point((w[0]+w[2])/2,(w[1]+w[3])/2))]
            if " ".join(w[4] for w in words)!=expected:
                raise ValueError(f"{code}: не подтверждено «{expected}».")
            for w in words:
                x0,y0,x1,y1=map(lambda z:round(2*z),w[:4])
                if not any(min(samples[y*pix.stride+x0:y*pix.stride+x1],default=255)<145
                           for y in range(y0+1,y1-1)):
                    raise ValueError(f"{code}: скрыто «{w[4]}».")
        for (u,v),row in zip(zip(ROWS,ROWS[1:]),requirement_rows(g,r)):
            for (a,b),label in zip(zip(COLS,COLS[1:]),row):
                cells(a,u,b,v,label,"POLAR_PDF_TABLE")
        for y,label in (
            (207,"У: ⌀5 "+r["pin_dev"]+", сквозное; O–У = 22 "+r["pin_radius_dev"]+"."),
            (218,"O — ось расточки. У задаёт направление отсчёта."),
            (229,"Углы: «+» против часовой стрелки на виде сверху."),
            (240,"Допуск угла относится к каждому отверстию от его номинала."),
            (249,"* Размеры для справок."),
            (275,"1. Прочие поверхности: Ra "+r["general_ra"]+"."),
            (286,"2. Заусенцы удалить."),
            (305,"Учебный лист. Не для производства."),
        ):
            cells(342,y-6,583,y+2,label,"POLAR_PDF_REQUIREMENTS")
        cells(110,9,230,20,"⌀140 "+r["outer_dev"],"POLAR_PDF_DIM")
        cells(23,69,29,95,"18 "+r["height_dev"],"POLAR_PDF_DIM")
        cells(142,104,208,112,"⌀30 "+r["central_dev"],"POLAR_PDF_DIM")
        cells(X+52,38,X+78,47,"Ra "+r["local_ra"],"POLAR_PDF_RA")
        paths=page.get_drawings()
        def point(q):
            return q.x/U,q.y/U
        def normal(a,b):
            return tuple(sorted((tuple(round(x,3) for x in a),tuple(round(x,3) for x in b))))
        circles=[]; dashed=[]; segments=set(); arrows=[]; thin=set()
        for d in paths:
            items=d["items"]
            if d["type"]=="f" and len(items)==3 and all(i[0]=="l" for i in items):
                arrows.append(point(items[0][1]))
            if d["type"]!="s":
                continue
            thick=(d["width"] or 0)>.49*U
            if len(items)==4 and all(i[0]=="c" for i in items):
                rect=d["rect"]
                row=((rect.x0+rect.x1)/(2*U),(rect.y0+rect.y1)/(2*U),rect.width/(4*U))
                (circles if thick else dashed).append(row)
            path_segments=[tuple(map(point,i[1:])) for i in items if i[0]=="l"]
            for i in items:
                if i[0]=="re":
                    q=i[1];p=list(map(point,(q.tl,q.tr,q.br,q.bl)))
                    path_segments.extend(zip(p,p[1:]+p[:1]))
            if d["closePath"] and path_segments:
                path_segments.append((path_segments[-1][1],path_segments[0][0]))
            for a,b in path_segments:
                if dist(a,b)>1e-5:
                    (segments if thick else thin).add(normal(a,b))
        nominal=[(X+2*x,Y-2*y,rad) for rad,pts in ((70,[g["center"]]),(15,[g["center"]]),
                  (2.5,[g["pin"]]),(4,g["outer"]),(3,g["inner"])) for x,y in pts]
        if len(circles)!=len(nominal) or any(sum(dist(a,b)<.06 for b in circles)!=1 for a in nominal):
            raise ValueError("POLAR_PDF_VIEW: окружности не совпали с STEP.")
        if len(dashed)!=2 or not all(any(dist((X,Y,a),b)<.06 for b in dashed) for a in (32,50)):
            raise ValueError("POLAR_PDF_PCD: не подтверждены обе окружности центров.")
        for role,rad,label,dy in (("outer",4,"1",26),("inner",3,"2",-30)):
            px,py=max(g[role],key=lambda q:q[0])
            x,y=X+2*px,Y-2*py
            tip=(x+rad*1.414,y+(1 if dy<0 else -1)*rad*1.414)
            if (normal((X,Y),(x,y)) not in thin or normal(tip,(x+18,y-dy)) not in thin
                or not any(dist(tip,a)<.06 for a in arrows)):
                raise ValueError("POLAR_PDF_LEADER: неверная привязка группы.")
            cells(x+18,y-dy-8,x+31,y-dy-1,label,"POLAR_PDF_LEADER")
        for x in (X-151,X+151):
            if (normal((x-3,Y),(x+3,Y)) not in segments or
                not any(dist(a,(x,Y))<.06 for a in arrows)):
                raise ValueError("POLAR_PDF_TRACE: разрез не привязан к линии через У.")
            cells(x-3,Y+9,x+3,Y+17,"А","POLAR_PDF_TRACE")
        cells(X-15,37,X+15,45,"А–А","POLAR_PDF_TRACE")
        if normal((X+49,Y),(X+70,Y+10)) not in thin:
            raise ValueError("POLAR_PDF_LEADER: установочное отверстие не связано с У.")
        cells(X+70,Y+3,X+83,Y+10,"У","POLAR_PDF_LEADER")
        if normal((X+30,Z+12),(X+12,48)) not in thin:
            raise ValueError("POLAR_PDF_RA: Ra не привязана к стенке расточки.")
        expected={normal((X+2*a[0],Z+2*(g["height"]-a[1])),
                         (X+2*b[0],Z+2*(g["height"]-b[1]))) for a,b in g["cut"]}
        observed={e for e in segments if all(X-140-.01<=x<=X+140+.01 and Z-.01<=y<=Z+2*g["height"]+.01 for x,y in e)}
        if observed!=expected:
            raise ValueError("POLAR_PDF_CUT: вид сверху и разрез не совпали с STEP.")
        for a,b in (((X-140,Z),(X-140,18)),((X+140,Z),(X+140,18)),
                    ((X-30,Z+36),(X-30,116)),((X+30,Z+36),(X+30,116)),
                    ((X-140,Z),(26,Z)),((X-140,Z+36),(26,Z+36))):
            if normal(a,b) not in thin:
                raise ValueError("POLAR_PDF_DIM: разорвана геометрическая привязка.")
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"form":form,"phase_deg":phases,
            "pattern_centers_checked":10,"section_edges":12,"toleranced_fields":11,
            "roughness_checked":2,"release_allowed":False}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("out",type=Path)
    args=cli.parse_args()
    if args.out.exists() or args.out.is_symlink():
        cli.error("Не перезаписываю каталог.")
    g,r=(json.loads(p.read_text()) for p in (args.geometry,args.requirements))
    with TemporaryDirectory(dir=args.out.parent) as temp:
        t=Path(temp)/"payload";t.mkdir()
        pdf=t/"drawing.pdf"
        draw(pdf,g,r)
        report=audit(pdf,g,r)
        (t/"acceptance.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        publish_directory(t,args.out)
    print(json.dumps(report,ensure_ascii=False))
