"""Номиналы и проверенные требования для простой втулки с одной расточкой."""
import math
import re
import runpy
from pathlib import Path


def requirements(data):
    keys = {"source", "designation", "title", "material", "bore_fit", "bore_ra_um", "counterbore_rz_um", "step_sha256", "requirements", "shaft_fits", "shaft_general_tolerances", "housing_roughness", "housing_notes", "housing_detail_section", "housing_detail_requirements", "housing_section_diameter_pm_mm"}
    if not isinstance(data, dict) or set(data) - keys:
        raise ValueError("В JSON требований неизвестные поля или не объект.")
    for key in ("source", "designation", "title", "material"):
        if key in data and (
            not isinstance(data[key], str)
            or not data[key].strip()
            or len(data[key]) > 36
            or not data[key].isprintable()
        ):
            raise ValueError(f"{key}: нужна непустая строка до 36 символов без переносов.")
    if any(key in data for key in (keys - {"source"})) and not data.get("source"):
        raise ValueError("Для указанных требований нужен источник (source).")
    if "bore_fit" in data and (
        not isinstance(data["bore_fit"], str) or not re.fullmatch(r"H(?:[5-9]|1[0-4])", data["bore_fit"])
    ):
        raise ValueError("bore_fit: пока поддерживаются только поля допуска отверстия H5–H14.")
    for key in ("bore_ra_um", "counterbore_rz_um"):
        if key in data:
            value = data[key]
            if type(value) not in (int, float) or not 0 < value <= 100 or not math.isfinite(value):
                raise ValueError(f"{key}: ожидается положительное число до 100 мкм.")
    if "step_sha256" in data and (
        not isinstance(data["step_sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", data["step_sha256"])
    ):
        raise ValueError("step_sha256: ожидается 64 строчных шестнадцатеричных знака.")
    if "requirements" in data:
        rows = data["requirements"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 68:
            raise ValueError("requirements: нужен список из 1–68 требований.")
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {"target", "text"}
                or not isinstance(row["target"], str) or not re.fullmatch(r"general|P[1-9][0-9]*\.[1-9][0-9]*", row["target"])
                or not isinstance(row["text"], str) or not 1 <= len(row["text"].strip()) <= 80 or not row["text"].isprintable()):
                raise ValueError("Каждому требованию нужны target (general или P1.1) и текст до 80 символов.")
        data = {**data, "requirements": [{**row, "text": row["text"].strip()} for row in rows]}
    if "shaft_fits" in data:
        fits = data["shaft_fits"]
        if (not isinstance(fits, dict) or not fits or len(fits) > 8 or any(
            not re.fullmatch(r"D[1-8]", ident) or not isinstance(value, str) or
            not re.fullmatch(r"(?:d|e|f|g|h|js|k|m|n|p|r|s|t|u)(?:[5-9]|1[0-4])", value)
            for ident, value in fits.items()
        )):
            raise ValueError("shaft_fits: ожидаются поля допуска внешней поверхности, например D1: h7, а не H7.")
    if "housing_roughness" in data:
        rows=data["housing_roughness"]
        if not isinstance(rows,list) or not 1<=len(rows)<=2:
            raise ValueError("housing_roughness: нужен список из 1–2 требований.")
        seen=set()
        for row in rows:
            if (not isinstance(row,dict) or set(row)!={"hole","parameter","value_um"} or type(row["hole"]) is not int
                or not 1<=row["hole"]<=24 or row["hole"] in seen or row["parameter"] not in ("Ra","Rz")
                or type(row["value_um"]) not in (int,float) or not math.isfinite(row["value_um"])
                or not 0<row["value_um"]<=100):
                raise ValueError("Шероховатость: уникальный номер канала, Ra или Rz и число в мкм.")
            seen.add(row["hole"])
    if "housing_notes" in data:
        rows=data["housing_notes"]
        if not isinstance(rows,list) or not 1<=len(rows)<=5 or any(
            not isinstance(row,str) or not 1<=len(row.strip())<=76 or not row.isprintable() for row in rows
        ):
            raise ValueError("housing_notes: от 1 до 5 строк требований до 76 символов.")
        data={**data,"housing_notes":[row.strip() for row in rows]}
    return {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}


def build_dimensions(doc, page, section, solid, section_y, declared):
    import Part

    def close(a, b):
        return math.isclose(a, b, rel_tol=0, abs_tol=1e-5)

    surfaces = [f.Surface for f in solid.Faces]
    cylinders = [s for s in surfaces if isinstance(s, Part.Cylinder)]
    if (len(cylinders) != 3 or len(surfaces) != 6
        or any(not isinstance(s, (Part.Cylinder, Part.Plane)) for s in surfaces)
        or any(not close(abs(s.Axis.x), 1) or not close(s.Center.y, section_y)
               or not close(s.Center.z, cylinders[0].Center.z) for s in cylinders)):
        raise ValueError("Авторазмеры: нужна соосная втулка вдоль X с одной расточкой, без фасок; плоскость Y проходит через ось.")
    outer, recess, bore = sorted((s.Radius for s in cylinders), reverse=True)
    if not outer > recess > bore > 0:
        raise ValueError("Авторазмеры: наружная, проходная и расточная поверхности не различаются.")
    vertices = [section.getVertexByIndex(i).Point for i in range(len(section.getVisibleVertexes()))]
    xs = sorted({round(p.x, 6) for p in vertices})
    if len(vertices) != 12 or len(xs) != 3:
        raise ValueError("Авторазмеры: проекция не соответствует простой втулке.")
    left, step, right = xs
    length = right - left
    if not close(length, solid.BoundBox.XLength):
        raise ValueError("Длина проекции не совпала с геометрией CAD.")

    def ref(x, y, optional=False):
        candidates = [i for i, p in enumerate(vertices) if close(p.x, x) and close(p.y, y)]
        if len(candidates) == 1:
            return f"Vertex{candidates[0]}"
        if optional and not candidates:
            return None
        raise ValueError("Размер не имеет однозначной привязки в разрезе.")

    datum_left = ref(left, recess, optional=True) is not None
    recess_end, bore_end = (left, right) if datum_left else (right, left)
    depth = abs(step - recess_end)
    scale = page.Scale
    if not 12 <= length * scale <= 55 or not 30 <= outer * 2 * scale <= 58:
        raise ValueError("Размеры не помещаются в проверенный диапазон компоновки втулки на A4.")
    specs = (
        ("OverallLength", "DistanceX", (left, outer), (right, outer), length, 0, outer * scale + 18, "%.3w"),
        ("CounterboreDepth", "DistanceX", (recess_end, recess), (step, recess), depth,
         (-1 if datum_left else 1) * (length * scale / 2 + 11), outer * scale + 8, "%.3w"),
        ("OuterDiameter", "DistanceY", (left, -outer), (left, outer), 2 * outer,
         -length * scale / 2 - 25, 0, "⌀%.3w"),
        ("CounterboreDiameter", "DistanceY", (recess_end, -recess), (recess_end, recess), 2 * recess,
         -length * scale / 2 - 11 if datum_left else length * scale / 2 + 11, 0, "⌀%.3w"),
        ("BoreDiameter", "DistanceY", (bore_end, -bore), (bore_end, bore), 2 * bore,
         length * scale / 2 + 11 if datum_left else -length * scale / 2 - 11,
         -bore * scale - 7 if "bore_ra_um" in declared else 0,
         "⌀%.3w" + (" " + declared["bore_fit"] if "bore_fit" in declared else "")),
    )
    out = {}
    objects = []
    for name, kind, a, b, value, x, y, fmt in specs:
        references = (ref(*a), ref(*b))
        dim = doc.addObject("TechDraw::DrawViewDimension", name)
        dim.Type = kind
        dim.References2D = [(section, references)]
        page.addView(dim)
        dim.X, dim.Y = x, y
        dim.FormatSpec = fmt
        dim.ViewObject.Font = "DejaVu Sans"
        dim.ViewObject.Fontsize = 3.5
        dim.ViewObject.Arrowsize = 2.5
        objects.append((dim, value))
        out[name] = round(value, 6)
    doc.recompute()
    for dim, value in objects:
        if not close(dim.getRawValue(), value):
            raise RuntimeError(f"Размер {dim.Name} не совпал с геометрией CAD.")

    mark_at = runpy.run_path(str(Path(__file__).with_name("finish.py")))["add_surface_mark"]
    marks = []
    for field, name, feature, parameter, end, radius, vertical in (
        ("bore_ra_um", "BoreRoughness", "through_bore", "Ra", bore_end, bore, 1),
        ("counterbore_rz_um", "CounterboreRoughness", "counterbore_wall", "Rz", recess_end, recess, -1),
    ):
        if field in declared:
            ref(step, vertical * radius)
            ref(end, vertical * radius)
            marks.append(mark_at(doc, page, section, name, feature, parameter, declared[field],
                                 step, end, radius, vertical))
            # TechDraw alignment can snap a new SVG to a coincident axis
            # symbol in another view. Lock only this profile's linked mark,
            # to prevent accidental movement; its existing expressions remain.
            symbol=doc.getObject(name)
            symbol.LockPosition=True
    doc.recompute()
    return {"nominals_mm": out, "counterbore_end": "xmin" if datum_left else "xmax", "surface_marks": marks}


def add_end_centerlines(doc, page, view, profile):
    """Native position-linked vector strokes, not the coloured UI axis flags."""
    # The validated profile gives the outside diameter and a circular end view.
    # Work in physical paper millimetres, extending three mm beyond the outline.
    r = profile["nominals_mm"]["OuterDiameter"] * view.Scale / 2
    from centerlines import center_segments
    half = r + 3
    lines = (center_segments((-half, 0), (half, 0), anchors=((0, 0),)),
             center_segments((0, -half), (0, half), anchors=((0, 0),)))
    path = " ".join(f"M {1.067*a[0]:.6f} {1.067*a[1]:.6f} L {1.067*b[0]:.6f} {1.067*b[1]:.6f}"
                    for axis in lines for a,b in axis)
    sym = doc.addObject("TechDraw::DrawViewSymbol", "BushingEndAxes")
    sym.Label = "Центровые линии торцевого вида"
    # The measured scale of the native SVG (Custom 1) is 0.9373.
    # Compensate path lengths and stroke width, not the view position.
    sym.Symbol = ('<svg xmlns="http://www.w3.org/2000/svg" width="70mm" height="70mm" viewBox="-35 -35 70 70">'
                  f'<path d="{path}" fill="none" stroke="#181818" stroke-width=".267"/></svg>')
    page.addView(sym)
    sym.ScaleType, sym.Scale = "Custom", 1
    sym.X, sym.Y = view.X, view.Y
    sym.setExpression("X", f"{view.Name}.X")
    sym.setExpression("Y", f"{view.Name}.Y")
    sym.LockPosition=True
    doc.recompute()
    return {"view": view.Name, "center_page_mm_top": [view.X.Value,297-view.Y.Value],
            "outer_radius_paper_mm":r,"centerline_half_length_paper_mm":half,
            "paper_segments":lines, "view_scale":view.Scale,
            "representation":"native_position_linked_svg_strokes"}
