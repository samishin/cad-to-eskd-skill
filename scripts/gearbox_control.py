"""Проверка опорной плоскости и графических рамок для учебного редуктора."""
import math
import re
import runpy
from pathlib import Path
import FreeCAD as App
import Part
V=App.Vector

# Это схема идентификации поверхностей проверенного семейства. Назначение базы
# и числовые допуски поступают отдельно из явных требований той же ревизии.
FACES={
    "left_foot_bottom": (2,0,-1,[(27,85,0),(55,68,0),(55,102,0)]),
    "upper_flange_top": (2,125,1,[(213,16,125),(222,19,125),(230,26,125)]),
}
EXPECTED={
    "flat_left_foot": ("flatness","left_foot_bottom",()),
    "parallel_top_flange": ("parallelism","upper_flange_top",("А",)),
}

def resolve(solid, recipe):
    if recipe is None:
        return None
    if not isinstance(recipe,dict) or set(recipe)!={"datums","tolerances"}:
        raise ValueError("Нужны явно указанные базы и геометрические допуски профиля.")
    if recipe["datums"] != [{"label":"А","feature":"left_foot_bottom"}]:
        raise ValueError("База А не привязана к подошве левой лапы; нельзя подставить одноимённую грань.")
    rows=recipe["tolerances"]
    if not isinstance(rows,list) or len(rows)!=2:
        raise ValueError("Нужны отдельные требования плоскостности и параллельности.")
    if not all(isinstance(row,dict) and set(row)=={"id","feature","kind","mm","datums"} for row in rows):
        raise ValueError("Структура поля геометрического допуска не поддерживается.")
    if {row["id"] for row in rows}!=EXPECTED.keys():
        raise ValueError("Неверные либо повторные идентификаторы геометрических допусков.")
    for row in rows:
        kind,feature,datums=EXPECTED[row["id"]]
        mm=row["mm"]
        if (row["kind"]!=kind or row["feature"]!=feature or row["datums"]!=list(datums)):
            raise ValueError("Не совпадают вид допуска, грань или система баз.")
        if isinstance(mm,bool) or not isinstance(mm,(float,int)) or not math.isfinite(mm) or not 0<mm<1:
            raise ValueError("Недопустимое числовое значение геометрического допуска.")
        if abs(mm-round(mm,3))>1.e-9:
            raise ValueError("В рамке не округляем допуск без согласования.")
    evidence={}
    for key,(axis,coordinate,normal,probes) in FACES.items():
        direction=[0,0,0]
        direction[axis]=normal
        n=V(*direction)
        candidates=[]
        for i,face in enumerate(solid.Faces,1):
            if not isinstance(face.Surface,Part.Plane) or not all(
                face.isInside(V(*p),1.e-5,False) for p in probes
            ):
                continue
            bound=face.BoundBox
            if abs(bound.ZMin-coordinate)>1.e-5 or abs(bound.ZMax-coordinate)>1.e-5:
                continue
            # По обеим сторонам проб должна быть материал/воздух, а не
            # внутренняя перегородка или противоположная подошва.
            if not all(solid.isInside(V(*p)-n*.03,1.e-6,False)
                       and not solid.isInside(V(*p)+n*.03,1.e-6,False) for p in probes):
                continue
            candidates.append({"face_for_this_revision":i,"probe_points_step_mm":probes,
                               "area_mm2":round(face.Area,5),"outward":direction,
                               "z_step_mm":coordinate})
        if len(candidates)!=1:
            raise ValueError(f"{key}: три точки не подтвердили единственную плоскую наружную грань STEP.")
        evidence[key]=candidates[0]
    return {"datums":recipe["datums"],"tolerances":{t["id"]:t for t in rows},"faces":evidence}

def draw(doc,page,front,geometry,config,areas):
    length,_,height=geometry["size"]
    front_x,front_y=front.X.Value,front.Y.Value
    def projected(x,z):
        px=(x-length/2)*front.Scale
        py=(z-height/2)*front.Scale
        pt=Part.Vertex(V(px,-py,0))
        if not any(isinstance(e.Curve,Part.Line) and e.Length>=.3 and
                   e.distToShape(pt)[0]<.025 for e in front.getVisibleEdges()):
            raise RuntimeError(f"Указатель геометрического допуска не попал на проверенный контур проекции: {x}, {z}, {sorted(e.distToShape(pt)[0] for e in front.getVisibleEdges())[:3]}.")
        return front_x+px,420-front_y-py
    # Для треугольника опорная линия проходит по всей ширине его основания.
    xa,ya=projected(55,0)
    projected(51,0);projected(59,0)
    xf,yf=projected(23,0)
    xp,yp=projected(213,125)
    body=[]
    evidence={"lines":[],"triangles":[],"cells":[],"frames":[]}
    def path(seq,kind="lines"):
        body.append("M"+" L".join(f"{x:.6f} {y:.6f}" for x,y in seq))
        evidence[kind].extend((a,b) for a,b in zip(seq,seq[1:]))
    def box(x,y,ends):
        y0,y1=y-3.1,y+3.1
        evidence["frames"].append([x,y0,ends[-1],y1])
        path([(x,y0),(ends[-1],y0),(ends[-1],y1),(x,y1),(x,y0)])
        for k in ends[:-1]:
            path([(k,y0),(k,y1)])
    labels=[]
    def label(value,a,b,y,id):
        labels.append((id,value,(a+b)/2,420-y))
        areas.append((value,a+.5,y-3.1,b-.5,y+3.1))
        evidence["cells"].append([value,a,b,y])
    def tri(a,b,c):
        evidence["triangles"].append([a,b,c])
    # А: треугольник основанием на контуре, не на продолжении размера.
    tri((xa-1.42,ya),(xa+1.42,ya),(xa,ya+2.55))
    path([(xa,ya+2.55),(xa,ya+12.9)])
    box(xa-3.4,ya+16,[xa+3.4])
    label("А",xa-3.4,xa+3.4,ya+16,"DatumA")
    # Плоскостность подошвы: 2 ячейки, без ссылки на базу.
    y=yf+11
    x=62
    box(x,y,[x+7,x+22])
    path([(xf,yf),(xf,y),(x+22,y)])
    tri((xf,yf),(xf-0.64,yf+2.85),(xf+.64,yf+2.85))
    path([(64,y+1),(65.5,y-1),(68,y-1),(66.5,y+1),(64,y+1)])
    fmt=runpy.run_path(str(Path(__file__).with_name("housing.py")))["num"]
    label(fmt(config["tolerances"]["flat_left_foot"]["mm"]),x+7,x+22,y,"FlatnessValue")
    # Параллельность фланца: 3 ячейки, ссылка на ту же А.
    y=yp-8
    x=xp+3
    box(x,y,[x+7,x+20,x+26.7])
    path([(xp,yp),(xp,y),(x,y)])
    tri((xp,yp),(xp-.64,yp-2.85),(xp+.64,yp-2.85))
    path([(x+1.8,y+1.3),(x+3.7,y-1.3)])
    path([(x+3.5,y+1.3),(x+5.4,y-1.3)])
    label(fmt(config["tolerances"]["parallel_top_flange"]["mm"]),x+7,x+20,y,"ParallelismValue")
    label("А",x+20,x+26.7,y,"ParallelismDatum")
    triangles=" ".join("M"+" L".join(f"{x:.6f} {y:.6f}" for x,y in t)+" Z" for t in evidence["triangles"])
    # Раздельный слой не закрывает контур и сохраняет векторные линии в PDF.
    symbol=doc.addObject("TechDraw::DrawViewSymbol","GeometricControlSymbols")
    symbol.Label="База А, допуски плоскостности и параллельности"
    symbol.Symbol=(f'<svg xmlns="http://www.w3.org/2000/svg" width="247mm" height="144mm" viewBox="-123.5 -72 247 144">'
                   f'<g transform="translate({-front_x},{front_y-420})">'
                   f'<path d="{" ".join(body)}" fill="none" stroke="#232323" stroke-width=".27"/>'
                   f'<path d="{triangles}" fill="#232323" /></g></svg>')
    page.addView(symbol)
    symbol.ScaleType="Custom";symbol.Scale=1.069
    symbol.X,symbol.Y=front_x,front_y
    symbol.setExpression("X","Front.X");symbol.setExpression("Y","Front.Y")
    add=runpy.run_path(str(Path(__file__).with_name("annotations.py")))["add_text"]
    for id,value,x,y in labels:
        add(doc,page,id,value,x,y,3.35)
    evidence.update({"datum_tip":[xa,ya],"flatness_tip":[xf,yf],"parallelism_tip":[xp,yp]})
    config["drawing"]=evidence

def audit_pdf(pdf,config):
    helper=runpy.run_path(str(Path(__file__).with_name("housing.py")))
    paths=helper["_vector_paths"](pdf,1)
    actual={"lines":[],"triangles":[]}
    regex=re.compile(r"([ML]) ([-0-9.e]+) ([-0-9.e]+)|(Z)")
    for p in paths:
        for key,attr in (("lines","stroke"),("triangles","fill")):
            color=helper["_rgb"](p.attrib.get(attr,""))
            if len(color)!=3 or not all(abs(v-13.7255)<.025 for v in color):
                continue
            current=[]
            for cmd,x,y,close in regex.findall(p.attrib.get("d","")):
                if close:
                    if key=="lines" and len(current)>2:
                        actual[key].append((current[-1],current[0]))
                    continue
                c=helper["_xy"](p,float(x),float(y))
                if cmd=="M":
                    if key=="triangles" and len(current)>=3:actual[key].append(current[:3])
                    current=[c]
                elif current:
                    if key=="lines":actual[key].append((current[-1],c))
                    current.append(c)
            if key=="triangles" and len(current)>=3:actual[key].append(current[:3])
    def near2(a,b):return abs(a[0]-b[0])<.27 and abs(a[1]-b[1])<.27
    for a,b in config["drawing"]["lines"]:
        if not any((near2(a,c) and near2(b,d)) or (near2(a,d) and near2(b,c))
                   for c,d in actual["lines"]):
            raise RuntimeError(f"В PDF потеряна линия рамки или связь с поверхностью {(a,b)}.")
    for expected in config["drawing"]["triangles"]:
        if not any(all(any(near2(a,b) for b in candidate) for a in expected)
                   for candidate in actual["triangles"]):
            raise RuntimeError("В PDF не подтверждён наконечник допуска или треугольник базы.")
    # Ни размерная линия, ни вынесенный контур не должны пересекать рамку.
    def crosses(a,b,box):
        x0,y0,x1,y1=box
        low,high=0.,1.
        for u,v,near_edge,far_edge in ((a[0],b[0],x0+.2,x1-.2),(a[1],b[1],y0+.2,y1-.2)):
            q=v-u
            if abs(q)<1.e-8:
                if not near_edge<u<far_edge:return False
            else:
                r,s=sorted(((near_edge-u)/q,(far_edge-u)/q))
                low=max(low,r)
                high=min(high,s)
                if low>=high:return False
        return high-low>1.e-6
    foreign_segments=[]
    lines=re.compile(r"([ML]) ([-0-9.e]+) ([-0-9.e]+)")
    for p in paths:
        color=helper["_rgb"](p.attrib.get("stroke",""))
        if len(color)!=3 or all(abs(c-13.7255)<.025 for c in color):
            continue
        if not all(c<90 for c in color):
            continue
        previous=None
        for cmd,x,y in lines.findall(p.attrib.get("d","")):
            current=helper["_xy"](p,float(x),float(y))
            if cmd=="L" and previous is not None:foreign_segments.append((previous,current))
            previous=current
    if any(crosses(a,b,box) for a,b in foreign_segments for box in config["drawing"]["frames"]):
        raise RuntimeError("Размерная или чужая контурная линия пересекает рамку допуска.")
    return {"datum_symbols":1,"tolerance_frames":2,"all_frame_segments_confirmed":True,
            "all_tips_confirmed":True}
