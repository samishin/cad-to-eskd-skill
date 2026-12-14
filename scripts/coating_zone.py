"""Проверка местной толщины в явной зоне КД, не правила исключения ГОСТ."""

from collections.abc import Mapping


def _text(record, field):
    value = record.get(field)
    return isinstance(value, str) and bool(value.strip())


def check_local_thickness(requirement, observation):
    """Целые мкм. Проверяется один участок измерения, не вся зона и не партия."""
    result = {"state": "not_established", "reason": "missing_requirement",
              "interval_um": None, "release_allowed": False}
    keys = ("designation", "revision", "surface_id", "entry_face_id", "layer_id")
    if (not isinstance(requirement, Mapping)
            or not all(_text(requirement, k) for k in (*keys, "requirement_ref"))
            or requirement.get("stage") != "after"
            or requirement.get("decision_rule") != "closed_interval"):
        return result
    start, stop, minimum = (requirement.get(k) for k in
                           ("start_depth_um", "end_depth_um", "min_thickness_um"))
    if (any(type(v) is not int for v in (start, stop, minimum))
            or not 0 <= start < stop or minimum <= 0):
        return result

    result["reason"] = "missing_local_measurement"
    if not isinstance(observation, Mapping):
        return result
    if (observation.get("quantity") != "coating_thickness"
            or observation.get("stage") != requirement["stage"]
            or not all(observation.get(k) == requirement[k] for k in keys)):
        return {**result, "reason": "wrong_quantity_or_binding"}

    lo, hi = (observation.get(k) for k in ("footprint_start_um", "footprint_end_um"))
    if any(type(v) is not int for v in (lo, hi)) or not start <= lo <= hi <= stop:
        return {**result, "reason": "outside_required_zone"}

    if (observation.get("method_suitable_for_location") is not True
            or not all(_text(observation, k) for k in ("method_ref", "record_ref", "specimen_id"))
            or observation.get("is_expanded_uncertainty") is not True):
        return {**result, "reason": "method_or_uncertainty_unconfirmed"}
    thickness, u = (observation.get(k) for k in ("thickness_um", "uncertainty_um"))
    if any(type(v) is not int or v < 0 for v in (thickness, u)):
        return {**result, "reason": "invalid_measurement"}

    lower, upper = thickness - u, thickness + u
    if lower >= minimum:
        state = "local_conforms_by_interval"
    elif upper < minimum:
        state = "local_does_not_conform_by_interval"
    else:
        state = "local_inconclusive_interval"
    return {**result, "state": state, "reason": None, "interval_um": (lower, upper)}
