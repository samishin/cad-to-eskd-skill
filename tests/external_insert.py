"""Regression cases for separate part and assembly identities."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from external_insert_sheet import audit,draw
p=root/"examples/external-insert"
req=json.loads((p/"requirements.json").read_text())
lib=sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib"
def execute(path):
 return subprocess.run(["/usr/bin/python3",str(root/"scripts/external_insert_geometry.py"),str(p/"plate.step"),
     str(path),"--freecad-lib",lib],capture_output=True,text=True)
res=execute(p/"requirements.json")
assert res.returncode==0,res.stderr
g=json.loads(res.stdout)
good=p/"drawing.pdf"
report=audit(good,g,req)
cases={"swap_roles":"MEC022_PDF_ROLE_ADDRESS","mirror_insert":"MEC022_PDF_INSERT_SIDE",
       "swap_table":"MEC022_PDF_TABLE_ADDRESS","missing_bevel":"MEC022_CHAMFER_EDGE",
       "wrong_view_side":"MEC022_CHAMFER_SIDE","merged_m3":"MEC022_M3_INSET"}
with tempfile.TemporaryDirectory() as w:
    cand=Path(w)/"repro.pdf"
    draw(cand,g,req)
    assert sha256(cand.read_bytes()).hexdigest()==report["pdf_sha256"]
    for mode,code in cases.items():
        bad=Path(w)/(mode+".pdf")
        draw(bad,g,req,mode)
        with fitz.open(good) as a,fitz.open(bad) as b:
            if mode in ("swap_table","swap_roles"):
                assert a[0].get_drawings()==b[0].get_drawings()
                assert sorted(a[0].get_text().split())==sorted(b[0].get_text().split())
        try:audit(bad,g,req)
        except ValueError as ex:assert str(ex)==code,ex
        else:raise AssertionError(mode)
    bad=deepcopy(req)
    for row in bad["insert_envelopes"]:row["y"]=[574-row["y"][1],574-row["y"][0]]
    j=Path(w)/"mirror.json";j.write_text(json.dumps(bad))
    failure=execute(j)
    assert failure.returncode!=0 and "MEC022_INSERT_SIDE" in failure.stderr
    bad=deepcopy(req)
    bad["groups"]["wire_insert"]["axes"][0],bad["groups"]["plain_cad_for_thread"]["axes"][0]=bad["groups"]["plain_cad_for_thread"]["axes"][0],bad["groups"]["wire_insert"]["axes"][0]
    j.write_text(json.dumps(bad));failure=execute(j)
    assert failure.returncode!=0 and "MEC022_PART_ROLE" in failure.stderr
    try:audit(cand,g,dict(req,release_allowed=True))
    except ValueError as ex:assert str(ex)=="MEC022_RELEASE_GUARD"
    else:raise AssertionError("MEC022_RELEASE_GUARD")
print(json.dumps(dict(report,pdf_negatives=len(cases),passport_negatives=2,release_guard=True),ensure_ascii=False))
