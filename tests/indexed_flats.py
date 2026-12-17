"""Два настоящих STEP и подменённый PDF с тем же текстом."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from indexed_flats_sheet import audit, draw

p=root/"examples/indexed-flats"
r=json.loads((p/"requirements.json").read_text())
cmd=["/usr/bin/python3",str(root/"scripts/indexed_flats_geometry.py")]
g=json.loads(subprocess.check_output([*cmd,str(p/"shaft.step")]))
audit(p/"drawing.pdf",g,r)
with TemporaryDirectory() as work:
    mirrored=Path(work)/"mirror.step"
    subprocess.run([*cmd,str(mirrored),"--write","mirror"],capture_output=True,check=True)
    bad=subprocess.run([*cmd,str(mirrored)],capture_output=True,text=True)
    assert bad.returncode and "INDEXED_FLATS_SIDE" in bad.stderr and "['Y', -15" in bad.stderr
    wrong=Path(work)/"wrong.pdf"
    draw(wrong,g,r,"mirror")
    with fitz.open(p/"drawing.pdf") as a, fitz.open(wrong) as b:
        assert a[0].get_text()==b[0].get_text()
    try:
        audit(wrong,g,r)
    except ValueError as e:
        assert str(e)=="INDEXED_FLATS_PDF_CHORD"
    else:
        raise AssertionError("Принята противоположная сторона лыски")
print("PASS: сторона второй лыски в STEP и PDF проверяется независимо от текста.")
