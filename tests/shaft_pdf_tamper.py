"""Проверка отрицательного PDF: на размер специально нанесена посторонняя линия."""
import json
from pathlib import Path
import runpy
import sys
import tempfile

import fitz

root = Path(sys.argv[1])
pdf = root / "drawing.pdf"
report = json.loads((root / "report.json").read_text(encoding="utf-8"))
verify = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/shaft_pdf.py"))["verify"]
assert verify(pdf, report["shaft"])["dimension_text_crossed_by_stroke"] is False
with tempfile.TemporaryDirectory() as tmp, fitz.open(pdf) as doc:
    page = doc[0]
    x0,y0,x1,y1,*_ = next(w for w in page.get_text("words") if w[4] == "⌀32")
    center_y = (y0+y1)/2
    page.draw_line((x0-4,center_y),(x1+4,center_y),width=.45,overlay=True)
    edited = Path(tmp)/"crossed.pdf"
    doc.save(edited)
    try:
        verify(edited, report["shaft"])
    except RuntimeError as err:
        assert "пересечено линией" in str(err), err
    else:
        raise AssertionError("Искусственное пересечение цифры линией не обнаружено.")
print("PASS: пересечение размерной надписи линией ловится в самом PDF.")
