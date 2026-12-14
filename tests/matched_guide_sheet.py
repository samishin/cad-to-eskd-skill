"""Два тела, один чертёж, NO-GO для двух перекрёстных комбинаций."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from matched_pair_gate import in_seam_fit,pair_identity
from matched_guide_sheet import U,audit,draw
from verify_corpus import checked

lib=sys.argv[1]
folder=ROOT/"examples/matched-guide"
pdf=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="matched_guide"]
run=checked(m,ROOT,lib,"/usr/bin/python3")
assert run["verified_training_sheets"]==1 and run["manufacturing_release_allowed"] is False
g=run["sheets"][0]["evidence"]["cad"]
assert not g["pair_id_from_geometry"]

def tokens(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))

def reject(path,code):
    try:
        audit(path,g,r)
    except ValueError as e:
        assert str(e)==code,(code,e)
    else:
        raise AssertionError(code)

with tempfile.TemporaryDirectory() as work:
    p=Path(work)
    for defect,code in (("half_size","PDF_SHARED_BORE"),("same_mark","PDF_MARK_LOWER"),
                        ("no_pair","PDF_PAIR_RULE")):
        q=p/(defect+".pdf")
        draw(q,g,r,defect)
        if defect!="no_pair":assert tokens(q)==tokens(pdf),defect
        reject(q,code)
    q=p/"mask.pdf"
    with fitz.open(pdf) as d:
        d[0].draw_rect(fitz.Rect(*(v*U for v in (126.5,158.5,130.3,163))),fill=(1,1,1),color=None,overlay=True)
        d.save(q)
    assert tokens(q)==tokens(pdf)
    reject(q,"PDF_MARK_LOWER")
    code="""
from pathlib import Path
from hashlib import sha256
import json,sys
sys.path[:0]=sys.argv[1:3]
from matched_guide_geometry import nominal,audit
p=Path(sys.argv[3])
r=json.loads(Path(sys.argv[4]).read_text())
for args,why in (({"one":True},"STEP_TWO_HALVES"),({"centers":(55.94,56.06),"d":40.016},"STEP_BORE_NOT_SHARED")):
    g=nominal(**args)
    assert g.isValid()
    g.exportStep(str(p))
    r["step_sha256"]=sha256(p.read_bytes()).hexdigest()
    try:
        audit(p,r)
    except ValueError as e:
        assert str(e)==why,e
    else:
        raise AssertionError(why)
"""
    subprocess.run(["/usr/bin/python3","-c",code,str(ROOT/"scripts"),lib,
                    str(p/"wrong.step"),str(folder/"requirements.json")],check=True)

for a,b in ((-60,-60),(60,60),(-60,60),(60,-60)):
    d=in_seam_fit((40016,40016),(a,b),39980)
    if a==b:
        assert (d["chord_um"],d["feasible"],d["available_shift_um"])==(40016,True,36)
    else:
        assert (d["chord_um"],d["feasible"],d["axis_gap_um"],sorted(d["intervals_um"]))==(
            39896,False,84,[(-78,-42),(42,78)])
# Разборщик получает наблюдения двух строк, не паспорт и не таблицу обмеров.
def row(half,number):
    return {"designation":"СПУРВ.0035","revision":"01","half":half,"observed_pair_id":number}
def identify(*rows):
    return pair_identity(rows,"СПУРВ.0035","01")
u,l=row("upper","001"),row("lower","001")
assert identify(u,l)=="pair_id_matches" and identify(l,u)=="pair_id_matches"
assert identify(u,row("lower","002"))=="do_not_mix"
assert identify(row("upper","002"),l)=="do_not_mix"
assert identify(u,row("lower",None))=="unverified_marking"
assert identify(u,u)=="unverified_roles" and identify(u)=="unverified_quantity"
assert identify(u,{**l,"revision":"02"})=="unverified_document"
print("СПУРВ.0035: один А2, два тела; 4 подмены PDF, 2 STEP; две перекрёстные пары и различия маркировок отклонены.")
