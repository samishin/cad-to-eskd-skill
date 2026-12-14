"""Проверка двух силовых точек только после сверки схемы и канала прогиба."""

from stock_two_faces import integers, ref


def evaluate(contract, report):
    """Целые мкм и мН; входные интервалы уже включают погрешность метода."""
    out = {"status": "not_established", "release_allowed": False}
    ids = ("designation", "revision", "scheme_ref", "diagram_ref")
    if not all(ref(contract.get(k)) and report.get(k) == contract[k] for k in ids):
        return dict(out, reason="document_binding")
    positions = ("clamp_x_um", "load_x_um", "probe_x_um")
    if (not all(type(contract.get(k)) is int and type(report.get(k)) is int
                and report[k] == contract[k] for k in positions)
            or contract["load_x_um"] <= contract["clamp_x_um"]
            or contract["probe_x_um"] != contract["load_x_um"]
            or contract.get("direction") not in ("positive_y", "negative_y")
            or report.get("direction") != contract["direction"]):
        return dict(out, reason="fixture_geometry")
    if (report.get("channel") != "specimen_relative_to_clamp"
            or report.get("unit") != "um_mN"
            or not ref(report.get("method_ref"))):
        return dict(out, reason="displacement_channel_or_measurement")
    limits, measured = contract.get("points"), report.get("points")
    if not all(isinstance(x, list) and len(x) == 2 for x in (limits, measured)):
        return dict(out, reason="two_distinct_points_required")
    rows = []
    previous = 0
    for target, sample in zip(limits, measured):
        if not all(isinstance(x, dict) for x in (target, sample)):
            return dict(out, reason="invalid_point")
        d = target.get("deflection_um")
        spec, actual = target.get("force_mn"), sample.get("force_bound_mn")
        if (type(d) is not int or d <= previous or
                type(sample.get("deflection_um")) is not int or sample["deflection_um"] != d
                or not all(integers(x, 2) and 0 <= x[0] <= x[1] for x in (spec, actual))):
            return dict(out, reason="point_binding_or_interval")
        previous = d
        verdict = ("within" if spec[0] <= actual[0] <= actual[1] <= spec[1] else
                   "outside" if actual[1] < spec[0] or actual[0] > spec[1] else "inconclusive")
        rows.append({"deflection_um": d, "status": verdict})
    marks = {r["status"] for r in rows}
    return dict(out, points=rows, status=("outside" if "outside" in marks else
                "inconclusive" if "inconclusive" in marks else "within"))
