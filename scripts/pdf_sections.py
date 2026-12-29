"""Приёмка положения и направления прямой линии разреза в векторном PDF."""
from math import hypot

import fitz

from pdf_scale import EPS_MM, PT_PER_MM as U, bounds_mm


def one(rows, description):
    if len(rows)!=1:
        raise ValueError(f"PDF_SECTION: {description}: нужен единственный знак.")
    return rows[0]


def verify_trace(page, *, axis, marker_boxes, label_boxes, section_box,
                 direction, outline_limits, expected_station, designation="А"):
    """axis — вдоль линии разреза (0 для X, 1 для Y); station — поперёк неё."""
    def inside(p,box):
        return box[0]<p[0]<box[2] and box[1]<p[1]<box[3]

    def close(a,b):
        return hypot(a[0]-b[0],a[1]-b[1])<EPS_MM

    def mm(p):return p.x/U,p.y/U

    def text(box):
        return page.get_text(clip=fitz.Rect(*(v*U for v in box))).strip()

    if any(text(box)!=designation for box in label_boxes) or text(section_box)!=f"{designation}–{designation}":
        raise ValueError("PDF_SECTION: буквы на следе и заголовок разреза не связаны.")
    marks,lines,triangles=[],[],[]
    for p in page.get_drawings():
        items=p["items"]
        if p["type"]=="s" and len(items)==1 and items[0][0]=="l":
            _,a,b=items[0]
            ls=(mm(a),mm(b))
            lines.append(ls)
            if (p["width"] or 0)>.45*U and p["dashes"]=="[] 0" and abs(ls[0][1-axis]-ls[1][1-axis])<EPS_MM:
                marks.append(ls)
        elif p["type"]=="f" and len(items)==3 and all(i[0]=="l" for i in items):
            triangles.append(tuple(mm(i[1]) for i in items))
    stations, tips, offsets=[],[],[]
    for side,box in enumerate(marker_boxes):
        a,b=one([sorted((a,b),key=lambda p:p[axis]) for a,b in marks if inside(a,box) and inside(b,box)],
                "крайний штрих")
        if (side==0 and b[axis]>=outline_limits[0]-EPS_MM) or (side==1 and a[axis]<=outline_limits[1]+EPS_MM):
            raise ValueError("PDF_SECTION: крайний штрих пересекает внешний контур.")
        # Наконечник должен лежать на штрихе, а не только рядом с буквой.
        candidates=[]
        for tip,q,r in triangles:
            if not (a[axis]<tip[axis]<b[axis] and abs(a[1-axis]-tip[1-axis])<EPS_MM):
                continue
            mean=((q[0]+r[0])/2,(q[1]+r[1])/2)
            v=(tip[0]-mean[0],tip[1]-mean[1])
            length=hypot(*v)
            if length <= EPS_MM:
                continue
            candidates.append((tip,(v[0]/length,v[1]/length)))
        tip,actual=one(candidates,"стрелка направления у крайнего штриха")
        if not close(actual,direction):
            raise ValueError("PDF_SECTION: стрелка смотрит не в сторону данного разреза.")
        if not any((close(v,tip) and (u[1-axis]-tip[1-axis])*direction[1-axis]<-EPS_MM)
                   or (close(u,tip) and (v[1-axis]-tip[1-axis])*direction[1-axis]<-EPS_MM)
                   for u,v in lines):
            raise ValueError("PDF_SECTION: нет ножки стрелки направления.")
        offset=abs(tip[axis]-(a if side==0 else b)[axis])
        if not 2-EPS_MM<=offset<=3+EPS_MM:
            raise ValueError("PDF_SECTION: стрелка не на расстоянии 2–3 мм от наружного конца штриха.")
        stations.append(tip[1-axis])
        offsets.append(round(offset,4))
        tips.append([round(x,4) for x in tip])
    if max(abs(x-expected_station) for x in stations)>EPS_MM:
        raise ValueError(f"PDF_SECTION: след не проходит через заданные элементы; "
                         f"координата следа {stations[0]:.3f}/{stations[1]:.3f} мм "
                         f"вместо {expected_station:.3f} мм.")
    return {"designation":f"{designation}–{designation}","station_on_sheet_mm":round(stations[0],4),
            "arrow_tips_mm":tips,"arrow_offsets_mm":offsets}


def cup_trace(page,g):
    expected=[(142-2*g["p"],141),(142+2*g["p"],141),(142,141-2*g["p"]),(142,141+2*g["p"])]
    result=verify_trace(page,axis=1,marker_boxes=((110,37,181,49),(110,232,181,245)),
                        label_boxes=((118,32,134,46),(118,229,134,243)),section_box=(315,12,342,25),
                        direction=(1,0),outline_limits=(141-2*g["front"],141+2*g["front"]),
                        expected_station=142)
    centers=[]
    for p in page.get_drawings():
        if p["type"]!="s" or len(p["items"])!=4 or any(i[0]!="c" for i in p["items"]):
            continue
        x,y,X,Y=bounds_mm(p)
        if abs(X-x-4*g["h"])<EPS_MM and abs(Y-y-4*g["h"])<EPS_MM:
            centers.append(((x+X)/2,(y+Y)/2))
    for a,b in expected:
        one([(x,y) for x,y in centers if hypot(x-a,y-b)<EPS_MM],"ось крепёжного отверстия")
    station=result["station_on_sheet_mm"]
    hits=[(x,y) for x,y in expected if abs(x-station)<EPS_MM]
    if len(hits)!=2:
        raise ValueError("PDF_SECTION: след не пересекает две оси крепёжных отверстий.")
    # На торце А–А нужны четыре кромки двух сквозных полостей, а не
    # штриховка сплошного материала. Считаются только конечные линии контура.
    x=270+2*g["end"]
    nominal=[141+2*sign*(g["p"]+s*g["h"]) for sign in (-1,1) for s in (-1,1)]
    observed=[]
    for p in page.get_drawings():
        if p["type"]!="s" or (p["width"] or 0)<.5*U:
            continue
        for item in p["items"]:
            if item[0]=="l":
                _,a,b=item
                if max(abs(a.x/U-x),abs(b.x/U-x))<EPS_MM:
                    observed.extend([a.y/U,b.y/U])
    if not all(any(abs(y-v)<EPS_MM for v in observed) for y in nominal):
        raise ValueError("PDF_SECTION: кромки двух отверстий в разрезе не подтверждены.")
    # Смотрим внутрь двух полостей: их кромки могут сохраниться даже
    # если последующим слоем ошибочно закрасили проём.
    xf=270+2*g["fl"]
    for sign in (-1,1):
        cy=141+sign*2*g["p"]
        clip=fitz.Rect(*[v*U for v in (xf+3,cy-2,x-3,cy+2)])
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        if sum(v<150 for v in pix.samples_mv)>.035*pix.width*pix.height:
            raise ValueError("PDF_SECTION: полость сквозного отверстия перекрыта на разрезе.")
    return {**result,"features":["ось стакана","две оси крепёжных отверстий"],
            "through_hole_edges_checked":len(nominal),"openings_checked":2}


def pocket_trace(page,d,*,live_terminal=False):
    y=59+d["width"]-d["offset_y"]-d["pocket_width"]/2
    mark=((51.4,y-1,59.8,y+1),(61+d["length"]+1.2,y-1,61+d["length"]+9.6,y+1)) if live_terminal else ((49,70,59,149),(215,70,222,149))
    labels=((49,y+12,59,y+25),(61+d["length"]+2,y+12,61+d["length"]+12,y+25)) if live_terminal else ((50,80,58,160),(215,80,221,160))
    return {**verify_trace(page,axis=0,marker_boxes=mark,
                           label_boxes=labels, section_box=(121,187,151,198),
                           direction=(0,-1), outline_limits=(61,61+d["length"]),expected_station=y),
            "features":["середина глухого кармана"]}
