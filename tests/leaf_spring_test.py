"""Две правдоподобные силы не подтверждают правильную установку."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from leaf_spring_test import evaluate

REQ = {"designation": "учебный пластинчатый прижим", "revision": "A",
       "scheme_ref": "схема 1", "diagram_ref": "диаграмма 1",
       "clamp_x_um": 25_000, "load_x_um": 95_000, "probe_x_um": 95_000,
       "direction": "negative_y",
       "points": [{"deflection_um": 500, "force_mn": [11_000, 13_000]},
                  {"deflection_um": 1000, "force_mn": [22_500, 25_500]}]}


def sample(effective, clamp=25, *, crosshead=False):
    # Идеальная консоль только для подмен, не модель приёмки детали.
    stiffness = 3*205_000*20*2**3/12/(95-clamp)**3*effective
    forces = [round(1000*d/(1/stiffness + (.010 if crosshead else 0))) for d in (.5, 1)]
    return {**REQ, "clamp_x_um": clamp*1000, "method_ref": "синтетический метод",
            "unit": "um_mN", "channel": "crosshead" if crosshead else "specimen_relative_to_clamp",
            "points": [{"deflection_um": d, "force_bound_mn": [f-20, f+20]}
                       for d, f in zip((500, 1000), forces)]}


def run():
    good = sample(1)
    assert evaluate(REQ, good)["status"] == "within"
    weak = sample(.63)
    assert evaluate(REQ, weak)["status"] == "outside"
    false_pass = sample(.63, clamp=35)
    assert [r["force_bound_mn"] for r in false_pass["points"]] == [[11938, 11978], [23897, 23937]]
    assert evaluate(REQ, false_pass)["reason"] == "fixture_geometry"
    # Тест показывает, что одни числа действительно прошли бы.
    assert evaluate(REQ, false_pass | {"clamp_x_um": 25_000})["status"] == "within"
    crosshead = sample(1, crosshead=True)
    assert crosshead["points"][1]["force_bound_mn"] == [19274, 19314]
    assert evaluate(REQ, crosshead)["reason"] == "displacement_channel_or_measurement"

    border = sample(1)
    border["points"][0]["force_bound_mn"] = [10_990, 11_010]
    assert evaluate(REQ, border)["status"] == "inconclusive"
    for r in (good | {"points": good["points"][:1]},
              good | {"points": list(reversed(good["points"]))},
              good | {"direction": "positive_y"}, good | {"probe_x_um": 94_000},
              good | {"diagram_ref": "диаграмма 2"}, good | {"revision": "B"}):
        assert evaluate(REQ, r)["status"] == "not_established"
    assert not evaluate(REQ, good)["release_allowed"]
    print("PASS: силы, плечо, направление, канал прогиба и интервальная граница.")


if __name__ == "__main__":
    run()
