"""Мутации учебного А2 и STEP установочной плиты СПУРВ.0040."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_call
import sys
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from slot_datum_plate_protocol import audit as audit_protocol
from slot_datum_plate_sheet import audit,draw,GEOMETRY

pack=root/"examples/slot-datum-plate"
r=json.loads((pack/"requirements.json").read_text())
assert audit(pack/"drawing.pdf",GEOMETRY,r)["sheet"]=="А2"
assert audit_protocol(pack/"protocol.json",r)["false_separate_pass"]
with TemporaryDirectory() as work:
    p=Path(work)/"mutated.pdf"
    for mutation,code in (("swap_m","PLATE_PDF_FRAME"),("counterbore_tip","PLATE_PDF_SECTION_AND_ENTRY"),
                          ("unbox","PLATE_PDF_THEORETICALLY_EXACT"),("omit_group","PLATE_PDF_REQUIREMENTS")):
        draw(p,GEOMETRY,r,mutation)
        try:audit(p,GEOMETRY,r)
        except ValueError as exc:assert str(exc)==code,(mutation,exc)
        else:raise AssertionError(mutation)
    q=Path(work)/"protocol.json"
    changed=json.loads((pack/"protocol.json").read_text())
    changed["revision"]="02"
    q.write_text(json.dumps(changed))
    try:audit_protocol(q,dict(r,protocol_sha256=sha256(q.read_bytes()).hexdigest()))
    except ValueError as exc:assert str(exc)=="PLATE_PROTOCOL_REVISION"
    else:raise AssertionError("revision")
    if len(sys.argv)>1:
        check_call(["/usr/bin/python3","-c","""
import sys,json
from hashlib import sha256
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
import FreeCAD
from slot_datum_plate_geometry import audit,nominal
p=Path(sys.argv[3])
req=json.loads(Path(sys.argv[4]).read_text())
for defect in ('side','slot'):
    nominal(defect).exportStep(str(p))
    req['step_sha256']=sha256(p.read_bytes()).hexdigest()
    try:audit(p,req)
    except ValueError as exc:assert str(exc)=='PLATE_STEP_FORM',exc
    else:raise AssertionError(defect)
""",sys.argv[1],str(root/"scripts"),str(Path(work)/"mutated.step"),str(pack/"requirements.json")])
print("PASS: лист, 4 PDF-подмены, ревизия протокола и направление расточек в STEP.")
