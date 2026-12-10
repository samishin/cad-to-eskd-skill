"""Проверка фактического рендера разреза для эталонного корпуса."""
from pathlib import Path
import sys
import tempfile

import fitz


def dark_ratio(page, x_mm, y_mm, half_mm):
    factor=72/25.4
    bounds=fitz.Rect(*[factor*k for k in (x_mm-half_mm,y_mm-half_mm,x_mm+half_mm,y_mm+half_mm)])
    gray=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,clip=bounds,alpha=False)
    return sum(c<160 for c in gray.samples)/(gray.width*gray.height)


def verify(pdf):
    with fitz.open(pdf) as doc:
        page=doc[5]
        for x,y,half in ((100,118,2.1),(117.5,145,1.3)):
            if dark_ratio(page,x,y,half)>.06:
                raise ValueError("Полость на разрезе не осталась светлой.")
        if not .012<dark_ratio(page,90,85,5)<.44:
            raise ValueError("Металл на разрезе не заштрихован или залит.")

pdf=Path(sys.argv[1])
verify(pdf)
with tempfile.TemporaryDirectory() as work, fitz.open(pdf) as doc:
    factor=72/25.4
    page=doc[5]
    page.draw_rect(fitz.Rect(*(factor*n for n in (94,112,106,124))),color=None,fill=(0,0,0),overlay=True)
    target=Path(work)/"invalid-fill.pdf"
    doc.save(target)
    try:
        verify(target)
    except ValueError as exc:
        assert "Полость" in str(exc)
    else:
        raise AssertionError("Тёмная заливка в полости не обнаружена.")
print("PASS: на разрезе металл заштрихован, оба канала светлые; ложная заливка выявляется.")
if len(sys.argv)>2:
    with fitz.open(pdf) as joined, fitz.open(sys.argv[2]) as separated:
        a=dark_ratio(joined[5],117.5,132,1.35)
        b=dark_ratio(separated[5],117.5,132,1.35)
        assert a<.01 and b>.025,(a,b)
    print("PASS: при тех же видимых устьях разрез отличает чистый проход от перемычки 4 мм.")
