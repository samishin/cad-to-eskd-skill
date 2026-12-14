"""STEP фрезерованного башмака; требования Ⓜ не выводятся из геометрии."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

def validate(r):
    if (r["designation"],r["name"],r["revision"],r["material"],r["size_mm"],
        r["recess_mm"],r["controlled_hole"],r["other_hole"],r["datums"],
        r["position_tol_mm"],r["modifier"],r["datum_modifiers"])!=(
        "СПУРВ.0034","Башмак установочный","01","Сталь 45 ГОСТ 1050-2013",[100,70,24],[14,6],
        {"xy_mm":[32,28],"diameter_mm":10,"deviation_mm":[0,.06]},[76,52,6],
        {"А":"sole_z0","Б":"stepped_end_x0","В":"front_y0"},.05,"M",[None]*3
    ) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("MMC_CONTRACT")

def nominal(swap=False):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    return (Part.makeBox(100,70,24).cut(Part.makeBox(14,70,6,V(0,0,18)))
            .cut(Part.makeCylinder(5,24,V(76,52,0) if swap else V(32,28,0)))
            .cut(Part.makeCylinder(3,24,V(32,28,0) if swap else V(76,52,0))).removeSplitter())

def audit(p,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(p.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(p))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:raise ValueError("STEP_SOLID")
    b=nominal()
    if g.cut(b).Volume+b.cut(g).Volume>1e-6:raise ValueError("STEP_FORM_OR_TARGET")
    roles={}
    for i,k in zip("ZXY","АБВ"):
        h=[f for f in g.Faces if isinstance(f.Surface,Part.Plane)
           and max(abs(getattr(f.BoundBox,i+"Min")),abs(getattr(f.BoundBox,i+"Max")))<1e-7]
        if len(h)!=1:raise ValueError("STEP_DATUM_FACE "+k)
        roles[k]=round(h[0].Area,6)
    return {"datums":r["datums"],"datum_areas_mm2":roles,"controlled_xy_mm":[32,28],
            "virtual_boundary_from_step":False}

def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    a=c.parse_args();sys.path.insert(0,a.freecad_lib)
    try:
        if a.create_training:
            if a.step.exists():raise ValueError("Не перезаписывать STEP.")
            nominal().exportStep(str(a.step))
        else:
            print(json.dumps(audit(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))
    except (OSError,ValueError,RuntimeError) as e:
        c.error(str(e))

if __name__=="__main__":
    main()
