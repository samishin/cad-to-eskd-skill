"""Два торца: проверка удаления временных центровых полостей, не выпуск КД."""

from collections.abc import Mapping
from stock_two_faces import integers, ref

ENDS = ("left_end", "right_end")


def _bound(x):
    return integers(x, 2) and 0 <= x[0] <= x[1]


def verify(requirement, process):
    """Целые мкм, гарантированные границы при полном плоском торцевании."""
    unverified = {"status": "not_established", "release_allowed": False}
    document = ("designation", "revision")
    if (not isinstance(requirement, Mapping)
            or not all(ref(requirement.get(k)) for k in (*document, "requirement_ref"))
            or requirement.get("finished_center_holes") != {e: "forbidden" for e in ENDS}):
        return {**unverified, "reason": "requirement"}
    if (not isinstance(process, Mapping)
            or any(process.get(k) != requirement[k] for k in document)
            or process.get("stage") != "before_final_facing"
            or process.get("model") != "full_planes_perpendicular_to_registered_axis"
            or not all(ref(process.get(k)) for k in ("registration_ref", "stock_id"))):
        return {**unverified, "reason": "registration_or_stage"}

    rows = process.get("ends")
    if not isinstance(rows, Mapping) or set(rows) != set(ENDS):
        return {**unverified, "reason": "two_local_bounds_required"}
    result = {}
    for end in ENDS:
        row = rows[end]
        if (not isinstance(row, Mapping)
                or row.get("face_id") != end
                or row.get("depth_origin_face") != end
                or row.get("removal_origin_face") != end):
            return {**unverified, "reason": "face_binding"}
        if (row.get("depth_kind") != "full_cavity_axial_max"
                or row.get("cut_kind") != "full_plane_local_removal"
                or not all(ref(row.get(k)) for k in ("depth_ref", "cut_ref"))):
            return {**unverified, "reason": "depth_or_cut_unconfirmed"}
        depth, removal = row.get("depth_um"), row.get("removal_um")
        if not (_bound(depth) and _bound(removal)):
            raise ValueError("CENTER_HOLE_INTERVAL: ожидаются границы в целых мкм.")
        lo, hi = removal[0]-depth[1], removal[1]-depth[0]
        state = "removed_with_positive_margin" if lo > 0 else "remaining" if hi < 0 else "not_established"
        result[end] = {"margin_um": [lo, hi], "status": state}
    states = {d["status"] for d in result.values()}
    overall = ("remaining_in_this_setup" if "remaining" in states else
               "removal_proved_for_model" if states == {"removed_with_positive_margin"}
               else "not_established")
    return {"status":overall, "ends":result, "release_allowed":False}
