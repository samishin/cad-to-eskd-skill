"""Два STEP, четыре исполнения, восемь отрицательных PDF и подмена тела."""

from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from grouped_plate_sheet import audit,draw
from verify_corpus import checked,digest

folder=ROOT/"examples/grouped-plate"
p=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="grouped_plate"]
valid=checked(m,ROOT,sys.argv[1],"/usr/bin/python3")
assert valid["verified_training_sheets"]==1 and valid["manufacturing_release_allowed"] is False,valid
g=valid["sheets"][0]["evidence"]["cad"]
assert [e["det_mm3"] for e in g["figures"]]==[-3600,3600]

def tokens(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))

with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    cases=(
        ("shift_cell","PDF_EXECUTION -02: ожидалось рис. 1, Ra 1,6; прочитано рис. 1, Ra 3,2."),
        ("off_row","PDF_ROW_BOUNDARIES"),
        ("missing_split","PDF_RA_CELLS"),
        ("swap_figures","PDF_EXECUTION -02"),
        ("swap_ra","PDF_EXECUTION СПУРВ.0028"),
        ("mirror_geometry","PDF_FLOOR"),
        ("wrong_target","PDF_RA_TARGET"),
        ("mask_split","PDF_HIDDEN_BORDER"),
    )
    for defect,code in cases:
        q=work/(defect+".pdf")
        draw(q,r,defect)
        assert tokens(q)==tokens(p),defect
        try:
            audit(q,g,r)
        except ValueError as exc:
            assert str(exc).startswith(code),(defect,exc)
        else:
            raise AssertionError(defect)
    for n,k in (("base.step","step_sha256"),("mirror.step","mirror_sha256")):
        shutil.copyfile(folder/"base.step",work/n)
        r[k]=digest(work/n)  # Хеш сознательно обновлён, чтобы проверить именно содержание.
    req=work/"requirements.json"
    req.write_text(json.dumps(r))
    fail=subprocess.run(["/usr/bin/python3",str(ROOT/"scripts/grouped_plate_geometry.py"),
                         str(work/"base.step"),str(req),"--freecad-lib",sys.argv[1]],
                        text=True,capture_output=True)
    assert fail.returncode!=0 and "STEP_FIGURE" in fail.stderr,fail
print("СПУРВ.0028: 2 STEP и 4 исполнения приняты; 8 PDF и подмена зеркального STEP отклонены.")
