"""Независимые признаки одного А2: две плоскости, окончания и таблица."""
from math import hypot
import fitz

from port_envelope import counterbore_separation, ligaments, limits_mm, nominal_mm

U=72/25.4
EPS=.06
GRID=(330,345,374,403,444,493,538,586)


def features(page,g,req):
    def point(p):return p.x/U,p.y/U

    def close(a,b):return hypot(a[0]-b[0],a[1]-b[1])<EPS

    paths=page.get_drawings()
    thick=[]; circles=[]; triangles=[]; thin=[]
    for p in paths:
        items=p["items"]
        if p["type"]=="s" and (p["width"] or 0)>.48*U:
            thick.extend((point(a),point(b)) for _,a,b in (i for i in items if i[0]=="l"))
            if len(items)==4 and all(i[0]=="c" for i in items):
                l,t,r,d=(v/U for v in p["rect"])
                circles.append(((l+r)/2,(t+d)/2,r-l,d-t))
        if p["type"]=="s" and (p["width"] or 0)<=.48*U:
            thin.extend((point(a),point(b)) for _,a,b in (i for i in items if i[0]=="l"))
        if p["type"]=="f" and len(items)==3 and all(i[0]=="l" for i in items):
            triangles.append(tuple(point(i[1]) for i in items))

    def has(lines,a,b):
        return any((close(a,p) and close(b,q)) or (close(a,q) and close(b,p)) for p,q in lines)

    def arrow(t,d):
        x,y=t; dx,dy=d
        a,b=x-2.7*dx,y-2.7*dy
        return any(close(t,p) and all(any(close(v,w) for w in (q,r)) for v in (
            (a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx))) for p,q,r in triangles)

    words=page.get_text("words")

    def in_box(box):
        x0,y0,x1,y1=box
        return [w for w in words if x0<(w[0]+w[2])/2/U<x1 and y0<(w[1]+w[3])/2/U<y1]

    def read(box):
        return [w[4] for w in in_box(box)]

    def text(box,value):
        if read(box)!=value.split():
            raise ValueError(f"PDF_STEPPED_TEXT: ожидалось «{value}» в {box}.")

    def gray_ratio(box):
        clip=fitz.Rect(*(v*U for v in box))
        sample=page.get_pixmap(matrix=fitz.Matrix(2,2),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        return sum(v<150 for v in sample.samples_mv)/(sample.width*sample.height)

    def visible_table_text(box, expected=None, *, label):
        observed=in_box(box)
        if expected is not None and [w[4] for w in observed]!=expected.split():
            raise ValueError(f"PDF_STEPPED_TABLE: {label}: ожидалось «{expected}» в своей ячейке или зоне.")
        if any(gray_ratio(tuple(v/U for v in w[:4]))<.025 for w in observed):
            raise ValueError(f"PDF_STEPPED_TABLE: {label}: значение скрыто.")

    def field(tokens,suffix,prefix=""):
        if len(tokens)!=2 or tokens[1]!=suffix or not tokens[0].startswith(prefix):
            raise ValueError(f"PDF_STEPPED_TABLE: неверное поле или потеряно отклонение: {tokens!r}.")
        return nominal_mm(tokens[0].removeprefix(prefix))

    L,W,T=g["size_mm"]
    size_limits=[]
    for lim,dev,nom in zip(((171,317,211,324),(37,224,43,251),(44,69,51,96)),
                           req["size_deviations"],(L,W,T)):
        candidates=read(lim)
        val=list(v for v in candidates if v!=dev)
        if candidates.count(dev)!=1 or len(val)!=1 or float(nominal_mm(val[0]))!=nom:
            raise ValueError(f"PDF_STEPPED_SIZE: не подтверждён размер {nom:g} с отклонением.")
        size_limits.append(limits_mm(nominal_mm(val[0]),dev))
    if not all(has(thin,p,q) for p,q in (
        ((75,324),(75+2*L,324)),((44,309-2*W),(44,309)),((52,47),(52,47+2*T)))):
        raise ValueError("PDF_STEPPED_SIZE: размерная линия не совпала с номиналом STEP.")
    text((175,16,207,30),"А–А")
    # Схема чтения зафиксирована независимо от генератора и чисел в строках.
    headers=("№","X","Y","⌀ отв.","Глубина отв.","⌀ ступени","Глубина ступ.")
    for j,(a,b,header) in enumerate(zip(GRID,GRID[1:],headers),1):
        visible_table_text((a+1,77,b-1,88),header,label=f"заголовок столбца {j}")
    visible_table_text((428,126,488,134),"Глубины от верхней плоскости",label="отсчёт глубин")
    text((305,96,330,104),"Ra "+req["blind_bottom_ra"])
    text((407,322,588,328),"2. Прочие обработанные поверхности: Ra "+req["general_machined_ra"]+".")
    envelope=[]
    counters=[]
    for i,(p,t) in enumerate(zip(g["ports"],req["ports"])):
        y=97 if i==0 else 113
        row=[read((a+1,y-4,b-1,y+4)) for a,b in zip(GRID,GRID[1:])]
        visible_table_text((GRID[0]+1,y-4,GRID[-1]-1,y+4),label=f"строка {i+1}")
        if row[0]!=[str(i+1)]:
            raise ValueError("PDF_STEPPED_TABLE: неверный номер отверстия.")
        values={"x":field(row[1],req["xy_deviation"]),"y":field(row[2],req["xy_deviation"]),
                "bore":field(row[3],t["bore_deviation"],"⌀"),
                "counter":field(row[5],t["counter_deviation"],"⌀"),
                "counter_depth":field(row[6],t["counter_depth_deviation"])}
        if p["termination"]=="through":
            if row[4]!=["сквозное"]:
                raise ValueError("PDF_STEPPED_TABLE: сквозное отверстие получило глубину.")
        else:
            values["depth"]=field(row[4],t["depth_deviation"])
        if any(float(value)!=p[key] for key,value in values.items()):
            raise ValueError("PDF_STEPPED_TABLE: геометрия строки отличается от STEP.")
        xy=tuple(limits_mm(values[name],row[j][1]) for name,j in (("x",1),("y",2)))
        counter=limits_mm(values["counter"],row[5][1])
        counters.append((xy,counter))
        margins=ligaments(size_limits,xy,counter,
            limits_mm(values["counter_depth"],row[6][1]),
            limits_mm(values["depth"],row[4][1]) if "depth" in values else None)
        envelope.append(margins)
        cx,cy=75+2*float(values["x"]),309-2*float(values["y"])
        for key in ("bore","counter"):
            diameter=p[key]*2
            if sum(close((cx,cy),(x,y)) and max(abs(dx-diameter),abs(dy-diameter))<EPS
                   for x,y,dx,dy in circles)!=1:
                raise ValueError(f"PDF_STEPPED_VIEW: отверстие {i+1}, {key}: "
                                 f"ожидалась окружность ⌀{p[key]:g} на X{p['x']:g} Y{p['y']:g}.")
            # Вектор может быть сохранён в PDF, но закрыт белой заливкой.
            r=p[key]*.70710678
            for sx,sy in ((-1,-1),(1,-1),(-1,1),(1,1)):
                x,y=cx+sx*r,cy+sy*r
                if gray_ratio((x-.7,y-.7,x+.7,y+.7))<.06:
                    raise ValueError(f"PDF_STEPPED_VIEW: отверстие {i+1}, {key}: скрыта часть окружности.")
        endpoint=(cx+p["counter"]*.7071,cy+p["counter"]*.7071)
        if not (has(thin,endpoint,(cx+31,cy+35)) and has(thin,(cx+31,cy+35),(cx+43,cy+35))):
            raise ValueError("PDF_STEPPED_VIEW: номер строки не привязан к своей окружности.")
        text((cx+30,cy+29,cx+42,cy+34),str(i+1))
        text((cx+1,(47+42 if i==0 else 47+31)-5,cx+9,(47+42 if i==0 else 47+31)+1),str(i+1))

    a,b=g["ports"]
    y1,y2=[309-2*p["y"] for p in (a,b)]
    low,high=75+2*a["x"]+a["counter"],75+2*b["x"]-b["counter"]
    candidates=set()
    for p,q in thick:
        if abs(p[0]-q[0])<EPS and abs(min(p[1],q[1])-(y1-7))<EPS and abs(max(p[1],q[1])-y1)<EPS:
            candidates.add(p[0])
    jogs=[]
    for x in candidates:
        def arm(y,left):
            for p,q in thick:
                for end,outer in ((p,q),(q,p)):
                    if close(end,(x,y)) and abs(outer[1]-y)<EPS and (
                        low+EPS<outer[0]<x-EPS if left else x+EPS<outer[0]<high-EPS
                    ):
                        return True
            return False
        if low+EPS<x<high-EPS and has(thick,(x,y2),(x,y2+7)) and arm(y1,True) and arm(y2,False):
            jogs.append(x)
    if len(jogs)!=1 or not all(has(thick,p,q) for p,q in (
        ((61.5,y1),(70,y1)),((80+2*L,y2),(88.5+2*L,y2)),
    )):
        raise ValueError("PDF_STEPPED_TRACE: не подтверждён излом в свободной полосе или крайний штрих.")
    for x,y in ((64,y1),(86+2*L,y2)):
        if not arrow((x,y),(0,-1)) or not has(thin,(x,y+9),(x,y)):
            raise ValueError("PDF_STEPPED_TRACE: ошибка направления стрелок.")
        text((x-5,y+10,x+5,y+18),"А")

    # Фронтальный разрез: кромки, дно и профиль выходов сверяются отдельно от таблицы.
    z0=47
    z1=z0+2*T
    for p in (a,b):
        x=75+2*p["x"]; d=z0+2*p["counter_depth"]; floor=z0+2*p["depth"]
        segments=[((x+sgn*p["counter"],z0),(x+sgn*p["counter"],d)) for sgn in (-1,1)]
        segments += [((x+sgn*p["bore"],d),(x+sgn*p["bore"],floor)) for sgn in (-1,1)]
        if p["termination"]=="blind":
            segments.append(((x-p["bore"],floor),(x+p["bore"],floor)))
        elif has(thick,(x-p["bore"],z1),(x+p["bore"],z1)):
            raise ValueError("PDF_STEPPED_SECTION: закрыто сквозное отверстие.")
        if not all(has(thick,p,q) for p,q in segments):
            raise ValueError("PDF_STEPPED_SECTION: геометрия дна или ступени не совпадает со STEP.")
    xa,xb=75+2*a["x"],75+2*b["x"]
    if gray_ratio((xa+2,91,xa+7,111))>.015 or gray_ratio((xb+2,79,xb+7,88))>.015:
        raise ValueError("PDF_STEPPED_SECTION: полость заштрихована.")
    if gray_ratio((xb+2,97,xb+8,110))<.035:
        raise ValueError("PDF_STEPPED_SECTION: не подтверждён материал под глухим дном.")
    tip=(75+2*b["x"]+8,47+2*b["depth"])
    q=(305,105)
    dd=hypot(tip[0]-q[0],tip[1]-q[1])
    if not has(thin,tip,q) or not arrow(tip,((tip[0]-q[0])/dd,(tip[1]-q[1])/dd)):
        raise ValueError("PDF_STEPPED_RA: стрелка Ra не привязана к плоскому дну.")
    for i,margins in enumerate(envelope,1):
        for location,minimum in margins.items():
            if minimum<=0:
                raise ValueError(f"PDF_STEPPED_LIGAMENT: отверстие {i}, {location}, "
                                 f"предельная перемычка {float(minimum):.6g} мм.")
    square_margin,counter_gap=counterbore_separation(*counters)
    if square_margin<=0:
        state="касание" if square_margin==0 else "пересечение"
        raise ValueError(f"PDF_STEPPED_PAIR: верхние ступени 1–2: {state}, "
                         f"предельная перемычка {counter_gap if square_margin else 0:.6g} мм.")
    return {"section_stations_on_sheet_mm":[y1,y2],"matched_table_rows":2,"matched_table_headers":len(headers),
            "endings":["through","blind"],"orthogonal_jogs_checked":2,"jog_x_on_sheet_mm":round(jogs[0],4),"nominal_dimensions_checked":14,
            "linear_ligament_minima_mm":[{k:float(v) for k,v in m.items()} for m in envelope],
            "counterbore_pair_minimum_mm":counter_gap}
