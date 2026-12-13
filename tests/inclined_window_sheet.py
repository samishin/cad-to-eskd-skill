"""Два родственных STEP и пять искажений конечного А3."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from inclined_window_geometry import catalog_limit
from inclined_window_sheet import U,audit,draw
from verify_corpus import checked

folder=ROOT/"examples/inclined-window"
p=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="inclined_window"]
valid=checked(m,ROOT,sys.argv[1],"/usr/bin/python3")
assert valid["verified_training_sheets"]==1 and valid["manufacturing_release_allowed"] is False,valid
g=valid["sheets"][0]["evidence"]["cad"]

def tokens(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))

def reject(path,prefix):
    assert tokens(path)==tokens(p),path
    try:
        audit(path,g,r)
    except ValueError as exc:
        assert str(exc).startswith(prefix),(path,exc)
    else:
        raise AssertionError(path)

with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for defect,code in (("kink","PDF_RULED_WALL"),("wall_gap","PDF_RULED_WALL"),
                        ("shift_anchor","PDF_SHIFT_ANCHOR"),("ra_swap","PDF_RA_WALL")):
        q=work/(defect+".pdf")
        draw(q,g,r,defect)
        reject(q,code)
    with fitz.open(p) as d:
        page=d[0]
        page.draw_rect(fitz.Rect(*(v*U for v in (130,79,132,83))),color=None,fill=(1,1,1),overlay=True)
        q=work/"hidden-wall.pdf";d.save(q)
    reject(q,"PDF_RULED_WALL")
    probe=r"""
from hashlib import sha256
from pathlib import Path
import sys
sys.path[:0]=[sys.argv[1],sys.argv[2]]
from inclined_window_geometry import audit,inspect as read_window,screen,body,BENT
p=Path(sys.argv[3])
q=Path(sys.argv[4])
body(BENT).exportStep(str(q))
a,good=read_window(p)
b,bad=read_window(q)
assert abs(good["volume_mm3"]-bad["volume_mm3"])<1e-6
assert max(abs(i-j) for i,j in zip(good["center_mm"],bad["center_mm"]))<1e-6
assert good["sections_mm"][::4]==bad["sections_mm"][::4]
assert b.cut(a).Volume+a.cut(b).Volume>100
assert screen(good,.05)["conclusion"]=="no_sampled_obstruction"
d=screen(bad,.05)
assert d["conclusion"]=="fixed_straight_wire_excluded"
assert d["gap_mm"]==2 and d["min_gap_mm"]==1.9 and not d["process_confirmed"],d
try:
    audit(q,{"step_sha256":sha256(q.read_bytes()).hexdigest()})
except ValueError as exc:
    assert str(exc).startswith("STEP_INTERNAL_UNDERCUT"),exc
else:
    raise AssertionError("Внутренний подлом прошёл приёмку")
"""
    subprocess.run(["/usr/bin/python3","-c",probe,str(ROOT/"scripts"),sys.argv[1],
                    str(folder/"plate.step"),str(work/"bent.step")],check=True)

rows=((80,30),(180,15))
assert catalog_limit(rows,80,z_parameter_confirmed=True)==30
assert catalog_limit(rows,180,z_parameter_confirmed=True)==15
assert catalog_limit(rows,24,z_parameter_confirmed=True) is None
assert catalog_limit(rows,140,z_parameter_confirmed=True) is None
assert catalog_limit(rows,80,z_parameter_confirmed=False) is None
assert catalog_limit(rows+((80,31),),80,z_parameter_confirmed=True) is None
print("СПУРВ.0029: А3 и прямолинейный STEP приняты; пять PDF и STEP с подломом отклонены.")
