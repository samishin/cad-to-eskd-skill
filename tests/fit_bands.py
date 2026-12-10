"""Чужая зона, пробел в маркировке и иной ряд допусков не получают зачёт."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from academic_audit import pdf_words,to_words
from fit_band_values import limits
from fit_band_audit import audit
from fit_band_sheet import draw

base=root/"examples/fit-bands-output"
g=json.loads((base/"geometry.json").read_text(encoding="utf-8"))
pdf=base/"drawing.pdf"
assert audit(pdf,g)["verdict"]=="reference_pass"
assert limits(30,"H7","g6")["signed_clearance_um"]==[7,41]
assert limits(30,"H7","p6")["signed_clearance_um"]==[-35,-1]
assert limits("30.001","H7","g6")["signed_clearance_um"]==[9,50]
assert limits("30.001","H7","p6")["signed_clearance_um"]==[-42,-1]
print("PASS: верхняя граница интервала Ø30 и переход за неё проверены отдельно.")
u=72/25.4
def y(x0,y0,x1,y1):return fitz.Rect(x0*u,y0*u,x1*u,y1*u)
def failed(pdf,labels):
    r=audit(pdf,g)
    fail={c["id"] for c in r["checks"] if not c["pass"]}
    assert r["verdict"]=="fail" and set(labels)<=fail,r

with tempfile.TemporaryDirectory() as work:
    t=Path(work)
    alternate=deepcopy(g)
    alternate["bands"][0]["shaft"],alternate["bands"][1]["shaft"]=alternate["bands"][1]["shaft"],alternate["bands"][0]["shaft"]
    swapped=t/"swapped.pdf"
    draw(swapped,alternate)
    def tokens(p):return Counter(word for _,word in to_words(pdf_words(p)[0]))
    assert tokens(pdf)==tokens(swapped)
    failed(swapped,["I_diameter","II_diameter","I_denominator","II_denominator","I_result","II_result"])
    print("PASS: перестановка g6/p6 с тем же набором слов приводит к отказу.")
    for name in ("boundary","extent","fraction","numeric"):
        with fitz.open(pdf) as doc:
            p=doc[0]
            if name=="boundary":
                p.draw_rect(y(135.6,64,136.4,114),color=None,fill=(1,1,1))
                failed_ids=["actual_band_line"]
            elif name=="extent":
                p.add_redact_annot(y(111,38,122,44.5),fill=(1,1,1))
                p.apply_redactions(graphics=0,text=0)
                failed_ids=["boundary_offset"]
            elif name=="fraction":
                p.add_redact_annot(y(89,147,104,151.6),fill=(1,1,1))
                p.add_redact_annot(y(89,154.6,104,159),fill=(1,1,1))
                p.apply_redactions(graphics=0,text=0)
                p.insert_text(fitz.Point(94*u,151.4*u),"g6",fontsize=8.6)
                p.insert_text(fitz.Point(94*u,157.5*u),"H7",fontsize=8.6)
                failed_ids=["I_numerator","I_denominator"]
            else:
                p.add_redact_annot(y(152,165,182,171),fill=(1,1,1))
                p.apply_redactions(graphics=0,text=0)
                p.insert_text(fitz.Point(157*u,169*u),"+22 +34",fontsize=8.6)
                failed_ids=["II_shaft_limit"]
            altered=t/(name+".pdf")
            doc.save(altered)
        failed(altered,failed_ids)
        print(f"PASS: обнаружена подмена {name}.")
