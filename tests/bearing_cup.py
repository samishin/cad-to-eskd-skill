"""Приёмка закрытой формы и смещения зоны на собственном А2."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from bearing_cup_sheet import drawing,verify
from verify_corpus import checked,digest

manifest=json.loads((root/"examples/corpus-v1.json").read_text())
row,=[r for r in manifest["sheets"] if r["id"]=="СПУРВ.0018"]
single={**manifest,"sheets":[row]}
lib=Path(sys.argv[1])
assert checked(single,root,lib,"/usr/bin/python3")["verified_training_sheets"]==1
g=json.loads(subprocess.check_output(["/usr/bin/python3",str(root/"scripts/bearing_cup_geometry.py"),
             str(root/row["step"]),"--freecad-lib",str(lib)],text=True))
assert g["gap_mm3"]==[0,0]
def words(pdf):
    with fitz.open(pdf) as doc:
        return Counter(w[4] for w in doc[0].get_text("words"))

with tempfile.TemporaryDirectory() as td:
    out=Path(td)
    a,b=out/"correct.pdf",out/"wrong-zone.pdf"
    meta=drawing(a,g)
    assert digest(a)==row["pdf_sha256"] and verify(a,g,meta)["labels_checked"]>=30
    drawing(b,g,shift=True)
    assert words(a)==words(b)
    try:verify(b,g,meta)
    except ValueError as exc:
        finding=json.loads(str(exc))
        assert finding["rule"]=="PDF_TREATMENT_ZONE" and finding["surface"]=="seat_inner_before_groove"
    else:raise AssertionError("Схема с цементацией соседней ступени принята.")
    wrong_form=out/"wrong-form.pdf"
    with patch("bearing_cup_sheet.form1",return_value=None):
        drawing(wrong_form,g)
    try:verify(wrong_form,g,meta)
    except ValueError as exc:
        assert "185×55" in str(exc)
    else:raise AssertionError("Лист без граф основной надписи принят.")
    for flag,rule in (("wrong_face","PDF_GDT_TARGET"),("wrong_datum","PDF_DATUM_TARGET")):
        mutant=out/(flag+".pdf")
        drawing(mutant,g,**{flag:True})
        assert words(a)==words(mutant)
        try:
            verify(mutant,g,meta)
        except ValueError as exc:
            assert str(exc).startswith(rule+":"), str(exc)
        else:
            raise AssertionError(f"Векторная подмена {flag} принята.")

# Две идеальные параллельные оси: диаметр отверстия и ориентация
# переднего торца одинаковы. Только отдельное требование к оси их различает.
from decimal import Decimal
limit=Decimal("0.08")  # Только учебная цилиндрическая зона, не ТТ листа.
assert 2*Decimal("0.00") <= limit < 2*Decimal("0.06")
print("PASS: А2 совпал; подмена зоны цементации, торца допуска и базы отклонена.")
