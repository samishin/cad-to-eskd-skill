"""Reimport STEP, then negative cases with equal texts and one equal-volume pair."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from cross_channel_sheet import audit, draw

p=ROOT/"examples/cross-channel"
req=json.loads((p/"requirements.json").read_text())
digest=lambda target: sha256(target.read_bytes()).hexdigest()
script=ROOT/"scripts/cross_channel_geometry.py"
lib=sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib"

def call(step,requirements,*args):
    return subprocess.run(["/usr/bin/python3",str(script),str(step),str(requirements),
                           "--freecad-lib",lib,*args],capture_output=True,text=True,check=False)

def equivalent_text(path):
    with fitz.open(path) as d:
        return sorted(d[0].get_text().split())

with tempfile.TemporaryDirectory() as work:
    w=Path(work)
    good=p/"block.step"
    ok=call(good,p/"requirements.json"); assert ok.returncode==0,ok.stderr
    cad=json.loads(ok.stdout)
    assert cad["void_solid_count"]==3 and cad["pairs"]==[["Г1","В1"]]
    result=audit(p/"drawing.pdf",cad,req)
    assert result["margin_mm"]==[.04,.04]
    for tag,code,edges in (("swapped","HYDRO_TOPOLOGY",[["Г2","В2"]]),("tangent","HYDRO_TOPOLOGY",[]),
                           ("gap","HYDRO_TOPOLOGY",[]),("wrong-diameter","HYDRO_BREP",[["Г1","В1"]])):
        a,b=w/(tag+".step"),w/(tag+".json")
        made=call(a,b,"--make",tag)
        assert made.returncode==0,made.stderr
        observed=json.loads(made.stdout);assert observed["pairs"]==edges,observed
        if tag=="swapped":assert abs(observed["volume"]-cad["body_volume_mm3"])<1e-8
        b.write_text(json.dumps(dict(req,step_sha256=digest(a)),ensure_ascii=False))
        bad=call(a,b)
        assert bad.returncode!=0 and code in bad.stderr,bad.stderr
    for mode,code,keep_text in (("swap_sections","HYDRO_PDF_SECTION",True),
          ("swap_table","HYDRO_PDF_TABLE",True),("missing_rough","HYDRO_PDF_REQUIREMENTS",False),
          ("missing_bottom","HYDRO_PDF_REQUIREMENTS",False)):
        q=w/(mode+".pdf");draw(q,cad,req,mode)
        if keep_text:assert equivalent_text(q)==equivalent_text(p/"drawing.pdf")
        try:audit(q,cad,req)
        except ValueError as exc:assert code in str(exc),exc
        else:raise AssertionError(f"Мутация {mode} принята.")
    try:audit(p/"drawing.pdf",cad,dict(req,manufacturing_release_allowed=True))
    except ValueError as exc:assert "HYDRO_REQUIREMENTS" in str(exc)
    else:raise AssertionError("Учебный лист выдали в производство.")
print("СПУРВ.0044: 4 негативных STEP, 4 PDF, 1 запрет выпуска; 28 ячеек сверены.")
