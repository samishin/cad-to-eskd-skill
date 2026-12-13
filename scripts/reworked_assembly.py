"""Проверка двух растачиваемых проушин уже оформленной учебной сборки."""

from hashlib import sha256
from pathlib import Path

# Порог численного шума B-Rep, не допуск на размеры или минимальная зачистка.
LINEAR_EPS = 1e-7
VOLUME_EPS = 1e-6
Z_CENTER = 42
STATIONS = ((18, 30), (120, 132))
NOMINAL_RADIUS_MM = 15
PILOT_RADIUS_MM = 14.4
MAX_RADIUS_NM = 15010500  # нм: Ø30,021 / 2


def check(before_path, after_path, contract, documents):
    """Фиксированный учебный профиль, STEP в одной подтверждённой СК.

    documents — результат ручной сверки СБ/спецификации, не OCR. Геометрия
    проверяется отдельно; успешный статус не означает разрешения на выпуск.
    """
    import FreeCAD
    import Part

    def result(status, reason=None, **details):
        return dict(status=status, reason=reason, manufacturing_release_allowed=False, **details)

    stages = ("as_welded_with_pilots", "finish_bored_without_added_parts")
    designation = contract.get("blank_designation")
    revision = contract.get("revision")
    drawing = contract.get("drawing_designation")
    if (contract.get("blank_kind") != "assembly_unit"
            or contract.get("stages") != stages
            or contract.get("common_frame_verified") is not True
            or not all(isinstance(s, str) and s.strip() for s in (designation, revision, drawing))
            or designation == drawing):
        return result("unverified", "Не подтверждены тип заготовки, стадии, обозначения или единая СК.")

    paths = (Path(before_path), Path(after_path))
    try:
        hashes = tuple(sha256(p.read_bytes()).hexdigest() for p in paths)
    except OSError:
        return result("unverified", "Нет одного из STEP двух стадий.")
    if hashes != contract.get("step_sha256"):
        return result("unverified", "Не подтверждена привязка файлов к ревизии и стадиям.")
    if hashes[0] == hashes[1]:
        return result("mismatch", "Один STEP выдан за обе стадии.")

    # В пробе нет введённых, заменённых или снятых СЧ.
    # Числа и цели заданы автором учебной задачи, а не извлечены из STEP.
    expected_documents = {
        "drawing": (drawing, "СБ", revision),
        "assembly_rows": ((designation, 1),),
        "surfaces": (("left_bore", "основная", "Ø30 H7", 1.6),
                     ("right_bore", "основная", "Ø30 H7", 1.6)),
        "unchanged_outline": "тонкая",
        "shared_axis_yz_mm": (0, Z_CENTER),
        "pilot_is_repeated_operation": False,
    }
    if any(documents.get(k) is None for k in expected_documents):
        return result("unverified", "СБ или верхняя спецификация сверены не полностью.")
    if documents != expected_documents or documents["pilot_is_repeated_operation"] is not False:
        return result("mismatch", "Не совпали тип, состав, привязки или способ изображения в КД.")

    def bounds(bb):
        return (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)

    def close(a, b):
        return abs(a - b) <= LINEAR_EPS

    def bores(shape):
        out = {}
        for face in shape.Faces:
            cyl = face.Surface
            if not isinstance(cyl, Part.Cylinder):
                continue
            bb = face.BoundBox
            station = next((k for k in STATIONS if close(bb.XMin, k[0]) and close(bb.XMax, k[1])), None)
            if (station is None or station in out or not close(abs(cyl.Axis.x), 1)
                    or not close(cyl.Axis.y, 0) or not close(cyl.Axis.z, 0)
                    or not close(cyl.Center.z, Z_CENTER)):
                return None
            out[station] = (cyl.Center.y, cyl.Radius)
        if set(out) == set(STATIONS):
            return [out[k] for k in STATIONS]
        return None

    def vector(x, y, z):
        return FreeCAD.Vector(x, y, z)

    try:
        before, after = (Part.read(str(p)) for p in paths)
        if any(s.isNull() or not s.isValid() or len(s.Solids) != 1 for s in (before, after)):
            return result("unverified", "Нет корректного учебного тела в одном из STEP.")
        if any(not all(close(a, b) for a, b in zip(bounds(s.BoundBox), (0, -40, 0, 150, 40, 70)))
               for s in (before, after)):
            return result("unverified", "Габариты не совпадают с областью учебного профиля.")
        pilots, finals = bores(before), bores(after)
        if pilots is None or not all(close(r, PILOT_RADIUS_MM) for _, r in pilots):
            return result("mismatch", "В раннем состоянии нет двух заданных цилиндрических пилотов.")
        if finals is None or not all(close(y, 0) and close(r, NOMINAL_RADIUS_MM) for y, r in finals):
            return result("mismatch", "В чистовом STEP нет двух соосных номинальных цилиндров.")

        reserves = tuple(round(NOMINAL_RADIUS_MM - r - abs(y), 9) for y, r in pilots)
        # Максимум минимальной радиальной зачистки по двум параллельным пилотам.
        # Оптимум общей оси — середина крайних центров, ограниченная ±0,100 мм.
        # Это заданное одномерное окно пробы, а не допуск положения по ЕСКД.
        centers = [round(y * 1000000) for y, _ in pilots]
        if any(not close(y, n / 1000000) for (y, _), n in zip(pilots, centers)):
            return result("unverified", "Координаты пилота не совпали с сеткой учебной пробы.")
        best_center_twice = max(-200000, min(200000, max(centers) + min(centers)))
        best_margin_twice_nm = 2 * (MAX_RADIUS_NM - 14400000) - max(
            abs(2 * n - best_center_twice) for n in centers)

        added = []
        expected = before
        for start, end in STATIONS:
            origin = vector(start, -40, 0)
            zone = Part.makeBox(end - start, 80, 70, origin)
            cutter = Part.makeCylinder(NOMINAL_RADIUS_MM, end - start + 2, vector(start - 1, 0, Z_CENTER), vector(1, 0, 0))
            expected = expected.cut(cutter)
            added.append(after.common(zone).cut(before.common(zone)).Volume)
        if expected.isNull() or not expected.isValid():
            return result("unverified", "Не удалось пересчитать операцию снятия материала.")
        bilateral = expected.cut(after).Volume + after.cut(expected).Volume
        info = dict(nominal_reserves_mm=reserves, best_shared_axis_y_mm=best_center_twice / 2e6,
                    best_reserve_mm=best_margin_twice_nm / 2e6,
                    unsupported_material_mm3=tuple(added), bilateral_delta_mm3=bilateral)
        if any(v > VOLUME_EPS for v in added) or bilateral > VOLUME_EPS or min(reserves) <= 0:
            return result("mismatch", "Номинальная расточка не даёт чистовой STEP с полной зачисткой.", **info)
        return result("passed", **info)
    except (RuntimeError, ValueError, Part.OCCError):
        return result("unverified", "Не удалось проверить импорт или булеву разность.")
