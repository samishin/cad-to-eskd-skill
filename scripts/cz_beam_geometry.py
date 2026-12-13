"""Учебный STEP установочной балки: три раздельные посадки и крепёж."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

PADS=((-60,-45),(-10,10),(45,60))
BORES=((-62,65),(62,65))
PIN=(-55,16)

def validate(r):
    if (r["designation"],r["name"],r["material"],r["revision"],r["size_mm"],r["pads_x_mm"],
        r["pads_y_mm"],r["common_flatness_mm"],r["pad_ra_um"],r["bores_mm"],r["pin_mm"])!=(
        "СПУРВ.0033","Балка установочная","Сталь 45 ГОСТ 1050-2013","01",[160,90,32],
        [list(p) for p in PADS],[32,48],.10,.8,[list(p) for p in BORES],list(PIN)
    ) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("CZ_CONTRACT")

def nominal(mid_height=0):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    g=Part.makeBox(160,90,24,V(-80,0,-32))
    for i,(l,h) in enumerate(PADS):
        g=g.fuse(Part.makeBox(h-l,16,8+(mid_height if i==1 else 0),V(l,32,-8)))
    for x,y in BORES:
        g=g.cut(Part.makeCylinder(4.5,24,V(x,y,-32))).cut(Part.makeCylinder(7.5,5,V(x,y,-13)))
    return g.cut(Part.makeCylinder(3,24,V(*PIN,-32))).removeSplitter()

def audit(path,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:raise ValueError("STEP_SOLID")
    boxes=[]
    for f in g.Faces:
        a=f.BoundBox
        if isinstance(f.Surface,Part.Plane) and max(abs(a.ZMax),abs(a.ZMin))<1e-7:
            boxes.append([round(x,7) for x in (a.XMin,a.XMax,a.YMin,a.YMax)])
    if sorted(boxes)!=[[a,b,32,48] for a,b in PADS]:raise ValueError("STEP_PAD_PLANES")
    b=nominal()
    if g.cut(b).Volume+b.cut(g).Volume>1e-5:raise ValueError("STEP_NOMINAL")
    return {"pads_x_mm":[list(p) for p in PADS],"pad_count":3,"volume_mm3":g.Volume,
            "metrology_approved":False,"nominal_only":True}

def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    p=c.parse_args();sys.path.insert(0,p.freecad_lib)
    try:
        if p.create_training:
            if p.step.exists():raise ValueError("Не перезаписывать STEP.")
            nominal().exportStep(str(p.step))
        else:
            print(json.dumps(audit(p.step,json.loads(p.requirements.read_text())),ensure_ascii=False))
    except (OSError,ValueError,RuntimeError) as e:
        c.error(str(e))

if __name__=="__main__":
    main()
