"""One reviewed drawing, with six distinct PDF regressions."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from external_upright_sheet import audit,draw
p=root/"examples/external-upright"
req=json.loads((p/"requirements.json").read_text())
lib=sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib"
g=json.loads(subprocess.check_output(
    ["/usr/bin/python3",str(root/"scripts/external_upright_geometry.py"),str(p/"post.step"),
     str(p/"requirements.json"),"--freecad-lib",lib],text=True))
good=p/"drawing.pdf"
report=audit(good,g,req)
cases={"length":"MEC003_NOTE","missing_arc":"MEC003_END_THREAD_MARK","missing_zone":"MEC003_ZONE_ADDRESS",
       "swap_ends_labels":"MEC003_END_THREAD_LABEL","missing_circle":"MEC003_END_CORE_CIRCLE",
       "no_view_arrow":"MEC003_VIEW_ARROW"}
with tempfile.TemporaryDirectory() as w:
    cand=Path(w)/"repro.pdf"
    draw(cand,g,req)
    assert sha256(cand.read_bytes()).hexdigest()==report["pdf_sha256"]
    for mode,code in cases.items():
        bad=Path(w)/(mode+".pdf")
        draw(bad,g,req,mode)
        with fitz.open(good) as a,fitz.open(bad) as b:
            if mode=="swap_ends_labels":
                assert a[0].get_drawings()==b[0].get_drawings()
                assert sorted(a[0].get_text().split())==sorted(b[0].get_text().split())
            if mode in ("missing_circle","no_view_arrow"):
                assert a[0].get_text()==b[0].get_text()
        try:audit(bad,g,req)
        except ValueError as ex:assert str(ex)==code,ex
        else:raise AssertionError(mode)
    try:audit(cand,g,dict(req,release_allowed=True))
    except ValueError as ex:assert str(ex)=="MEC003_RELEASE_GUARD"
    else:raise AssertionError("MEC003_RELEASE_GUARD")
print(json.dumps(dict(report,pdf_negatives=len(cases),release_guard=True),ensure_ascii=False))
