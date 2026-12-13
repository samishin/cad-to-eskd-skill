"""Узкий контроль одного прямого установочного отверстия без пилота по п. 10.1.5."""

from math import pi

from release_guard import joint_feature


def check(stage, pilot_present, expected, parts, assembly_rows, operations, before, after, tool):
    """Имена тел, цилиндр и строки уже привязаны к ревизии и системе координат.

    Строки извлечены проверяющим из КД; функция не распознаёт PDF.
    before/after — STEP-тела плоских плит, нормаль +Z.
    tool — полный, уже сверенный с номиналом и привязкой вертикальный цилиндр.
    """
    if stage != "in_assembly_without_pilot" or pilot_present is not False:
        return {"status": "unverified", "reason": "Нет подтверждения обработки в сборке без пилота."}

    route = joint_feature(stage)

    def result(status, reason=None):
        out = {"status": status, "route": route, "requirement": dict(expected)}
        if reason is not None:
            out["reason"] = reason
        return out

    fields = ("feature", "document", "components", "diameter_limits_mm", "xy_mm",
              "quantity", "ra_um", "target")
    if (any(expected.get(k) is None for k in (*fields, "diameter_nominal_mm"))
            or expected["quantity"] != 1
            or not tool.isValid() or len(tool.Solids) != 1):
        return result("unverified", "Не подтверждены требования или геометрия цилиндра.")
    feature, document = expected["feature"], expected["document"]
    ids = set(expected["components"])
    if len(ids) < 2 or set(before) != ids or set(after) != ids or set(parts) != ids:
        return result("unverified", "Не связаны все экземпляры деталей в обоих состояниях.")

    relevant = [row for row in assembly_rows if row.get("feature") == feature]
    if (len(relevant) != 1 or any(relevant[0].get(k) != expected[k] for k in fields)
            or relevant[0].get("depicted") is not True):
        return result("mismatch", "На СБ нет единственной полной записи на нужной поверхности.")
    for row in parts.values():
        if type(row.get("depicted")) is not bool or type(row.get("technical_note")) is not bool:
            return result("unverified", "Не сверены изображение и ТТ отдельной детали.")
        if row["depicted"] or row["technical_note"]:
            return result("mismatch", "На детали продублировано изображение или указание в ТТ.")
    matches = [op for op in operations if op.get("feature") == feature]
    if matches != [{"feature": feature, "document": document, "stage": "assembly"}]:
        return result("mismatch", "В выходной ведомости не одна операция со ссылкой на СБ.")

    # Порог только для вычислительного шума контрольной геометрии, не допуск детали.
    epsilon = 1e-6
    footprint = tool.BoundBox
    nominal = expected["diameter_nominal_mm"]
    x, y = expected["xy_mm"]
    if (abs(footprint.XLength - nominal) > 1e-7
            or abs(footprint.YLength - nominal) > 1e-7
            or abs(footprint.Center.x - x) > 1e-7 or abs(footprint.Center.y - y) > 1e-7):
        return result("mismatch", "Номинальный цилиндр не совпал с размером или координатами.")
    section_area = pi * (nominal / 2) ** 2
    for component in sorted(ids):
        initial, final = before[component], after[component]
        if any(not x.isValid() or len(x.Solids) != 1 for x in (initial, final)):
            return result("unverified", "Некорректное STEP-тело в одном из состояний.")
        slab = initial.BoundBox
        if footprint.ZMin > slab.ZMin or footprint.ZMax < slab.ZMax:
            return result("unverified", "Цилиндр не охватывает толщину плиты по Z.")
        if abs(initial.common(tool).Volume - section_area * slab.ZLength) > epsilon:
            return result("mismatch", "В раннем состоянии цилиндр не заполнен материалом на всю толщину плиты.")
        candidate = initial.cut(tool)
        if candidate.cut(final).Volume + final.cut(candidate).Volume > epsilon:
            return result("mismatch", "Операция в сборке не объясняет изменение STEP.")

    return result("passed")
