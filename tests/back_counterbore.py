"""Приёмка пакета: STEP и PDF отрицания сохраняют внешний габарит."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from back_counterbore_sheet import audit,draw
from back_counterbore_protocol import audit as setup_audit, outcome

model=ROOT/"examples/back-counterbore"
req=json.loads((model/"requirements.json").read_text())
g=json.loads(check_output(["/usr/bin/python3",str(ROOT/"scripts/back_counterbore_geometry.py"),
                           str(model/"housing.step"),str(model/"requirements.json"),
                           "--freecad-lib",sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib",
                           "--negative"]))
assert audit(model/"drawing.pdf",g,req)["counterbore_side"]=="pocket_x30"
assert len(setup_audit(model/"protocol.json",req))==4
assert outcome(60000,30000,22500,2000)==(5500,"clearance_only")
assert outcome(54700,30200,22500,2000)==(0,"clearance_only")
assert outcome(54699,30200,22500,2000)==(-1,"clearance_not_guaranteed")
with TemporaryDirectory() as td:
    for mode,error in (("side","COUNTERBORE_DETAIL_SIDE"),
                       ("depth","COUNTERBORE_DEPTH_ORIGIN"),
                       ("mounting","COUNTERBORE_MOUNTING_PROJECTION"),
                       ("rough","COUNTERBORE_ROUGHNESS_TARGET")):
        bad=Path(td)/f"{mode}.pdf"
        draw(bad,g,req,mode)
        try:
            audit(bad,g,req)
        except ValueError as ex:
            assert str(ex)==error,(mode,ex)
        else:
            raise AssertionError(mode)
    altered=json.loads((model/"protocol.json").read_text())
    altered["revision"]="00"
    protocol=Path(td)/"old.json"; protocol.write_text(json.dumps(altered))
    for r,error in [(req,"COUNTERBORE_STALE_PROTOCOL"),
                    (dict(req,protocol_sha256=sha256(protocol.read_bytes()).hexdigest()),
                     "COUNTERBORE_SETUP_REVISION")]:
        try:
            setup_audit(protocol,r)
        except ValueError as ex:
            assert str(ex)==error,ex
        else:
            raise AssertionError(error)
print("PASS: три STEP, четыре PDF и два контрпримера протокола отклонены.")
