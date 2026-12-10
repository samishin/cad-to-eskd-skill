"""Мутация числовой надписи без изменения видов и исходного STEP."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
pdf=root/"examples/gearbox-output/drawing.pdf"
reference=root/"examples/gearbox-casting.step"
cmd=["/usr/bin/python3",str(root/"scripts/gearbox_reconstruct.py")]
lib=["--freecad-lib",sys.argv[1]]
def run(sheet,code):
    p=subprocess.run(cmd+[str(sheet),str(reference),*lib],
                     capture_output=True,text=True,timeout=40)
    assert p.returncode==code,p.stderr
    return json.loads(p.stdout)

r=run(pdf,0)
assert r["step_minus_pdf_mm3"]==r["pdf_minus_step_mm3"]==0 and r["parsed_zones"]==10
with tempfile.TemporaryDirectory() as work:
    changed=Path(work)/"changed.pdf"
    with fitz.open(pdf) as doc:
        page=doc[0]
        area=fitz.Rect(0,34*72/25.4,page.rect.width,42*72/25.4)
        match=page.search_for("9;",clip=area)
        assert len(match)==1
        box=match[0]
        page.add_redact_annot(box,fill=(1,1,1))
        page.apply_redactions(graphics=0,text=0)
        page.insert_text((box.x0,box.y1-2),"8;",fontsize=10)
        doc.save(changed)
    bad=run(changed,3)
    assert not bad["pdf_geometry_matches_step"] and [42.5,5,25] in bad["mismatched_probe_points_mm"]
print(json.dumps({"reference":r,"rib_9_to_8_in_pdf":bad},ensure_ascii=False,indent=2))
