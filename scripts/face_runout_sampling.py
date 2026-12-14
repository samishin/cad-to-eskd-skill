"""Границы размаха для одной подтверждённой круговой траектории."""

from fractions import Fraction


def assess(requirement, report):
    """Величины в мм, углы в оборотах; только гарантированные границы ошибок."""
    result = {"state": "not_established", "release_allowed": False}
    keys = ("designation", "revision", "surface_id", "datum_axis", "path_diameter_mm")
    if (any(not requirement.get(k) for k in keys)
            or any(report.get(k) != requirement[k] for k in keys)
            or requirement.get("kind") != "circular_face_runout"
            or report.get("kind") != requirement["kind"]
            or not report.get("method_ref") or report.get("binding_verified") is not True):
        return result
    try:
        cap = Fraction(str(requirement["limit_mm"]))
        u = Fraction(str(report["point_error_bound_mm"]))
        rows = sorted((Fraction(str(t)), Fraction(str(z))) for t, z in report["samples"])
        if (cap <= 0 or u < 0 or len(rows) < 2 or not (0 <= rows[0][0] < rows[-1][0] < 1)
                or len({t for t, _ in rows}) != len(rows)):
            return result
        observed = max(z for _, z in rows) - min(z for _, z in rows)
        angles = [t for t, _ in rows]
        h = max(b - a for a, b in zip(angles, angles[1:] + [angles[0] + 1]))
        lower = max(Fraction(0), observed - 2*u)
        upper = None
        if report.get("slope_bound_ref"):
            slope = Fraction(str(report["slope_bound_mm_per_turn"]))
            if slope < 0:
                return result
            # Если сами отсчёты несовместимы с подтверждённой границей, не принимать.
            if any(abs(q[1]-p[1]) > slope*d + 2*u
                   for p,q,d in zip(rows, rows[1:]+rows[:1],
                                   [b-a for a,b in zip(angles,angles[1:]+[angles[0]+1])])):
                return result
            upper = observed + slope*h + 2*u
    except (TypeError, ValueError, ZeroDivisionError, KeyError):
        return result
    state = ("outside_limit" if lower > cap else "within_limit" if upper is not None
             and upper <= cap else "inconclusive")
    return {**result, "state": state, "observed_mm": float(observed),
            "lower_mm": float(lower), "upper_mm": None if upper is None else float(upper),
            "max_gap_turn": float(h)}
