"""А3: эксцентриковая втулка и предел стенки под расточкой."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from math import dist,hypot
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz

from assembly_sheet import Sheet,U,publish_directory
from form1_layout import form1,verify_form1

X,Y,Z=114,221,61
NAME="Втулка эксцентриковая"
FIELDS=("outer","flange","length","shoulder","bore","counter","depth","offset")


def decimal(x):
    return f"{x:g}".replace(".",",")


def limit_data(g,r,*,live=False):
    if not live and ( (r["step_sha256"]!=g["step_sha256"] or r["designation"]!="СПУРВ.0022"
        or r["revision"]!="01" or r["source"]!="Авторское учебное задание")):
        raise ValueError("ECC_PAIR: STEP и учебное задание не связаны.")
    if live:
        from eccentric_bush_live_contract import validate
        validate(g,r)
    actual=dict(zip(FIELDS,map(lambda x:F(str(x)),g["size"])))
    if set(r["deviations"])!=set(actual):
        raise ValueError("ECC_TOLERANCE: не все рабочие размеры имеют отклонения.")
    def dev(q):
        if not isinstance(q,str) or not q.startswith(("±","+")):
            raise ValueError("ECC_TOLERANCE: неизвестная запись отклонения.")
        value=F(q[1:].replace(",","."))
        if value<=0:
            raise ValueError("ECC_TOLERANCE: неверное поле допуска.")
        return (-value if q[0]=="±" else F(0)),value
    limits={k:tuple(v+a for a in dev(r["deviations"][k])) for k,v in actual.items()}
    lower=(limits["outer"][0]-limits["counter"][1])/2-limits["offset"][1]
    if lower<=0:
        raise ValueError(f"ECC_BREAKOUT: при предельных размерах стенка {float(lower):.3f} мм.")
    if live and any(min(v)<=0 for v in limits.values()):raise ValueError("ECC_ORDER: неположительный предельный размер.")
    if (limits["length"][0]-limits["depth"][1]<=limits["shoulder"][1] or
        limits["counter"][0]<=limits["bore"][1] or limits["flange"][0]<=limits["outer"][1]):
        raise ValueError("ECC_ORDER: один из уступов исчезает при предельных размерах.")
    return [float((actual["outer"]-actual["counter"])/2-actual["offset"]),float(lower)]


def layout(g):
    od,fl,L,h,d,D,H,e=g["size"]
    bottom=Z+2*L
    bore=2*e
    # Для каждого размера храним положение и измеряемые точки в координатах листа.
    return {
        "outer":("h",X-od,X+od,38,Z),
        "flange":("h",X-fl,X+fl,149,bottom),
        "length":("v",Z,bottom,26,X-fl-1),
        "shoulder":("v",bottom-2*h,bottom,39,X-fl),
        "bore":("h",X+bore-d,X+bore+d,134,bottom),
        "counter":("h",X+bore-D,X+bore+D,20,Z),
        "depth":("v",Z,Z+2*H,192,X+bore+D),
        "offset":("h",X,X+bore,203,Y),
    }


def label(g,r,key):
    n=g["size"][FIELDS.index(key)]
    return ("⌀" if key in {"outer","flange","bore","counter"} else "")+decimal(n)+" "+r["deviations"][key]


def draw(path,g,r,*,wrong_section=False,wrong_ra=False):
    limit_data(g,r)
    s=Sheet(path,420,297)
    s.rect(20,5,415,292,.6)
    od,fl,L,h,d,D,H,e=g["size"]
    bottom=Z+2*L
    def axis(p,q):
        s.c.setDash([7*U,2*U,U,2*U]);s.line(p,q,.22);s.c.setDash()
    def circ(x,r):
        s.c.setLineWidth(.6*U);s.c.circle(*s.p(x,Y),r*U,stroke=1,fill=0)
    for x,radius in ((X,od),(X,fl),(X+2*e,d),(X+2*e,D)):
        circ(x,radius)
    axis((X-fl-4,Y),(X+fl+4,Y))
    for x in (X,X+2*e):
        axis((x,Y-fl-4),(x,Y+fl+4))
        axis((x,Z-4),(x,bottom+4))
    for x in (X-fl-9,X+fl+9):
        s.line((x-3,Y),(x+3,Y),.8)
        s.line((x,Y+8),(x,Y),.32);s.arrow(x,Y,0,-1)
        s.text(x,Y+16,"А",7.6)
    s.text(X,49,"А–А",7.6)
    for loop in g["section"]:
        polygon=[(X+2*x+(2 if wrong_section and x==e+D/2 else 0),Z+2*(L-z)) for x,z in loop]
        s.hatch(polygon,1,3)
        s.poly(polygon,.6)
    for k,(style,a,b,c,start) in layout(g).items():
        text=label(g,r,k)
        if style=="h":
            for x in (a,b):s.line((x,start),(x,c+(1.6 if c>start else -1.6)))
            s.line((a,c),(b,c))
            s.arrow(a,c,-1,0);s.arrow(b,c,1,0)
            s.text((a+b)/2,c-1.6,text,3.8 if k!="offset" else 3.4)
        else:
            for y in (a,b):s.line((start,y),(c+(1.6 if c>start else -1.6),y))
            s.line((c,a),(c,b));s.arrow(c,a,0,-1);s.arrow(c,b,0,1)
            cy=(a+b)/2 if k!="shoulder" else (a+b)/2+7
            s.c.saveState();s.c.translate(*s.p(c-1.65,cy));s.c.rotate(90)
            s.c.setFont("Drawing",3.7*U);s.c.drawCentredString(0,0,text);s.c.restoreState()

    # Отдельные местные значения; верхняя цилиндрическая ступень не получает Ra расточки насквозь.
    tx=X+2*e-d
    end=(tx+(d-D if wrong_ra else 0),Z+2*H+8)
    elbow=(tx+23,Z+2*H+9)
    s.line(end,elbow);s.line(elbow,(elbow[0]+30,elbow[1]))
    dx,dy=end[0]-elbow[0],end[1]-elbow[1]
    n=hypot(dx,dy);s.arrow(*end,dx/n,dy/n)
    ex,ey=elbow
    s.line((ex+4,ey-3),(ex+6,ey));s.line((ex+6,ey),(ex+10,ey-8))
    s.text(ex+12,ey-3,"Ra "+r["bore_ra"],3.6,False)

    notes=[
        (37,"Оси ступеней отверстия совпадают."),
        (48,"Смещение оси отверстия задано на виде сверху."),
        (59,"Глубина ступени от верхнего торца."),
        (198,"1. Сквозная расточка отмечена местным Ra."),
        (209,"2. Прочие поверхности: Ra "+r["general_ra"]+"."),
        (220,"3. Заусенцы удалить."),
        (231,"Учебный лист. Не для производства."),
    ]
    for y,t in notes:s.text(217 if y<100 else 233,y,t,3.8,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],scale="2:1",
          page_format="А3",revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,g,r):
    nominal,min_wall=limit_data(g,r)
    with fitz.open(path) as doc:
        page,=doc
        form=verify_form1(page,page_format="А3",designation=r["designation"],name=NAME,
                          material=r["material"],scale="2:1",revision=r["revision"])
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
        pixels=pix.samples_mv
        def inside(a,b,c,d,expected,code):
            found=[w for w in page.get_text("words") if a<(w[0]+w[2])/(2*U)<c and b<(w[1]+w[3])/(2*U)<d]
            if " ".join(w[4] for w in found)!=expected:
                raise ValueError(f"{code}: не найдено «{expected}».")
            for w in found:
                x0,y0,x1,y1=map(lambda z:round(2*z),w[:4])
                if not any(min(pixels[y*pix.stride+x0:y*pix.stride+x1],default=255)<145
                           for y in range(y0+1,y1-1)):
                    raise ValueError(f"{code}: не видно «{w[4]}».")
        def xy(p):
            return round(p.x/U,3),round(p.y/U,3)
        def edge(a,b):
            return tuple(sorted(tuple(round(q,3) for q in p) for p in (a,b)))
        wide=set();thin=set();circles=[];tips=[]
        for item in page.get_drawings():
            entries=item["items"]
            if item["type"]=="f" and len(entries)==3 and all(i[0]=="l" for i in entries):
                tips.append(xy(entries[0][1]))
            if item["type"]!="s":
                continue
            broad=item["width"]>.49*U
            if broad and len(entries)==4 and all(i[0]=="c" for i in entries):
                q=item["rect"]
                circles.append(((q.x0+q.x1)/(2*U),(q.y0+q.y1)/(2*U),q.width/(2*U)))
            lines=[(xy(a),xy(b)) for op,*part in entries if op=="l" for a,b in [part]]
            if lines and item["closePath"]:
                lines.append((lines[-1][1],lines[0][0]))
            for a,b in lines:
                if a!=b:
                    (wide if broad else thin).add(edge(a,b))
        od,fl,L,h,d,D,H,e=g["size"]
        expected={(X,Y,od),(X,Y,fl),(X+2*e,Y,d),(X+2*e,Y,D)}
        if len(circles)!=4 or not all(sum(dist(a,b)<.06 for b in circles)==1 for a in expected):
            raise ValueError("ECC_VIEW: эксцентриситет/диаметры не подтверждены на виде.")
        contours=set()
        for loop in g["section"]:
            p=[(X+2*x,Z+2*(L-z)) for x,z in loop]
            contours.update(edge(a,b) for a,b in zip(p,p[1:]+p[:1]))
        cut={item for item in wide if all(X-fl-.01<=x<=X+fl+.01 and Z-.01<=y<=Z+2*L+.01 for x,y in item)}
        if cut!=contours:
            raise ValueError("ECC_SECTION: контур разреза не совпадает с пересечением STEP.")
        inside(X-18,39,X+18,50,"А–А","ECC_TRACE")
        for x in (X-fl-9,X+fl+9):
            if edge((x-3,Y),(x+3,Y)) not in wide or (x,Y) not in tips:
                raise ValueError("ECC_TRACE: потерян указатель разреза.")
            inside(x-5,Y+7,x+5,Y+18,"А","ECC_TRACE")
        for k,(style,a,b,c,start) in layout(g).items():
            if style=="h":
                left,right=(a+b)/2-30,(a+b)/2+30
                inside(left,c-7,right,c-.6,label(g,r,k),"ECC_DIM")
                supports=[((x,start),(x,c+(1.6 if c>start else -1.6))) for x in (a,b)]
            else:
                cy=(a+b)/2 if k!="shoulder" else (a+b)/2+7
                inside(c-5,cy-14,c-.35,cy+14,label(g,r,k),"ECC_DIM")
                supports=[((start,y),(c+(1.6 if c>start else -1.6),y)) for y in (a,b)]
            if not all(edge(*v) in thin for v in supports):
                raise ValueError("ECC_DIM: отсутствуют привязанные выносные линии размера.")
        tx=X+2*e-d
        elbow=(tx+23,Z+2*H+9)
        inside(elbow[0]+11,elbow[1]-9,elbow[0]+32,elbow[1]-1,"Ra "+r["bore_ra"],"ECC_RA")
        if edge((tx,Z+2*H+8),elbow) not in thin or (tx,Z+2*H+8) not in tips:
            raise ValueError("ECC_RA: выноска не на цилиндре сквозной ступени.")
        for y,note in ((37,"Оси ступеней отверстия совпадают."),
                       (48,"Смещение оси отверстия задано на виде сверху."),
                       (59,"Глубина ступени от верхнего торца."),
                       (198,"1. Сквозная расточка отмечена местным Ra."),
                       (220,"3. Заусенцы удалить.")):
            inside(216 if y<100 else 232,y-7,414,y+2,note,"ECC_NOTE")
        inside(232,202,414,212,"2. Прочие поверхности: Ra "+r["general_ra"]+".","ECC_RA")
        inside(232,224,414,233,"Учебный лист. Не для производства.","ECC_STATUS")
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"form":form,"dimensions_checked":8,
            "minimum_wall_nominal_mm":nominal,"minimum_wall_limit_mm":min_wall,
            "section_edges":len(contours),"release_allowed":False}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("out",type=Path)
    p=cli.parse_args()
    g,r=(json.loads(f.read_text()) for f in (p.geometry,p.requirements))
    with TemporaryDirectory(dir=p.out.parent) as temp:
        t=Path(temp)/"payload";t.mkdir()
        pdf=t/"drawing.pdf"
        draw(pdf,g,r)
        report=audit(pdf,g,r)
        (t/"acceptance.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        publish_directory(t,p.out)
    print(json.dumps(report,ensure_ascii=False))
