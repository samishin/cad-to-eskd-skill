"""Приёмка векторного следа и результирующего А–А по срезам B-Rep."""
from math import hypot
import fitz

U=72/25.4
EPS=.06
OX,OY,TOP=179,265,54


def audit(pdf,g):
    with fitz.open(pdf) as doc:
        page,=doc
        return features(page,g)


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
             and min(p[1],q[1])>=TOP-EPS]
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
