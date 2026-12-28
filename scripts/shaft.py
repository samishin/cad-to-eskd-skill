"""Ступенчатый сплошной вал по X: проверяемая размерная схема одного вида."""
import math

import FreeCAD as App
import Part

EPS = 1e-5
V = App.Vector


class UnresolvedShaft(ValueError):
    """Форма не входит в проверяемый профиль вала."""


def near(a, b):
    return abs(a - b) <= EPS


def rnd(n):
    return round(n, 6)


def radius_at(solid, x, cy, cz):
    b = solid.BoundBox
    plane = Part.makePlane(b.YLength + 4, b.ZLength + 4,
                           V(x, b.YMin - 2, b.ZMin - 2), V(1, 0, 0), V(0, 1, 0))
    wires = Part.sortEdges(solid.section(plane).Edges)
    if len(wires) != 1 or not wires[0]:
        raise UnresolvedShaft("В сечении больше одного контура либо нет замкнутого контура.")
    wire = Part.Wire(wires[0])
    curves = [e.Curve for e in wire.Edges]
    if not wire.isClosed() or any(not isinstance(c, Part.Circle) or not near(abs(c.Axis.x), 1)
                                  or not near(c.Center.y, cy) or not near(c.Center.z, cz) for c in curves):
        raise UnresolvedShaft("Вал не осесимметричен относительно оси X, найден паз или отверстие.")
    r = curves[0].Radius
    if not near(Part.Face(wire).Area, math.pi * r**2):
        raise UnresolvedShaft("Поперечное сечение не равно полному кругу.")
    return r


def checked_chain(stations, dimensions):
    """Рабочие размеры соединяют станции полным деревом без замкнутой цепи."""
    parent = {s: s for s in stations}

    def root(x):
        while parent[x] != x:
            x = parent[x]
        return x

    for d in dimensions:
        a, b = d["from"], d["to"]
        if a not in parent or b not in parent or not near(b - a, d["value"]):
            raise UnresolvedShaft("Размерная цепь не совпала с положением торцов модели.")
        if d.get("reference"):
            continue
        ra, rb = root(a), root(b)
        if ra == rb:
            raise UnresolvedShaft("Замкнутая цепь рабочих продольных размеров.")
        parent[rb] = ra
    if len({root(s) for s in stations}) != 1:
        raise UnresolvedShaft("Не определено положение как минимум одного перехода.")
    return True


def analyze(solid):
    b = solid.BoundBox
    if len(solid.Faces) > 85 or not near(b.YLength, b.ZLength):
        raise UnresolvedShaft("Вал вне проверенной формы или предела числа граней.")
    cy, cz = (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2
    xmin = b.XMin
    stations = {0.0, rnd(b.XLength)}
    for face in solid.Faces:
        surf = face.Surface
        if not isinstance(surf, (Part.Plane, Part.Cylinder, Part.Cone)) or not near(abs(surf.Axis.x), 1):
            raise UnresolvedShaft("Есть отверстие не по оси, скругление, шлиц, грань или неподдерживаемая поверхность.")
        stations.update(rnd(v - xmin) for v in (face.BoundBox.XMin, face.BoundBox.XMax))
    stations = sorted(stations)
    if len(stations) > 9:
        raise UnresolvedShaft("Переходов больше, чем помещается в проверенной компоновке.")
    pieces = []
    for a, end in zip(stations, stations[1:]):
        w = end - a
        if w <= EPS:
            raise UnresolvedShaft("Переходы слишком сближены.")
        r1 = radius_at(solid, xmin + a + w / 4, cy, cz)
        r2 = radius_at(solid, xmin + a + w * .75, cy, cz)
        l, r = rnd(r1 - (r2 - r1) / 2), rnd(r2 + (r2 - r1) / 2)
        pieces.append({"from": a, "to": end, "r_left": l, "r_right": r})
    for i, p in enumerate(pieces):
        l, r = p["r_left"], p["r_right"]
        w = p["to"] - p["from"]
        if min(l, r) <= EPS:
            raise UnresolvedShaft("Вершина конуса или вырожденный участок вне шаблона.")
        if near(l, r):
            p["kind"] = "cylinder"
            p["diameter"] = rnd(l * 2)
            p["id"] = f"D{sum(p2.get('kind') == 'cylinder' for p2 in pieces[:i]) + 1}"
        elif (near(abs(r - l), w) and (
            (i == 0 and len(pieces) > 1 and r > l and near(r, pieces[1]["r_left"])) or
            (i == len(pieces) - 1 and i > 0 and l > r and near(l, pieces[i-1]["r_right"]))
        )):
            p["kind"] = "chamfer45"
        else:
            raise UnresolvedShaft("Конусность или фаска вне проверенной схемы: допускаются только концевые фаски 45°.")
    stages = [p for p in pieces if p["kind"] == "cylinder"]
    if not stages or any(near(a["r_right"], b["r_left"]) and a["kind"] == b["kind"] == "cylinder"
                         for a, b in zip(pieces, pieces[1:])):
        raise UnresolvedShaft("Соседние равные цилиндры или нет цилиндров: требуется ручная схема.")
    edges = []
    for p in pieces:
        if p["kind"] == "chamfer45":
            edges.append({"id": "ChamferLeft" if p["from"] == 0 else "ChamferRight",
                          "kind": "chamfer45", "from":p["from"], "to":p["to"], "value":rnd(p["to"] - p["from"])})
    transitions = {d["to"] if d["from"] == 0 else d["from"] for d in edges}
    for x in stations[1:]:
        if x not in transitions:
            edges.append({"id": f"Length{len(edges)+1}", "kind": "axial", "from":0.0,"to":x,"value":x})
    checked_chain(stations, edges)
    # Конструктивное восстановление только из будущих размеров: станции из дерева,
    # радиусы из диаметров и размеров фасок, а не по точкам исходного B-rep.
    radius = [p["diameter"]/2 if p["kind"] == "cylinder" else None for p in pieces]
    solids = []
    for i, (p, r) in enumerate(zip(pieces, radius)):
        a, end = p["from"], p["to"]
        w = end - a
        if r is not None:
            primitives = Part.makeCylinder(r, w, V(xmin+a,cy,cz), V(1,0,0))
        else:
            c = next(d for d in edges if d["kind"] == "chamfer45" and d["from"] == a)
            w = c["value"]
            u, v = (radius[i+1]-w,radius[i+1]) if i == 0 else (radius[i-1],radius[i-1]-w)
            primitives = Part.makeCone(u,v,w,V(xmin+a,cy,cz),V(1,0,0))
        solids.append(primitives)
    rebuilt = solids[0].fuse(solids[1:]).removeSplitter() if solids[1:] else solids[0]
    common = solid.common(rebuilt).Volume
    residual = abs(solid.Volume - common) + abs(rebuilt.Volume - common)
    tolerance = max(1e-5, solid.Volume * 1e-9)
    if not rebuilt.isValid() or residual > tolerance:
        raise UnresolvedShaft(f"Размерная схема не восстановила весь вал; остаток {residual:.6g} мм³.")
    return {"status":"verified_geometry","axis":"X","length":stations[-1],"stations":stations,"segments":pieces,
            "axial_chain": edges, "symmetric_difference_mm3":residual, "verification_tolerance_mm3":tolerance}


def add_dims(doc, page, view, shape, profile, declared):
    seg, n = profile["segments"], profile["length"]
    all_radial = [p for p in seg if p["kind"] == "cylinder"]
    view_len = n * view.Scale
    max_r = max(p["diameter"] / 2 for p in all_radial)
    axial_count = sum(d["kind"] == "axial" for d in profile["axial_chain"])
    if not 35 <= view_len <= 136 or max_r * view.Scale + 17 + max(0,axial_count-1) * 9 > 101:
        raise UnresolvedShaft("Проверенная компоновка листа не вмещает вал или размерные линии.")
    if any((p["to"] - p["from"]) * view.Scale < 6 for p in all_radial):
        raise UnresolvedShaft("Участки слишком короткие для однозначных размерных линий; нужен выносной элемент.")
    ends = {}
    for p in seg:
        ends.setdefault(p["from"], []).append(p["r_left"])
        ends.setdefault(p["to"], []).append(p["r_right"])
    # TechDraw headless can publish visible edges before its vertex cache.
    # Wait for the exact BRep-bound projected vertices; never infer coordinates.
    import time
    import FreeCADGui as Gui
    required={(p["from"],q*p["diameter"]/2) for p in all_radial for q in (-1,1)}
    required.update((x,max(ends[x])) for d in profile["axial_chain"] for x in (d["from"],d["to"]))
    deadline=time.monotonic()+4
    while True:
        pts=[(i,view.getVertexByIndex(i).Point) for i in range(len(view.getVisibleVertexes()))]
        missing=[(x,r) for x,r in required if sum(near(p.x,x-n/2) and near(p.y,r) for _,p in pts)!=1]
        if not missing:break
        if time.monotonic()>=deadline:
            raise RuntimeError(f"Вид не дал однозначной точки {missing[:3]}; размер не поставлен (вершин {len(pts)}).")
        Gui.updateGui();time.sleep(.025)
    def pick(x,r):
        ix=[i for i,p in pts if near(p.x,x-n/2) and near(p.y,r)]
        if len(ix)!=1:raise RuntimeError(f"Вид не дал однозначной точки x={x}, радиус={r}; размер не поставлен.")
        return f"Vertex{ix[0]}"
    radial_x = [((p["from"]+p["to"])/2 - n/2) * view.Scale for p in all_radial]
    # Осевую не проводим через цифры; размерные числа находятся слева от вертикальной стрелки.
    spans = [(-view_len / 2 - 5, radial_x[0] - 3.2)]
    spans.extend((a + 3.0,b - 3.2) for a,b in zip(radial_x,radial_x[1:]))
    spans.append((radial_x[-1] + 3.0,view_len / 2 + 5))
    # Explicit vector strokes eliminate Qt's reset/truncation of dash phase at
    # every interrupted path. At a diameter label keep the existing measured
    # clearance; short spans are centred around a full long stroke.
    axis_strokes=[]
    for i,(a,b) in enumerate(spans):
        length=b-a
        if length<5:
            raise UnresolvedShaft("Нет места для полноценного штриха между размерными числами.")
        gap_total=3.55
        options=[]
        for count in range(2,1+int(length/5)):
            segment=(length-(count-1)*gap_total)/count
            if 5<=segment<=12:
                options.append((abs(segment-6.8),count,segment))
        if options:
            _,count,segment=min(options)
            for k in range(count):
                x=a+k*(segment+gap_total)
                axis_strokes.append((x,x+segment))
                if k<count-1:
                    axis_strokes.append((x+segment+1.5,x+segment+2.05))
        else:
            segment=min(length,8.0)
            x=a if i==0 else b-segment if i==len(spans)-1 else (a+b-segment)/2
            axis_strokes.append((x,x+segment))
    axis_path = " ".join(f"M {a:.6f} 0H{b:.6f}" for a,b in axis_strokes)
    profile["axis_strokes"]={"center_mm":[view.X.Value,297-view.Y.Value],
                             "segments_local_mm":axis_strokes,
                             "pattern":"explicit_long_and_short_strokes"}
    axis = doc.addObject("TechDraw::DrawViewSymbol", "ShaftAxis")
    axis.Symbol = ('<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="40mm" viewBox="-80 -20 160 40">'
                   f'<path d="{axis_path}" fill="none" stroke="#181818" '
                   'stroke-width=".68"/></svg>')
    page.addView(axis)
    # Коэффициент физической ширины SVG, проверенный по PDF FreeCAD 1.0 + Qt5.
    # Числа и контур этим коэффициентом не масштабируются.
    axis.ScaleType, axis.Scale = "Custom", 1.069
    axis.X, axis.Y = view.X, view.Y
    axis.setExpression("X", f"{view.Name}.X")
    axis.setExpression("Y", f"{view.Name}.Y")
    specs = []
    fit = declared.get("shaft_fits", {})
    for p in all_radial:
        x = p["from"]
        r = p["diameter"] / 2
        a, b = pick(x,-r),pick(x,r)
        center_x = radial_x[all_radial.index(p)]
        specs.append((p["id"], "DistanceY", (a,b), center_x, 0,
                      "⌀%.6w" + (" " + fit[p["id"]] if p["id"] in fit else ""), p["diameter"]))
    j = 0
    for d in profile["axial_chain"]:
        a, b, cls = d["from"], d["to"], d["kind"]
        rad_a, rad_b = max(ends[a]), max(ends[b])
        if cls == "axial":
            where_y = max_r * view.Scale + 16 + j * 9
            dx = ((a + b)/2-n/2)*view.Scale
            j += 1
        else:
            where_y = max_r * view.Scale + 5
            dx = ((a+b)/2-n/2)*view.Scale + (-12.5 if a == 0 else 12.5)
        specs.append((d["id"], "DistanceX", (pick(a,rad_a),pick(b,rad_b)), dx, where_y,
                      "%.6w × 45°" if cls == "chamfer45" else "%.6w", d["value"]))
    built = []
    for name, kind, refs, x, y, fmt, value in specs:
        obj = doc.addObject("TechDraw::DrawViewDimension", name)
        obj.Type = kind
        obj.References2D = [(view,refs)]
        page.addView(obj)
        obj.X, obj.Y = x,y
        obj.FormatSpec = fmt
        obj.ViewObject.Font = "DejaVu Sans"
        obj.ViewObject.Fontsize = 3.3
        obj.ViewObject.Arrowsize = 2.35
        obj.ViewObject.LineWidth = .25
        built.append((obj,value,fmt,x,y))
    doc.recompute()
    out = []
    for obj, value, fmt, x, y in built:
        if not near(obj.getRawValue(), value):
            raise RuntimeError(f"Неверный номинал размера {obj.Name}.")
        out.append({"name":obj.Name,"nominal":value,"format":fmt,
                    "label_mm":[rnd(view.X.Value + x),rnd(297 - view.Y.Value - y)]})
    return out
