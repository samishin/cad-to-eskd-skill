"""Точный артикул и рабочие поверхности важнее одинакового габарита."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from bearing_abutments import CATALOG, FEATURES, evaluate


def sample(maker, part, sizes):
    data = {"position": "поз. 3", "assembly_revision": "A", "manufacturer": maker, "part_number": part,
            "catalog_source": CATALOG[maker, part][-1], "linear_unit": "um",
            "bearing_envelope_um": [40_000, 80_000, 18_000], "section_targets": {}, "dimension_records": {}}
    for i, ((key, (ring, component, quantity)), (nom, tol)) in enumerate(zip(FEATURES.items(), sizes), 1):
        target = f"сечение А-А / выноска {i}"
        data["section_targets"][key] = {"target": target, "drawing_ref": f"деталь {component}",
                                         "drawing_revision": "A"}
        data["dimension_records"][key] = {
            "target": target, "position": data["position"], "assembly_revision": data["assembly_revision"],
            "ring": ring, "component": component, "quantity": quantity, "drawing_ref": f"деталь {component}",
            "drawing_revision": "A", "limit_basis": "drawing_limits", "limits_um": [nom-tol, nom+tol]}
    return data


def margins(r):
    assert not r["replacement_authorized"] and not r["release_allowed"]
    return {(c["feature"], c["limit_kind"]): c["margin_um"] for c in r["checks"]}


def run():
    base = [(46750, 50), (73250, 50), (850, 50), (850, 50)]
    shaft, bore = ("shaft_abutment", "minimum"), ("housing_abutment", "maximum")
    nsk = sample("NSK", "6208", base)
    skf = sample("SKF", "6208", base)
    assert nsk["dimension_records"] == skf["dimension_records"]
    n, s = evaluate(nsk), evaluate(skf)
    assert (n["status"], s["status"]) == ("within_published_limits", "drawing_limit_crosses_catalog")
    assert [margins(n)[k] for k in (shaft,bore)] == [200, 200]
    assert [margins(s)[k] for k in (shaft,bore)] == [-300, -300]
    assert not s["shaft_upper_documented"]
    assert evaluate(sample("SKF", "W 6208-2RS1", base))["status"] == "within_published_limits"
    risky = [(47050, 100), (72950, 100), (950, 100), (900, 80)]
    assert [margins(evaluate(sample("SKF", "6208", risky)))[k] for k in
            (shaft, bore, ("shaft_fillet", "maximum"))] == [-50, -50, -50]
    upper = [(50300, 100), (72800, 100), (900, 80), (900, 80)]
    for maker, part, value in (("NSK", "6208", 100), ("SKF", "W 6208-2RS1", -400)):
        assert margins(evaluate(sample(maker, part, upper)))["shaft_abutment", "maximum"] == value
    bad_r = base[:2] + [(1100, 0), base[-1]]
    assert margins(evaluate(sample("NSK", "6208", bad_r)))["shaft_fillet", "maximum"] == -100
    for changes in ({"manufacturer": ""}, {"part_number": "W 6208"}, {"catalog_source": skf["catalog_source"]},
                    {"linear_unit": "mm"}, {"assembly_revision": "B"}, {"bearing_envelope_um": [40,80,18]}):
        assert evaluate(nsk | changes)["status"] == "not_established"
    for key, value in (("target", "соседний уступ"), ("ring", "outer_ring"),
                       ("quantity", "ring_chamfer"), ("limit_basis", "nominal"), ("drawing_revision", "B")):
        changed = deepcopy(nsk)
        changed["dimension_records"]["shaft_abutment"][key] = value
        assert evaluate(changed)["status"] == "not_established"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "assembly.json"
        path.write_text(json.dumps(nsk), encoding="utf-8")
        answer = subprocess.check_output([sys.executable, ROOT/"scripts/bearing_abutments.py", path], cwd=tmp)
        assert json.loads(answer) == evaluate(nsk)
    print("PASS: каталог, точный артикул, границы поля, привязки и запуск из другой папки.")


if __name__ == "__main__":
    run()
