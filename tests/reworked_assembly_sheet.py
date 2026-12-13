"""Проверка самих графических привязок; не подменять текст хешем."""

import json
from pathlib import Path
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from reworked_assembly_sheet import U, audit, draw, spec
from verify_corpus import checked

folder = ROOT / "examples/reworked-assembly"
req = json.loads((folder / "requirements.json").read_text())
pdf, bom = folder / "drawing.pdf", folder / "specification.pdf"

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)

    def rejected(p, q):
        try:
            audit(p, q, req)
        except ValueError as exc:
            assert any(n in str(exc) for n in ("линия", "Линия", "надпись", "записи")), exc
        else:
            raise AssertionError(f"Мутация не отклонена: {p.name}, {q.name}")

    audit(pdf, bom, req)
    for defect in ("old-thick", "new-thin", "rough-shift"):
        p = work / (defect + ".pdf")
        draw(p, req, defect)
        rejected(p, bom)
    p = work / "split.pdf"
    spec(p, req, "split")
    rejected(pdf, p)

    for name, coords in (("mask-wall",(288,75,308,77)), ("mask-ra",(303,123,321,128.4)),
                         ("mask-size",(322,90,328.8,121))):
        with fitz.open(pdf) as doc:
            page=doc[0]
            text=page.get_text()
            page.draw_rect(fitz.Rect(*(v*U for v in coords)),color=None,fill=(1,1,1),overlay=True)
            assert page.get_text()==text
            p=work/(name+".pdf")
            doc.save(p)
        rejected(p,bom)

m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[r for r in m["sheets"] if r["profile"]=="reworked_assembly"]
result=checked(m,ROOT,sys.argv[1],"/usr/bin/python3")
assert result["verified_training_sheets"]==1 and result["manufacturing_release_allowed"] is False, result
assert result["sheets"][0]["evidence"]["cad"]["nominal_reserves_mm"]==[.24,.24]
print("СПУРВ.0027: СБ, спецификация и обе стадии STEP приняты, 7 искажений PDF отклонены.")
