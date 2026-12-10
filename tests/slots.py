"""Приёмка разных плит и подмена глубин без изменения набора слов PDF."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from slot_sheet import audit,draw,generate

src=root/"examples/slots"
cases=("guide","seat","bridge","locators")
def words(p):
    with fitz.open(p) as doc:return Counter(r[4] for r in doc[0].get_text("words"))
with tempfile.TemporaryDirectory() as work:
    p=Path(work)
    signatures=set()
    for key in cases:
        f=src/key
        orig=f/"drawing.pdf"
        ev=json.loads((f/"acceptance.json").read_text())
        result=generate(f/"plate.step",f/"requirements.json",p/key,sys.argv[1])
        assert result==ev and (p/key/"drawing.pdf").read_bytes()==orig.read_bytes()
        g=json.loads((p/key/"geometry.json").read_text())
        sig=tuple(sorted((a["kind"],a["through_bottom"]) for a in g["features"]))
        assert sig not in signatures
        signatures.add(sig)
        if key=="bridge":
            meta=draw(p/"normal.pdf",g)
            wrong=p/"swapped_depths.pdf";draw(wrong,g,swap=True)
            assert words(wrong)==words(orig)
            try:audit(wrong,g,meta)
            except ValueError as exc:assert "cell_1_4" in str(exc),exc
            else:raise AssertionError("Глубина переставлена, но принята.")
print("PASS: четыре разные геометрии, четыре листа А3; подмена сквозного/глухого режима обнаружена.")
