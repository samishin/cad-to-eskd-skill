"""Проверка полей монтажных размеров, не разрешение на замену подшипника."""

import argparse
import json
from pathlib import Path

from stock_two_faces import integers, ref

# Мкм; дата сверки 2026-12-14. None означает не подтверждено этим источником.
CATALOG = {
    ("NSK", "6208"): (46_500, 50_500, 73_500, 1000,
        "https://www.nsk.com/my-en/engineering/products/bearings/ball-bearings/deep-groove-ball-bearings/single-row-deep-groove-ball-bearings/6208-apn.html"),
    ("SKF", "6208"): (47_000, None, 73_000, 1000,
        "https://www.skf.com/mx/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6208"),
    ("SKF", "W 6208-2RS1"): (46_500, 50_000, 73_500, 1000,
        "https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-W%206208-2RS1?Information=true"),
}

FEATURES = {
    "shaft_abutment": ("inner_ring", "shaft", "diameter"),
    "housing_abutment": ("outer_ring", "housing", "diameter"),
    "shaft_fillet": ("inner_ring", "shaft", "fillet_radius"),
    "housing_fillet": ("outer_ring", "housing", "fillet_radius"),
}


def evaluate(pack):
    """Сверяет заранее идентифицированные поверхности, не ищет их в PDF/STEP."""
    pos = pack.get("position")
    out = {"position": pos, "status": "not_established", "checks": [],
           "replacement_authorized": False, "release_allowed": False}
    if not ref(pos) or not ref(pack.get("assembly_revision")):
        return dict(out, reason="assembly_binding")
    maker, part = pack.get("manufacturer"), pack.get("part_number")
    if not all(ref(x) for x in (maker, part)):
        return dict(out, reason="exact_catalog_part_missing")
    spec = CATALOG.get((maker, part))
    if spec is None:
        return dict(out, reason="catalog_part_not_verified")
    low, high, housing, fillet, url = spec
    out.update(source=url, manufacturer=maker, part_number=part, catalog_checked="2026-12-14")
    if (pack.get("catalog_source") != url or pack.get("linear_unit") != "um"
            or pack.get("bearing_envelope_um") != [40_000, 80_000, 18_000]):
        return dict(out, reason="catalog_binding_units_or_envelope")
    declared, records = pack.get("section_targets"), pack.get("dimension_records")
    if (not all(isinstance(x, dict) and set(x) == set(FEATURES) for x in (declared, records))
            or not all(isinstance(x, dict) for x in records.values())):
        return dict(out, reason="section_targets")
    binding = ("target", "drawing_ref", "drawing_revision")
    if (not all(isinstance(x, dict) and all(ref(x.get(k)) for k in binding)
                for x in declared.values()) or len({x["target"] for x in declared.values()}) != len(FEATURES)):
        return dict(out, reason="section_targets")
    checks = []
    for key, (ring, component, quantity) in FEATURES.items():
        row = records[key]
        if (any(row.get(k) != declared[key][k] for k in binding) or row.get("position") != pos
                or row.get("assembly_revision") != pack["assembly_revision"]
                or (row.get("ring"), row.get("component"), row.get("quantity")) != (ring, component, quantity)
                or row.get("limit_basis") != "drawing_limits"):
            return dict(out, reason="feature_binding", feature=key)
        bounds = row.get("limits_um")
        if not integers(bounds, 2) or not 0 <= bounds[0] <= bounds[1]:
            return dict(out, reason="missing_limits", feature=key)
        lower, upper = ((low, high) if key == "shaft_abutment" else
                        (None, housing if key == "housing_abutment" else fillet))
        for kind, requirement, actual_end in (("minimum", lower, bounds[0]), ("maximum", upper, bounds[1])):
            if requirement is not None:
                margin = actual_end - requirement if kind == "minimum" else requirement - actual_end
                checks.append({"feature": key, "section_target": declared[key]["target"], "limit_kind": kind,
                               "limit_um": requirement, "drawing_end_um": actual_end, "margin_um": margin,
                               "drawing_ref": row["drawing_ref"], "drawing_revision": row["drawing_revision"]})
    return dict(out, checks=checks, shaft_upper_documented=high is not None,
                status="drawing_limit_crosses_catalog" if any(r["margin_um"] < 0 for r in checks)
                else "within_published_limits")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    arg = cli.parse_args()
    try:
        pack = json.loads(arg.input.read_text(encoding="utf-8"))
        if not isinstance(pack, dict):
            raise ValueError("Ожидается объект JSON.")
    except (OSError, ValueError) as error:
        cli.exit(2, f"{error}\n")
    print(json.dumps(evaluate(pack), ensure_ascii=False, indent=2))
