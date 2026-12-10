"""Повреждаемые копии PDF: подписи прежние, геометрический смысл меняется."""
from pathlib import Path
import sys
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from rib_sheet_audit import audit

source=root/"examples/rib-output/drawing.pdf"
assert audit(source)["verdict"]=="reference_pass"
f=72/25.4
def rect(*coords):return fitz.Rect(*[q*f for q in coords])
def point(x,y):return fitz.Point(x*f,y*f)

with tempfile.TemporaryDirectory() as staging:
    for name in ("long_rib_blank","transverse_rib_hat","long_rib_contour","long_body_hat","transverse_outside_blank"):
        with fitz.open(source) as d:
            p=d[0]
            if name=="long_rib_blank":
                for y in range(117,126,2):
                    p.draw_line(point(271,y+1),point(279,y-1),color=(0,0,0),width=.58)
            elif name=="transverse_rib_hat":
                p.draw_rect(rect(108.8,213.8,115.2,233.2),fill=(1,1,1),color=None)
            elif name=="long_rib_contour":
                p.draw_rect(rect(266.7,133.4,281.3,134.6),fill=(1,1,1),color=None)
            elif name=="long_body_hat":
                p.draw_rect(rect(243.8,137.8,258.2,143.2),fill=(1,1,1),color=None)
            else:
                p.draw_rect(rect(94,211,103,224),fill=(0,0,0),color=None)
            target=Path(staging)/(name+".pdf")
            d.save(target)
        results=audit(target)
        assert results["verdict"]=="fail" and not next(a["pass"] for a in results["checks"] if a["check"]==name),results
        print(f"PASS: обнаружена подмена {name}.")
