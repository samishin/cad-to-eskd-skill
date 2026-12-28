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

# Проверяем не только векторную форму, но фактическую печать и графу 9.
U=72/25.4
profile=report["shaft"]
assert profile.get("axis_strokes"),"Нужен новый профиль осевых штрихов"
axis=profile["axis_strokes"]; cx,cy=axis["center_mm"]
a,b=next((cx+a,cx+b) for a,b in axis["segments_local_mm"] if b-a>5)
for mutation,expected in (("masked_axis","скрыт"),("extra_axis","адрес или число"),("bad_form9","графа 9"),("invented_org","графа 9"),("fit_space","пересечено линией")):
    with tempfile.TemporaryDirectory() as tmp,fitz.open(pdf) as doc:
        page=doc[0]
        if mutation=="masked_axis":
            page.draw_rect(fitz.Rect((a+.5)*U,(cy-.5)*U,(b-.5)*U,(cy+.5)*U),color=None,fill=(1,1,1),overlay=True)
        elif mutation=="extra_axis":
            page.draw_line(fitz.Point((a-.8)*U,cy*U),fitz.Point((a-.2)*U,cy*U),width=.24*U,overlay=True)
        elif mutation=="bad_form9":
            page.draw_line(fitz.Point(175*U,277*U),fitz.Point(175*U,292*U),width=.25*U)
        elif mutation=="invented_org":
            page.insert_text(fitz.Point(160*U,285*U),"Unknown organization",fontsize=2.2*U)
        else:
            words=page.get_text("words")
            one=next(w for w in words if w[4]=="⌀32"); two=next(w for w in words if w[4]=="h7")
            lo,hi=sorted([one,two],key=lambda w:w[1]);y=(lo[3]+hi[1])/2
            page.draw_line((min(one[0],two[0])-2,y),(max(one[2],two[2])+2,y),width=.25)
        edited=Path(tmp)/"bad.pdf";doc.save(edited)
        try:verify(edited,profile)
        except RuntimeError as err:assert expected in str(err),(mutation,str(err))
        else:raise AssertionError(mutation+" accepted")
    print("PASS:",mutation)
