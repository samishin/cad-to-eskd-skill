"""Векторный знак общего вида и выноска без назначения способа обработки."""
import math
from pathlib import Path
import runpy


def add_surface_mark(doc, page, section, name, feature, parameter, value, start, end, radius, vertical):
    # Наконечник в середине подтверждённой образующей, а не в вершине ступеньки.
    ux = (start + end) / 2
    uy = radius * vertical
    side = 1 if end > start else -1
    # Первый отрезок остаётся в полости до выхода за торец, затем выноска
    # уходит от размерного текста. У нижней выноски полка ниже разреза.
    rx, ry = side * (abs(end - ux) * section.Scale + 3), vertical * 3
    ex, ey = side * max(23, abs(rx) + 4), -10 if vertical > 0 else 23
    shelf_x = ex if side > 0 else ex - 24
    short_x = shelf_x + 2.1
    tip_x = section.X.Value + ux * section.Scale
    if not (21 <= tip_x + min(shelf_x, ex) and tip_x + shelf_x + 26 <= 131):
        raise ValueError("Обозначение шероховатости не помещается в проверенную зону разреза А4.")
    length = math.hypot(rx, ry)
    vx, vy = rx / length, ry / length
    arrow = " ".join(f"{2.8 * vx + sign * .55 * vy:.4f} {2.8 * vy - sign * .55 * vx:.4f}"
                     for sign in (-1, 1))
    number = f"{value:g}".replace(".", ",")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="116mm" height="76mm" viewBox="-58 -38 116 76">
      <g fill="none" stroke="#181818" stroke-width="0.35" stroke-linejoin="round">
        <path d="M0 0 L{rx} {ry} L{ex} {ey} M{shelf_x} {ey} h24"/>
        <path d="M{short_x-1.6} {ey-3} l1.6 3 l4.15 -7.19"/>
      </g>
      <path d="M0 0 L{arrow} Z" fill="#181818"/>
    </svg>'''
    mark = doc.addObject("TechDraw::DrawViewSymbol", name)
    mark.Label = f"{parameter} {number} · {feature}"
    mark.Symbol = svg
    page.addView(mark)
    mark.ScaleType = "Custom"
    mark.Scale = 1
    mark.X = section.X.Value + ux * section.Scale
    mark.Y = section.Y.Value + uy * section.Scale
    mark.setExpression("X", f"{section.Name}.X + ({ux:.8g} mm) * {section.Name}.Scale")
    mark.setExpression("Y", f"{section.Name}.Y + ({uy:.8g} mm) * {section.Name}.Scale")
    add_text = runpy.run_path(str(Path(__file__).with_name("annotations.py")))["add_text"]
    dx, dy = shelf_x + 16, -ey + 4.2
    text = add_text(doc, page, name + "Text", f"{parameter} {number}", mark.X.Value + dx,
                    mark.Y.Value + dy, 3, f"{parameter} {number}")
    text.setExpression("X", f"{section.Name}.X + ({ux:.8g} mm) * {section.Name}.Scale + ({dx:.8g} mm)")
    text.setExpression("Y", f"{section.Name}.Y + ({uy:.8g} mm) * {section.Name}.Scale + ({dy:.8g} mm)")
    return {"feature": feature, "parameter": parameter, "value_um": value, "tip_in_view_mm": [ux, uy]}
