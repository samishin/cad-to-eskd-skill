"""Повторный импорт и сверка установочной плиты с учебным номиналом."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def nominal(defect=""):
    import FreeCAD,Part
    V=FreeCAD.Vector
    body=Part.makeBox(100,60,16).cut(Part.makeBox(100,15,4,V(0,45,12)))
    y=24 if defect!="slot" else 24.3
    slot=Part.makeBox(16,10,16,V(42,y-5,0))
    for x in (42,58):
        slot=slot.fuse(Part.makeCylinder(5,16,V(x,y,0)))
    body=body.cut(slot)
    for x in (20,80):
        body=body.cut(Part.makeCylinder(4,16,V(x,24,0)))
        z=12 if defect=="side" else 0
        body=body.cut(Part.makeCylinder(7,4,V(x,24,z)))
    return body.removeSplitter()


def audit(path,r):
    import Part
    if r.get("manufacturing_release_allowed") is not False or r.get("designation")!="СПУРВ.0040":
        raise ValueError("PLATE_SCOPE")
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:
        raise ValueError("PLATE_STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:
        raise ValueError("PLATE_STEP_SOLID")
    b=nominal()
    if g.cut(b).Volume+b.cut(g).Volume>1e-6:
        raise ValueError("PLATE_STEP_FORM")
    return {"size_mm":[100,60,16],"hole_centres_xy_mm":[[20,24],[80,24]],
            "counterbore_entry":"sole_z0","slot_end_centres_xy_mm":[[42,24],[58,24]],
            "volume_mm3":round(g.Volume,8)}


def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    a=c.parse_args();sys.path.insert(0,a.freecad_lib)
    import FreeCAD
    if a.create_training:
        if a.step.exists():c.error("STEP уже существует.")
        nominal().exportStep(str(a.step))
    else:print(json.dumps(audit(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))


if __name__=="__main__":
    main()
