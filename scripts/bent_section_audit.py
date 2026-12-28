"""Приёмка векторного следа и результирующего А–А по срезам B-Rep."""
from hashlib import sha256
from math import hypot

from form1_layout import verify_form1
import fitz

U=72/25.4
EPS=.06
OX,OY,TOP=179,265,54


def audit(pdf,g,req=None):
    with fitz.open(pdf) as doc:
        page,=doc
        evidence=features(page,g)
        if req is not None:
            evidence.update(training_requirements(page,g,req))
            evidence["pdf_sha256"]=sha256(pdf.read_bytes()).hexdigest()
        return evidence


def features(page,g):
    def xy(p):
        return p.x/U,p.y/U

    def close(a,b):
        return hypot(a[0]-b[0],a[1]-b[1])<EPS

    if not close((page.rect.width/U,page.rect.height/U),(594,420)):
        raise ValueError("PDF_BENT_FORMAT: ожидался А2.")
    lines=[]; triangles=[]; thin=[]; circles=[]
    for p in page.get_drawings():
        items=p["items"]
        if p["type"]=="s":
            dest=lines if (p["width"] or 0)>.49*U else thin
            if dest is lines and len(items)==4 and all(i[0]=="c" for i in items):
                l,t,r,b=(v/U for v in p["rect"])
                circles.append((((l+r)/2,(t+b)/2),(r-l,b-t)))
            for item in items:
                if item[0]=="l":
                    dest.append(tuple(map(xy,item[1:])))
                elif item[0]=="re":
                    box=item[1]
                    corners=list(map(xy,(box.tl,box.tr,box.br,box.bl)))
                    dest.extend(zip(corners,corners[1:]+corners[:1]))
            if p.get("closePath") and items and all(item[0]=="l" for item in items):
                end,start=map(xy,(items[-1][2],items[0][1]))
                if not close(end,start):
                    dest.append((end,start))
        if p["type"]=="f" and len(items)==3 and all(i[0]=="l" for i in items):
            triangles.append(tuple(xy(i[1]) for i in items))

    def has(a,b,segments=lines):
        return any((close(a,c) and close(b,d)) or (close(a,d) and close(b,c)) for c,d in segments)

    R,T=g["radius"],g["top"]
    def trace(t,rx,ry):
        return OX+t*rx, OY-t*ry

    expected_circles=[((OX,OY),R)]
    for (x,y),ports in zip(g["axes"],g["ports"]):
        expected_circles.extend(((OX+2*x,OY-2*y),r) for r,_,_ in ports)
    if len(circles)!=len(expected_circles) or not all(
        any(close(point,c) and close((4*r,4*r),diam) for c,diam in circles)
        for point,r in expected_circles
    ):
        raise ValueError("PDF_BENT_PLAN: окружности не совпали с видом STEP.")
    for j,((rx,ry),center) in enumerate(zip(g["branches"],g["axes"]),1):
        if abs(rx*center[1]-ry*center[0])>1e-8:
            raise ValueError("STEP_BENT_TRACE: ветвь не проходит через ось.")
        if not (has((OX,OY),trace(8,rx,ry)) and has(trace(2*R+3,rx,ry),trace(2*R+13,rx,ry))):
            raise ValueError(f"PDF_BENT_TRACE: ветвь {j} не совпадает с плоскостью через ось.")
        t=trace(2*R+6,rx,ry)
        nx,ny=(0,-1) if j==1 else (-ry,-rx)
        a,b=t[0]-2.7*nx,t[1]-2.7*ny
        targets=(t,(a-.55*ny,b+.55*nx),(a+.55*ny,b-.55*nx))
        if not any(all(any(close(v,w) for w in p) for v in targets) for p in triangles):
            raise ValueError(f"PDF_BENT_TRACE: неверна стрелка ветви {j}.")
        if not has((t[0]-9*nx,t[1]-9*ny),t,thin):
            raise ValueError(f"PDF_BENT_TRACE: нет привязки стрелки ветви {j}.")
    words=page.get_text("words")
    if sum(w[4]=="А" for w in words)!=2 or sum(w[4]=="А–А" for w in words)!=1:
        raise ValueError("PDF_BENT_LABEL: неполная маркировка разреза.")

    # Срезы измерены CAD по отдельности. Объединяем общие горизонтали у O
    # и не переносим временную кромку двух половин в результирующее изображение.
    def projection(station,z):
        return OX+2*station,TOP+2*(T-z)

    plotted=[tuple(sorted((p,q))) for p,q in lines if max(p[1],q[1])<=TOP+2*T+EPS
             and min(p[1],q[1])>=TOP-EPS and min(p[0],q[0])>=OX-2*R-EPS
             and max(p[0],q[0])<=OX+2*R+EPS]
    expected=set()
    for cut in g["cuts"]:
        for p,q in cut:
            if p[0]==q[0]==0:
                continue
            row=tuple(sorted((tuple(p),tuple(q))))
            expected.add(row)
    for z in (0,T):
        rows=[(a,b) for a,b in expected if a[1]==b[1]==z and (a[0]==0 or b[0]==0)]
        if len(rows)!=2:
            raise ValueError("STEP_BENT_SECTION: не подтверждено соединение половин на O.")
        a,*_,b=sorted(p for row in rows for p in row)
        expected.difference_update(rows)
        expected.add((a,b))
    projected=sorted((projection(*p),projection(*q)) for p,q in expected)
    if len(plotted)!=len(projected) or not all(has(p,q,plotted) for p,q in projected):
        raise ValueError("PDF_BENT_SECTION: контур не совпал с двумя совмещёнными срезами STEP.")
    return {"branches":2,"section_edges":len(projected),"release_allowed":False}

def training_requirements(page,g,req):
    if (req["step_sha256"]!=g["step_sha256"] or req["designation"]!="СПУРВ.0020"
        or req["revision"]!="01" or req["source"]!="Авторское учебное задание"):
        raise ValueError("PDF_BENT_REVISION: не совпали требования и STEP учебной ревизии.")
    form=verify_form1(page,page_format="А2",designation=req["designation"],name="Диск переходный",
                      material=req["material"],scale="2:1",revision=req["revision"])
    pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
    samples=pix.samples_mv
    words=page.get_text("words")

    def box(a,b,c,d,expected,code):
        found=[w for w in words if a<(w[0]+w[2])/(2*U)<c and b<(w[1]+w[3])/(2*U)<d]
        if " ".join(w[4] for w in found)!=expected:
            raise ValueError(f"{code}: ожидалось «{expected}».")
        for w in found:
            x0,y0,x1,y1=map(lambda z:round(2*z),w[:4])
            if not any(min(samples[y*pix.stride+x0:y*pix.stride+x1],default=255)<140
                       for y in range(y0+1,y1-1)):
                raise ValueError(f"{code}: «{w[4]}» скрыто.")

    t,r=g["top"],g["radius"]
    box(OX-45,17,OX+45,26.9,f"⌀{2*r:g} "+req["diameter_dev"],"PDF_BENT_DIM")
    box(20,TOP+5,27,TOP+2*t-5,f"{t:g} "+req["height_dev"],"PDF_BENT_DIM")
    (x1,y1),(x2,y2)=g["axes"]
    (p,), (q,v)=g["ports"]
    d=req["hole_devs"]
    cols=(344,357,390,423,464,507,546,580)
    rows=(
        ("№","X","Y","⌀ отв.","Глубина","⌀ ступени","Глубина ст."),
        ("1",f"−{-x1:g} {d[0]}",f"{y1:g}",f"{p[0]*2:g} {d[1]}","Сквозное","—","—"),
        ("2",f"{x2:g} {d[2]}",f"{y2:g} {d[3]}",f"{q[0]*2:g} {d[4]}",
         f"{t-q[1]:g} {d[5]}",f"{v[0]*2:g} {d[6]}",f"{t-v[1]:g} {d[7]}"),
    )
    for interval,row in zip(((150,163),(163,179),(179,195)),rows):
        for a,b,word in zip(cols,cols[1:],row):
            box(a,interval[0],b,interval[1],word,"PDF_BENT_TABLE")
    box(407,318,588,328,"2. Прочие поверхности: Ra "+req["general_ra"]+".","PDF_BENT_ROUGHNESS")
    box(407,341,588,352,"Учебный лист. Не для производства.","PDF_BENT_STATUS")
    for foot,limits in (
        ("За начало X, Y принят центр наружного диаметра.",(203,213)),
        ("Отверстие 1 задаёт направление −X; Y=0 по определению.",(214,223)),
        ("Глубины отсчитывать от верхней плоскости.",(224,233)),
        ("1. Дно глухого отверстия 2 плоское.",(307,317)),
        ("3. Заусенцы удалить.",(329,339)),
    ):
        box(343 if limits[0]<250 else 407,limits[0],588,limits[1],foot,"PDF_BENT_NOTE")
    xb=OX+2*hypot(x2,y2)
    box(xb+21,36,xb+42,44,"Ra "+req["bottom_ra"],"PDF_BENT_ROUGHNESS")
    target=(xb+3,TOP+2*(t-q[1]))
    elbow=(xb+10,45)
    def near(point,target):
        return hypot(point.x/U-target[0],point.y/U-target[1])<EPS
    paths=page.get_drawings()
    segments=[line for path in paths if path["type"]=="s" for line in path["items"] if line[0]=="l"]
    def segment(a,b):
        return any((near(p,a) and near(q,b)) or (near(q,a) and near(p,b)) for _,p,q in segments)

    if not segment(target,elbow):
        raise ValueError("PDF_BENT_ROUGHNESS: выноска Ra не касается дна.")
    # Проверяем привязку номера к окружности, а не только число в таблице.
    for i,((x,y),ports) in enumerate(zip(g["axes"],g["ports"]),1):
        cx,cy=OX+2*x,OY-2*y
        radius=max(p[0] for p in ports)
        tip=(cx+radius*1.414,cy+radius*1.414)
        if not (segment(tip,(cx+24,cy+31)) and segment((cx+24,cy+31),(cx+35,cy+31))):
            raise ValueError("PDF_BENT_PORT_LEADER: номера отверстий не привязаны к виду.")
        box(cx+24,cy+24,cx+35,cy+30,str(i),"PDF_BENT_PORT_LEADER")
    for x in (OX-2*r,OX+2*r):
        if not segment((x,TOP),(x,25)):
            raise ValueError("PDF_BENT_DIM: диаметр не привязан к двум образующим.")
    for y in (TOP,TOP+2*t):
        if not segment((OX-2*r,y),(25,y)):
            raise ValueError("PDF_BENT_DIM: высота не привязана к плоскостям.")
    return {"form":form,"working_size_fields":10,"roughness_checked":2}
