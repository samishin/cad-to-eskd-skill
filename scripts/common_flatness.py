"""Идеальные полосы для прямолинейных профилей, вытянутых на одном интервале Y."""

from straightness_window import q, strip_sq


def evaluate(pads, *, targets, zone, limit, span_y, shared_coordinates):
    """Каждая площадка описана парой (X,Z) концов; не оценка измеренных точек."""
    if zone not in ('individual', 'CZ') or q(limit) < 0 or q(span_y) <= 0:
        raise ValueError("CZ_DOMAIN: нужна область поля, её предел и общий размах по Y.")
    targets = tuple(targets)
    if not targets or len(set(targets)) != len(targets):
        raise ValueError("CZ_TARGETS: нет однозначного списка площадок.")
    if set(targets) != pads.keys() or (zone == 'CZ' and shared_coordinates is not True):
        return {"status": "unconfirmed", "reason": "Нет всех площадок в требуемой системе координат."}
    pts = []
    for key in targets:
        a, b = tuple(tuple(q(v) for v in point) for point in pads[key])
        if len(a) != 2 or len(b) != 2 or a == b:
            raise ValueError("CZ_PROFILE: нужны концы ненулевого профиля X,Z.")
        pts.extend((a, b))
    # Оболочка призм = оболочка профилей × интервал Y. Для единичной нормали
    # ширина не меньше w_xz*sqrt(1-ny²)+span_y*|ny| >= min(w_xz,span_y).
    # Нижняя граница достигается нормалью к профилю или чисто вдоль Y.
    width_sq = min(strip_sq(sorted(set(pts))), q(span_y)**2) if zone == 'CZ' else q(0)
    return {"status": "pass" if width_sq <= q(limit)**2 else "fail", "width_sq_mm2": width_sq}
