"""Учебный контроль Tr20×8(P4) LH–8e; не измерительный протокол ОТК."""

from collections.abc import Mapping

from multistart_thread import parse
from stock_two_faces import integers, ref

THREAD = parse("Tr20×8(P4) LH–8e", role="external")
LENGTH_UM = 24_000
TOLERANCE_UM = 335
# Удвоенный предел, чтобы сохранить 100,5 мкм без округления.
LIMIT_TWICE_UM = 3 * TOLERANCE_UM // 5
NOMINAL_UM = tuple(range(0, LENGTH_UM + 1, THREAD.pitch * 1000))


def _above_limit(axial_um):
    """Сравнение fₚ = e(2 + √3) с пределом для идеальных сторон 30°."""
    remainder = LIMIT_TWICE_UM - 4 * axial_um
    return remainder < 0 or 12 * axial_um**2 > remainder**2


def verify(requirement, record):
    """Одна синтетическая модель, одна осевая полуплоскость, семь пересечений."""
    out = {"scope": "synthetic_tr20_8_p4_lh_8e", "status": "not_established",
           "physical_fit_verified": False, "release_allowed": False}
    document = ("designation", "revision")
    if (not isinstance(requirement, Mapping)
            or not all(ref(requirement.get(k)) for k in document)):
        return {**out, "reason": "requirement"}
    if requirement.get("separate_control") is False:
        return {**out, "status": "not_requested"}
    if (requirement.get("separate_control") is not True
            or not ref(requirement.get("requirement_ref"))
            or requirement.get("thread") != THREAD
            or requirement.get("engagement_length_um") != LENGTH_UM):
        return {**out, "reason": "requirement_or_scope"}
    if (not isinstance(record, Mapping)
            or any(record.get(k) != requirement[k] for k in document)
            or record.get("requirement_ref") != requirement["requirement_ref"]
            or record.get("model") != "synthetic_constant_offset_ideal_30deg"
            or record.get("linear_unit") != "um"
            or not all(ref(record.get(k)) for k in ("registration_ref", "flank_ref", "window_ref"))):
        return {**out, "reason": "registration_or_model"}
    if record.get("nominal_positions_um") != list(NOMINAL_UM):
        return {**out, "reason": "control_window"}
    rows = record.get("starts")
    if (not isinstance(rows, (list, tuple)) or len(rows) != 2 or
            not all(isinstance(row, Mapping) for row in rows)):
        return {**out, "reason": "two_traces_required"}
    z = []
    for i, row in enumerate(rows):
        if (type(row.get("start")) is not int or row["start"] != i + 1
                or any(row.get(k) != record[k] for k in
                       ("registration_ref", "flank_ref", "window_ref"))
                or not integers(row.get("z_um"), 4 - i)):
            return {**out, "reason": "trace_registration_or_coverage"}
        z.append(row["z_um"])
    a, b = z
    hits = (a[0], b[0], a[1], b[1], a[2], b[2], a[3])
    nominal_p, nominal_h = THREAD.pitch * 1000, THREAD.lead * 1000
    intervals = [y - x for x, y in zip(hits, hits[1:])]
    if (min(intervals) <= 0 or
            any(y - x != nominal_h for trace in z for x, y in zip(trace, trace[1:]))):
        return {**out, "reason": "constant_lead_model_not_met"}
    # Диапазон накопленной невязки, не среднее соседних интервалов.
    residuals = [x - y for x, y in zip(hits, NOMINAL_UM)]
    span = max(residuals) - min(residuals)
    # Граница погрешности уже для разности/максимума, не для одной точки.
    error = record.get("span_error_bound_um")
    if type(error) is not int or error < 0:
        return {**out, "reason": "span_uncertainty"}
    lower, upper = max(0, span - error), span + error
    status = ("outside" if _above_limit(lower) else
              "inconclusive" if _above_limit(upper) else "within")
    return {**out, "status": status, "intervals_um": intervals,
            "mean_pitch_um": nominal_p, "span_um": span,
            "axial_bounds_um": (lower, upper), "diametral_limit_um": LIMIT_TWICE_UM / 2}
