"""Одинаковые габариты, разное положение готового пояска в заготовке."""

from copy import deepcopy
from math import cos, hypot, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from casting_split import evaluate, limits

REQ = {"designation": "учебная отливка", "revision": "A", "zone_ref": "наружный поясок",
       "split_ref": "МФ", "standard": "ГОСТ Р 53464-2009", "casting_class": 8,
       "coverage": "complete_for_split", "machining_datum_ref": "обработочная ось",
       "raw_diameter_limits_nm": [79_300_000, 80_700_000], "finished_radius_nm": 39_200_000,
       "walls": [{"id": name, "thickness_nm": size, "meets_split": meets,
                  "split_ref": "МФ", "evidence_ref": f"разрез {name}"}
                 for name, size, meets in (("стенка 12", 12_000_000, True),
                                           ("стенка 8", 8_000_000, False))]}


def sample(a, b, error=0):
    return {**{k: REQ[k] for k in ("designation", "revision", "zone_ref", "split_ref")},
            "blank_id": "синтетическая заготовка N1", "frame_ref": REQ["machining_datum_ref"],
            "frame_kind": "fixed_not_fitted_to_blank", "unit": "nm",
            "model": "synthetic_two_equal_half_cylinders",
            "centers_nm": [[a-error, a+error], [b-error, b+error]]}


def run():
    assert limits(REQ) == {"walls": ["стенка 12"], "thickness_nm": 12_000_000,
                           "diametral_limit_nm": 900_000}
    for centers, verdicts, margin in (
        ((-212_500, 212_500), ("within", "within", "contains_nominal"), 587_500),
        ((587_500, 1_012_500), ("within", "within", "breakthrough"), -212_500),
        ((-262_500, 262_500), ("within", "outside", "contains_nominal"), 537_500),
    ):
        result = evaluate(REQ, sample(*centers))
        assert tuple(result[k] for k in ("diameter", "split", "stock")) == verdicts
        assert result["radial_margin_nm"] == [margin, margin]
        assert not result["release_allowed"]
        # Независимая точечная проверка огибающей дуг: экстремумы в торцах дуг.
        radius = min(hypot(c + 40_000_000*cos(pi*(i/180+j)),
                           40_000_000*sin(pi*(i/180+j)))
                     for j, c in enumerate(centers) for i in range(181))
        assert abs(radius - 39_200_000 - margin) < .01
    a = evaluate(REQ, sample(-212_500, 212_500))
    b = evaluate(REQ, sample(587_500, 1_012_500))
    assert a["observed_diameter_extremes_nm"] == b["observed_diameter_extremes_nm"]
    assert a["diametral_shift_nm"] == b["diametral_shift_nm"] == [850_000]*2
    assert evaluate(REQ, sample(-225_000, 225_000, 5000))["split"] == "inconclusive"
    assert evaluate(REQ, sample(-225_000, 225_000))["split"] == "within"
    assert evaluate(REQ, sample(-212_500, 212_500) | {"frame_kind": "fitted"})["stock"] == "not_established"
    unknown = deepcopy(REQ)
    unknown["walls"][1]["meets_split"] = None
    r = evaluate(unknown, sample(-212_500, 212_500))
    assert (r["split"], r["diameter"]) == ("not_established", "within")
    assert evaluate(REQ, sample(0, 0) | {"split_ref": "иной разъём"})["diameter"] == "not_established"
    assert evaluate(REQ, sample(0, 0) | {"unit": "mm"})["split"] == "not_established"
    print("PASS: габарит, разъём и запас; потеря связи, смена базы и границы.")


if __name__ == "__main__":
    run()
