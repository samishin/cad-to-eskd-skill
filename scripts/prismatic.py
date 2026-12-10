"""Размеры деталей с прямоугольной наружной формой и вертикальными вырезами."""
from collections import defaultdict
from itertools import combinations, pairwise, permutations
from math import hypot
import runpy
from pathlib import Path

import FreeCAD as App
import Part

EPS = 1e-5
AREA_EPS = 1e-5


class UnresolvedGeometry(ValueError):
    """Не удалось однозначно восстановить деталь из поддерживаемых элементов."""


def measure(value):
    return round(float(value), 6)


def number(value):
    return f"{value:.6f}".rstrip("0").rstrip(".").replace(".", ",") or "0"


def xy_box(face):
    b = face.BoundBox
    return (b.XMin, b.YMin, b.XMax, b.YMax)


def common_volume(a, b):
    return abs(a.common(b).Volume)


def same_area(a, b):
    return abs(a.Area - b.Area) <= AREA_EPS and abs(a.Area - a.common(b).Area) <= AREA_EPS


def rectangle(x0, y0, x1, y1, z, height):
    return Part.makeBox(x1 - x0, y1 - y0, height, App.Vector(x0, y0, z))


def describe(face, z):
    """Возвращает только доказанный круг, прямоугольник или прямой закруглённый паз."""
    x0, y0, x1, y1 = xy_box(face)
    w, h = x1 - x0, y1 - y0
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    if min(w, h) <= EPS:
        raise UnresolvedGeometry("Найден вырез неразрешимого размера.")
    edges = [e.Curve for e in face.Edges]
    circles = [e for e in edges if isinstance(e, Part.Circle)]
    lines = [e for e in edges if isinstance(e, Part.Line)]
    at = lambda a, b: App.Vector(a, b, z)
    cyl = lambda radius, a, b: Part.makeCylinder(radius, 1, at(a, b))
    if len(circles) == len(edges) and abs(w - h) <= EPS:
        solid = cyl(w / 2, x, y)
        fields = {"kind": "round", "x": x, "y": y, "diameter": w}
    elif len(lines) == len(edges):
        solid = rectangle(x0, y0, x1, y1, z, 1)
        fields = {"kind": "rectangle", "x": x, "y": y, "length_x": w, "length_y": h}
    elif len(lines) == 2 and len(circles) >= 2 and abs(w - h) > EPS:
        radius = min(w, h) / 2
        if w > h:
            a, b = (x0 + radius, y), (x1 - radius, y)
            middle = rectangle(a[0], y0, b[0], y1, z, 1)
        else:
            a, b = (x, y0 + radius), (x, y1 - radius)
            middle = rectangle(x0, a[1], x1, b[1], z, 1)
        solid = middle.fuse(cyl(radius, *a)).fuse(cyl(radius, *b)).removeSplitter()
        fields = {"kind": "slot", "x": x, "y": y, "length": max(w, h), "width": 2 * radius,
                  "end_radius": radius, "direction": "X" if w > h else "Y"}
    else:
        raise UnresolvedGeometry("Профиль выреза не является кругом, прямоугольником или прямым пазом.")
    bottom = [f for f in solid.Faces if f.BoundBox.ZLength <= EPS and abs(f.BoundBox.ZMin - z) <= EPS]
    if len(bottom) != 1 or not same_area(face, bottom[0]):
        raise UnresolvedGeometry("Геометрия профиля не совпала с эталонной формой выреза.")
    return fields, bottom[0]


def loops_at(shape, box, z):
    margin = max(box.XLength, box.YLength) * .1 + 1
    plane = Part.makePlane(box.XLength + 2 * margin, box.YLength + 2 * margin,
                           App.Vector(box.XMin - margin, box.YMin - margin, z))
    contour = shape.section(plane)
    if not contour.Edges:
        raise UnresolvedGeometry("На промежуточном сечении нет замкнутого контура.")
    faces = []
    for group in Part.sortEdges(contour.Edges):
        wire = Part.Wire(group)
        if not wire.isClosed() or not wire.isValid():
            raise UnresolvedGeometry("Найден незамкнутый или неоднозначный контур.")
        face = Part.Face(wire)
        if not face.isValid():
            raise UnresolvedGeometry("Найден невалидный контур.")
        faces.append(face)
    outer, *holes = sorted(faces, key=lambda face: face.Area, reverse=True)
    full = Part.makePlane(box.XLength, box.YLength, App.Vector(box.XMin, box.YMin, z))
    if not same_area(outer, full):
        raise UnresolvedGeometry("Наружный контур отличается от прямоугольника: нужен другой маршрут размеров.")
    for i, void in enumerate(holes):
        if not same_area(void, void.common(outer)) or any(void.common(other).Area > AREA_EPS for other in holes[:i]):
            raise UnresolvedGeometry("Обнаружены островки, вложенные контуры или неоднозначное сечение.")
    return holes


def analyze(shape):
    box = shape.BoundBox
    dims = {"length_x": measure(box.XLength), "length_y": measure(box.YLength), "thickness_z": measure(box.ZLength)}
    origin = [measure(x) for x in (box.XMin, box.YMin, box.ZMax)]
    if not (min(dims.values()) > .05 and len(shape.Faces) <= 400):
        raise UnresolvedGeometry("Деталь выходит за проверенный диапазон размеров или числа граней.")
    levels = {measure(box.ZMin), measure(box.ZMax)}
    for face in shape.Faces:
        surf = face.Surface
        if isinstance(surf, Part.Plane):
            if abs(abs(surf.Axis.z) - 1) <= EPS:
                levels.add(measure(face.CenterOfMass.z))
            elif abs(surf.Axis.z) > EPS:
                raise UnresolvedGeometry("Найдена наклонная грань: фаска, конусный участок или другая неподдерживаемая форма.")
        elif not isinstance(surf, Part.Cylinder) or abs(abs(surf.Axis.z) - 1) > EPS:
            raise UnresolvedGeometry("Найдена неподдерживаемая поверхность: скругление, наклонное отверстие, конус или сплайн.")
    levels = sorted(levels, reverse=True)
    if len(levels) > 40 or min((a - b for a, b in pairwise(levels)), default=0) <= EPS:
        raise UnresolvedGeometry("Границы уровней расположены слишком близко или их слишком много.")
    bands, previous = defaultdict(list), None
    for hi, lo in pairwise(levels):
        middle = (hi + lo) / 2
        holes = loops_at(shape, box, middle)
        footprints = []
        for face in holes:
            fields, profile = describe(face, middle)
            if previous is not None:
                # Обрабатывается только геометрия, доступная сверху; закрытые полости
                # и вырезы, расширяющиеся под верхним слоем, не объявляются полными.
                exposed = 0.0
                for upper, height in previous:
                    aligned = upper.copy()
                    aligned.translate(App.Vector(0, 0, middle - height))
                    exposed += aligned.common(profile).Area
                if abs(exposed - profile.Area) > AREA_EPS:
                    raise UnresolvedGeometry("Есть закрытая полость, поднутрение или отверстие, доступное не сверху.")
            footprints.append((profile, middle))
            entry = {key: (measure(value - box.XMin) if key == "x"
                           else measure(value - box.YMin) if key == "y" else measure(value))
                     if isinstance(value, (int, float)) else value for key, value in fields.items()}
            key = tuple(entry.items())
            groups = bands[key]
            if groups and abs(groups[-1][1] - hi) <= EPS:
                groups[-1][1] = lo
            else:
                groups.append([hi, lo])
        previous = footprints
    rows = []
    for key, ranges in bands.items():
        feature = dict(key)
        for hi, lo in ranges:
            rows.append({**feature, "from_top": measure(box.ZMax - hi), "to_top": measure(box.ZMax - lo),
                         "depth": measure(hi - lo)})
    groups = defaultdict(list)
    for row in rows:
        groups[(row["x"], row["y"])].append(row)
    for i, xy in enumerate(sorted(groups), 1):
        steps = sorted(groups[xy], key=lambda row: (row["from_top"], row["to_top"]))
        for j, row in enumerate(steps, 1):
            row["id"] = f"P{i}"
            row["stage"] = j
            row["through_bottom"] = abs(row["to_top"] - dims["thickness_z"]) <= EPS
    rows.sort(key=lambda row: (int(row["id"][1:]), row["stage"]))
    if len(rows) > 96:
        raise UnresolvedGeometry("Число ступеней превышает ёмкость проверенной компоновки.")
    # Сверяем именно номиналы, которые попадут в таблицу, а не исходные контуры.
    ox, oy, ztop = origin
    rebuilt = rectangle(ox, oy, ox + dims["length_x"], oy + dims["length_y"],
                        ztop - dims["thickness_z"], dims["thickness_z"])
    cuts = []
    for row in rows:
        x, y = ox + row["x"], oy + row["y"]
        z, depth = ztop - row["to_top"], row["depth"]
        if row["kind"] == "round":
            cuts.append(Part.makeCylinder(row["diameter"] / 2, depth, App.Vector(x, y, z)))
        elif row["kind"] == "rectangle":
            a, b = row["length_x"] / 2, row["length_y"] / 2
            cuts.append(rectangle(x - a, y - b, x + a, y + b, z, depth))
        else:
            r = row["end_radius"]
            if abs(row["width"] - 2 * r) > EPS:
                raise UnresolvedGeometry("Номиналы радиуса и ширины паза противоречат друг другу.")
            half = row["length"] / 2 - r
            if row["direction"] == "X":
                points = [(x - half, y), (x + half, y)]
                bar = rectangle(x - half, y - r, x + half, y + r, z, depth)
            else:
                points = [(x, y - half), (x, y + half)]
                bar = rectangle(x - r, y - half, x + r, y + half, z, depth)
            cutters = [Part.makeCylinder(r, depth, App.Vector(a, b, z)) for a, b in points]
            cuts.append(bar.fuse(cutters).removeSplitter())
    if cuts:
        rebuilt = rebuilt.cut(cuts)
    common = common_volume(shape, rebuilt)
    residual = abs(shape.Volume - common) + abs(rebuilt.Volume - common)
    tolerance = max(1e-5, shape.Volume * 1e-9)
    if not rebuilt.isValid() or residual > tolerance:
        raise UnresolvedGeometry(f"Размерная схема не восстановила весь объём детали; остаток {residual:.6g} мм³.")
    return {"status": "verified_geometry", "dimensions_mm": dims, "datum_step_mm": origin,
            "features": rows, "symmetric_difference_mm3": residual, "verification_tolerance_mm3": tolerance}


def size_text(row):
    if row["kind"] == "round":
        return f"⌀{number(row['diameter'])}"
    if row["kind"] == "rectangle":
        return f"{number(row['length_x'])} × {number(row['length_y'])}"
    return (f"{number(row['length'])} × {number(row['width'])}"
            f" R{number(row['end_radius'])} {row['direction']}")


def validate_requirements(data, digest, geom):
    result = []
    ids = {f"{r['id']}.{r['stage']}" for r in geom["features"]} if geom else set()
    req = data.get("requirements", [])
    if req and (not geom or data.get("step_sha256") != digest):
        raise ValueError("Для требований к сложной детали укажи SHA-256 именно этого STEP; нужна подтверждённая схема элементов.")
    for item in req:
        target = item["target"]
        if target != "general" and target not in ids:
            raise ValueError(f"В текущей геометрии нет ступени {target}: требования не перенесены.")
        result.append((target, item["text"]))
    return result


def table_layout(doc, geom, fields, requirements, template_dir):
    notes = runpy.run_path(str(Path(__file__).with_name("annotations.py")))
    add = notes["add_text"]
    size = notes["field_size"]
    template_path = Path(__file__).resolve().parents[1] / "assets" / "a4-table.svg"
    rows = geom["features"]
    sections = [("features", rows[i:i + 15]) for i in range(0, len(rows), 15)] or [("features", [])]
    sections += [("requirements", requirements[i:i + 17]) for i in range(0, len(requirements), 17)]
    pages = []
    total = 1 + len(sections)
    d = geom["dimensions_mm"]
    for index, (typ, block) in enumerate(sections, 2):
        page = doc.addObject("TechDraw::DrawPage", f"Table{index}")
        page.Label = "Координатная таблица" if typ == "features" else "Заданные требования"
        template = doc.addObject("TechDraw::DrawSVGTemplate", f"TemplateTable{index}")
        template.Template = str(template_path)
        page.Template = template
        add(doc, page, "SheetHeading", "КООРДИНАТЫ И РАЗМЕРЫ" if typ == "features" else "ЗАДАННЫЕ ТРЕБОВАНИЯ", 112, 272, 5)
        if fields["designation"]:
            add(doc, page, "TableDesignation", fields["designation"], 112, 262, size(fields["designation"], 165, 3.2))
        if typ == "features":
            stock = f"Габарит детали: {number(d['length_x'])} × {number(d['length_y'])} × {number(d['thickness_z'])} мм"
            add(doc, page, "TableBounds", stock, 112, 251, size(stock, 174, 3.2))
            add(doc, page, "TableAxes", "X вправо, Y вверх от угла 0 на виде сверху; Z вниз от верхней плоскости.", 112, 241, 2.85)
            add(doc, page, "TableLegend", "X и Y до центра; габариты кармана X × Y. Паз: полная длина × ширина.", 112, 233, 2.8)
            add(doc, page, "TableLegendDepth", "Zн / Zк — начало / конец ступени от верха. Гл. — глубина ступени. Все в мм.", 112, 225, 2.75)
            heading = ("Поз.", "Вид", "X", "Y", "Размер профиля", "Zн", "Zк", "Гл.")
            data = [heading] + [
                (f"{r['id']}.{r['stage']}", {"round":"Отв.", "rectangle":"Карм.", "slot":"Паз"}[r["kind"]],
                 number(r["x"]), number(r["y"]), size_text(r), number(r["from_top"]), number(r["to_top"]),
                 number(r["depth"])) for r in block]
        else:
            source = f"Источник: {fields['source']}"
            add(doc, page, "RequirementSource", source, 112, 247, size(source, 174, 3.1))
            add(doc, page, "RequirementLegend", "Поз. связывает текст со ступенью в таблице размеров.", 112, 232, 2.8)
            data = [("Поз.", "Требование по источнику")] + [("Общее" if t == "general" else t, s) for t, s in block]
        top, step = 217, 10
        left, right = 21, 204
        edges = [left, 39, 58, 80, 101, 156, 171, 187, right] if typ == "features" else [left, 53, right]
        centers = [(a + b) / 2 for a, b in pairwise(edges)]
        widths = [b - a - 2 for a, b in pairwise(edges)]
        for line, values in enumerate(data):
            for col, (x, width, value) in enumerate(zip(centers, widths, values)):
                add(doc, page, f"Cell{line}C{col}", value, x, top - step * (line + .5),
                    size(value, width, 3.1 if line == 0 else 3.0))
        if typ == "features" and not block:
            add(doc, page, "NoFeatures", "Вырезов нет: восстановлен сплошной прямоугольный объём.", 112, 191, 3)
        y_end = top - step * len(data)
        paths = [f"M{left} {297 - top + j * step}H{right}" for j in range(len(data) + 1)]
        paths += [f"M{x} {297 - top}V{297 - y_end}" for x in edges]
        svg = template_path.read_text(encoding="utf-8").replace(
            "</svg>", f'<path d="{" ".join(paths)}" fill="none" stroke="#181818" stroke-width=".28"/></svg>')
        local_template = Path(template_dir) / f"table-{index}.svg"
        local_template.write_text(svg, encoding="utf-8")
        template.Template = str(local_template)
        page.Template = template
        add(doc, page, "TableWarning", "СПУРВ · ЧЕРНОВИК. НЕ ДЛЯ ПРОИЗВОДСТВА", 83, 13, 2.8)
        add(doc, page, "TablePage", f"Лист {index} / {total}", 180, 13, 3)
        pages.append(page)
    return pages


def add_outline_dimensions(doc, page, front, top, geom, thickness_view=None):
    d = geom["dimensions_mm"]
    def corner(view, sx, sy, width, height):
        indexes = [i for i in range(len(view.getVisibleVertexes()))
                   if (point := view.getVertexByIndex(i).Point) is not None
                   and abs(point.x - sx * width / 2) <= EPS and abs(point.y - sy * height / 2) <= EPS]
        if len(indexes) != 1:
            raise RuntimeError(f"Габарит не имеет однозначной привязки на виде {view.Name}.")
        return f"Vertex{indexes[0]}"
    x,y,z = (d[k] for k in ("length_x", "length_y", "thickness_z"))
    v, vw = (thickness_view,y) if thickness_view is not None else (front,x)
    specifications = (
        ("OverallX", front, "DistanceX", (-1, 1), (1, 1), x, z, 0, z * front.Scale / 2 + 11, x),
        ("OverallZ", v, "DistanceY", (-1, -1), (-1, 1), vw, z, -vw * v.Scale / 2 - 11, 0, z),
        ("OverallY", top, "DistanceY", (-1, -1), (-1, 1), x, y, -x * top.Scale / 2 - 18, 0, y),
    )
    pairs = []
    for name, view, kind, a, b, w, h, dx, dy, expected in specifications:
        obj = doc.addObject("TechDraw::DrawViewDimension", name)
        obj.Type = kind
        obj.References2D = [(view, (corner(view, *a, w, h), corner(view, *b, w, h)))]
        page.addView(obj)
        obj.X, obj.Y = dx, dy
        obj.FormatSpec = "%.6w"
        obj.ViewObject.Font = "DejaVu Sans"
        obj.ViewObject.Fontsize = 3.5
        obj.ViewObject.Arrowsize = 2.2
        pairs.append((obj, expected))
    doc.recompute()
    for obj, expected in pairs:
        if abs(obj.getRawValue() - expected) > EPS:
            raise RuntimeError(f"Габарит {obj.Name} не совпал с геометрией.")
    return [obj.Name for obj, _ in pairs]


def leader_rows(points, candidates, end_x):
    """Ищет разнесённые выноски, которые не проходят через центр другой позиции."""
    def clearance(a, b, point):
        vx, vy = (b[0] - a[0], b[1] - a[1])
        q = ((point[0] - a[0]) * vx + (point[1] - a[1]) * vy) / (vx * vx + vy * vy)
        q = max(0, min(1, q))
        return hypot(a[0] + q * vx - point[0], a[1] + q * vy - point[1])
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    def crosses(a, b, c, d):
        return orient(a, b, c) * orient(a, b, d) < 0 and orient(c, d, a) * orient(c, d, b) < 0
    best, cost = None, float("inf")
    for group in combinations(sorted(candidates, reverse=True), len(points)):
        for rows in permutations(group) if len(points) <= 5 else (group,):
            target = [(end_x, y) for y in rows]
            score = sum(abs(a[1] - b[1]) for a, b in zip(points, target))
            if score >= cost:
                continue
            if any(clearance(a, b, p) < 2.2 for i, (a, b) in enumerate(zip(points, target))
                   for j, p in enumerate(points) if i != j):
                continue
            if any(crosses(points[i], target[i], points[j], target[j])
                   for i in range(len(points)) for j in range(i)):
                continue
            best, cost = rows, score
    return best


def mark_view(doc, page, top, geom):
    notes = runpy.run_path(str(Path(__file__).with_name("annotations.py")))
    d = geom["dimensions_mm"]
    scale = top.Scale
    anchors = {}
    for row in geom["features"]:
        anchors.setdefault(row["id"], (row["x"], row["y"]))
    color = (0.0, 0.0, 0.0)
    # Позиции отделены чистой полосой справа от вида. Если меток много,
    # координаты по нижнему левому углу остаются однозначным способом поиска.
    marks_drawn = False
    if anchors and len(anchors) <= 8:
        values = sorted(anchors.items(), key=lambda item: (-item[1][1], item[1][0]))
        right = d["length_x"] * scale / 2
        section = geom.get("section")
        cut_y = ((section["step_y_mm"] - geom["datum_step_mm"][1]) - d["length_y"] / 2) * scale if section else None
        candidates = [i * 7 for i in range(-5, 6)
                      if cut_y is None or not cut_y - 15 <= i * 7 <= cut_y + 5]
        points = [((x - d["length_x"] / 2) * scale, (y - d["length_y"] / 2) * scale)
                  for _, (x, y) in values]
        if take := leader_rows(points, candidates, right + 9):
            parts = []
            for (name, _), (dx, dy), target_y in zip(values, points, take):
                parts.append(
                    f'<path d="M {dx:.7f} {-dy:.7f} L {right + 9:.7f} {-target_y:.7f} H {right + 13:.7f}" '
                    'fill="none" stroke="#424242" stroke-width=".22"/>'
                    f'<circle cx="{dx:.7f}" cy="{-dy:.7f}" r=".55" fill="#222"/>'
                    f'<text x="{right + 15:.7f}" y="{-target_y+1:.7f}" fill="#222" '
                    f'font-family="DejaVu Sans" font-size="3.2">{name}</text>')
            # Точка, линия и подпись в одном SVG сохраняют взаимное положение.
            line = doc.addObject("TechDraw::DrawViewSymbol", "PositionMap")
            line.Symbol = ('<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="128mm" viewBox="-80 -64 160 128">'
                           + "".join(parts) + "</svg>")
            page.addView(line)
            line.ScaleType = "Custom"
            line.Scale = 1
            line.X, line.Y = top.X, top.Y
            line.setExpression("X", f"{top.Name}.X")
            line.setExpression("Y", f"{top.Name}.Y")
            marks_drawn = True
    dx, dy = -d["length_x"] * scale / 2, -d["length_y"] * scale / 2
    for name, value, x, y in (("PlanOrigin", "0", dx - 4.5, dy - 4.5),
                              ("PlanX", "X →", dx + 9, dy - 5.5),
                              ("PlanY", "Y ↑", dx - 8, dy + 8)):
        label = notes["add_text"](doc, page, name, value, top.X.Value + x, top.Y.Value + y, 2.9)
        label.TextColor = color
        label.setExpression("X", f"{top.Name}.X + ({x:.6f} mm)")
        label.setExpression("Y", f"{top.Name}.Y + ({y:.6f} mm)")
    return {"labeled_positions": marks_drawn, "position_count": len(anchors)}
