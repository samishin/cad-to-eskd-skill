"""Одинаковая графа 5 не означает одинаковое происхождение массы."""

from collections import Counter
import json
from pathlib import Path
from subprocess import run
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from assembly_sheet import Sheet, U
from form1_layout import form1

FIELDS = {"designation": "СПУРВ.ТЕСТ", "name": "Плита", "material": "Сталь 45",
          "revision": "01", "scale": "1:1", "page_format": "А4"}
BASE = {"designation": FIELDS["designation"], "revision": "01", "drawing_kind": "part",
        "stage": "O1_or_later", "context_ref": "Условная КД той же версии",
        "display_unit": "кг", "decimal_places": 3}
WEIGHED = dict(BASE, source="weighed", weighing_ref="Условный протокол №1",
               weighed_value="784.8", weighed_unit="г")
CALC = dict(BASE, source="calculated", volume_mm3="100000", volume_ref="Условная модель",
            density_kg_m3="7850", density_ref="Учебные исходные данные")


def make(path, label="", moved=False):
    s = Sheet(path, 210, 297)
    s.rect(20, 5, 205, 292, .6)
    form1(s, **FIELDS, auxiliary=False, mass_display="" if moved else label)
    if moved:
        s.text(55, 247, label, 3.3)
    s.finish()


def run_check(path, contract, expected=None):
    f = path.parent/"mass.json"
    f.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
    args = [sys.executable, str(ROOT/"scripts/form1_layout.py"), str(path), "--mass-contract", str(f)]
    for key, value in FIELDS.items():
        args.extend(("--format" if key == "page_format" else "--"+key, value))
    result = run(args, capture_output=True, text=True)
    if expected is not None:
        assert result.returncode == 2 and result.stderr.startswith(expected+":"), result
    else:
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        assert not report["approval_checked"] and not report["mass"]["approval_checked"]
        assert "5" in report["fields_checked"]
        return report["mass"]


def masked(source, target, glyphs):
    with fitz.open(source) as doc:
        page = doc[0]
        before = page.get_text()
        clip = fitz.Rect(171*U, 258*U, 186*U, 271*U)
        chars = [ch for b in page.get_text("rawdict", clip=clip)["blocks"]
                 for line in b["lines"] for span in line["spans"] for ch in span["chars"]]
        for ch in chars:
            if ch["c"] in glyphs:
                page.draw_rect(fitz.Rect(ch["bbox"]), color=None, fill=(1,1,1), overlay=True)
        assert page.get_text() == before and any(ch["c"] in glyphs for ch in chars)
        doc.save(target)


def verify(folder):
    current, blank, grams, wrong, moved = (folder/f"{f}.pdf" for f in
                                         ("mass", "blank", "grams", "wrong", "moved"))
    make(current, "0,785")
    make(blank)
    make(grams, "784,8 г")
    make(wrong, "784,8")
    make(moved, "0,785", moved=True)
    nominal = run_check(current, WEIGHED)
    calculated = run_check(current, dict(CALC, stage="prototype"))
    assert nominal["display"] == calculated["display"] == "0,785"
    assert nominal["mass_kg"] == "0.7848" and calculated["mass_kg"] == "0.785000000"
    run_check(grams, dict(WEIGHED, display_unit="г", decimal_places=1))
    omit = dict(BASE, source="omission_allowed", drawing_kind="installation", stage=None)
    assert run_check(blank, omit)["display"] == ""
    run_check(blank, dict(BASE, stage="prototype", source="omission_allowed"))
    run_check(blank, dict(BASE, source="omission_allowed", exception="one_off", exception_ref="ТЗ"))
    exception = dict(CALC, exception="oversize", exception_ref="ТЗ", state_customer=True)
    run_check(current, dict(exception, customer_approval_ref="Согласование"))
    run_check(current, dict(exception, state_customer=False))

    mask, unit_mask = folder/"mask.pdf", folder/"unit-mask.pdf"
    masked(current, mask, "7")
    masked(grams, unit_mask, "г")
    with fitz.open(current) as a, fitz.open(moved) as b:
        assert Counter(w[4] for w in a[0].get_text("words")) == Counter(w[4] for w in b[0].get_text("words"))

    for sheet, contract, rule in (
        (current, CALC, "MASS_SOURCE"),
        (current, dict(WEIGHED, source="cad_property"), "MASS_SOURCE"),
        (current, dict(WEIGHED, stage=None), "MASS_CONTEXT"),
        (current, dict(WEIGHED, revision="02"), "MASS_BINDING"),
        (current, dict(WEIGHED, weighing_ref=" "), "MASS_SOURCE"),
        (current, exception, "MASS_EXCEPTION"),
        (current, dict(exception, state_customer="нет"), "MASS_EXCEPTION"),
        (blank, dict(omit, drawing_kind="part", stage="O1_or_later"), "MASS_REQUIRED"),
        (blank, dict(omit, drawing_kind="assembly", stage="prototype"), "MASS_REQUIRED"),
        (current, omit, "PDF_FORM1_MASS"),
        (blank, WEIGHED, "PDF_FORM1_MASS"),
        (wrong, dict(WEIGHED, display_unit="г", decimal_places=1), "PDF_FORM1_MASS"),
        (moved, WEIGHED, "PDF_FORM1_MASS"),
        (mask, WEIGHED, "PDF_FORM1_MASS"),
        (unit_mask, dict(WEIGHED, display_unit="г", decimal_places=1), "PDF_FORM1_MASS"),
    ):
        run_check(sheet, contract, rule)
    print("PASS: графа 5: 8 положительных случаев, 15 подмен отклонены; 0,785 не доказывает взвешивание.")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        target.mkdir(parents=True, exist_ok=True)
        verify(target)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            verify(Path(tmp))
