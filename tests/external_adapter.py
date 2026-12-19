"""Regression cases for MEC-004 J, never a manufacturing release."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from external_adapter_sheet import audit,draw,MUTATIONS

def run(root,lib):
    p=root/"examples/external-adapter"
    req=json.loads((p/"requirements.json").read_text())
    g=json.loads(subprocess.check_output(
        ["/usr/bin/python3",str(root/"scripts/external_adapter_geometry.py"),str(p/"adapter.step"),
         str(p/"requirements.json"),"--freecad-lib",str(lib)],text=True))
    good=p/"drawing.pdf"
    evidence=audit(good,g,req)
    cases={"swap_table":"MEC_TABLE","flip_sections":"MEC_SECTION_SIDE","mirror_m5_view":"MEC_VIEW_ADDRESS"}
    cases.update({mode:"MEC_TT_"+m[-1] for mode,m in MUTATIONS.items()})
    with tempfile.TemporaryDirectory() as work:
        candidate=Path(work)/"repro.pdf"
        draw(candidate,g,req)
        assert sha256(candidate.read_bytes()).hexdigest()==evidence["pdf_sha256"]
        for mode,flag in cases.items():
            bad=Path(work)/(mode+".pdf")
            draw(bad,g,req,mode)
            if mode=="mirror_m5_view":
                audit(bad,g,req,check_main_view=False)
                with fitz.open(good) as a,fitz.open(bad) as b:
                    assert a[0].get_text()==b[0].get_text()
            if mode in MUTATIONS:
                with fitz.open(good) as a,fitz.open(bad) as b:
                    assert a[0].get_drawings()==b[0].get_drawings()
            try:audit(bad,g,req)
            except ValueError as ex:assert str(ex)==flag,ex
            else:raise AssertionError(f"Missed change: {mode}")
    print(json.dumps(dict(evidence,negative_cases=len(cases)),ensure_ascii=False))

if __name__=="__main__":
    run(root,Path(sys.argv[1]) if len(sys.argv)>1 else Path("/usr/lib/freecad/lib"))
