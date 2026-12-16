"""Адресная сверка четырёх глухих отверстий учебной плиты."""
from hashlib import sha256
from math import isclose, pi
from pathlib import Path
import json

CENTRES = ((20,15),(60,15),(20,45),(60,45))
DEPTHS = (6,12,12,6)
CONTRACT = {
    "designation": "СПУРВ.0042", "name": "Плита с отверстиями",
    "revision": "01", "material": "Сталь 45 ГОСТ 1050-2013",
    "manufacturing_release_allowed": False,
    "outline_mm": [90,65,20], "notch_xy_mm": [5,7],
    "outline_and_notch_tol_mm": 0.2,
    "holes": [{"id": str(i+1), "xy_mm": list(xy), "start_z_mm": 20,
               "diameter_mm": 8, "end": "blind_flat", "depth_mm": d}
              for i,(xy,d) in enumerate(zip(CENTRES,DEPTHS))],
    "hole_size_xy_and_depth_tol_mm": 0.1,
    "ra_um": {"hole_walls_and_bottoms": 3.2, "other": 6.3},
}


def build(depths=DEPTHS):
    import FreeCAD, Part
    v=FreeCAD.Vector
    body=Part.makeBox(90,65,20).cut(Part.makeBox(5,7,20))
    for (x,y),d in zip(CENTRES,depths):
        body=body.cut(Part.makeCylinder(4,d,v(x,y,20-d)))
    return body.removeSplitter()


def read(path):
    import Part
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:
        raise ValueError("DEPTH_STEP_SOLID")
    return body


def validate(req):
    if any(req.get(k)!=v for k,v in CONTRACT.items()) or req.get("manufacturing_release_allowed") is not False:
        raise ValueError("DEPTH_APPROVED_REQUIREMENTS")


def audit(path,req):
    import FreeCAD, Part
    validate(req)
    if sha256(path.read_bytes()).hexdigest()!=req["step_sha256"]:
        raise ValueError("DEPTH_STEP_REVISION")
    body=read(path)
    measured=[]
    v=FreeCAD.Vector
    for f in body.Faces:
        a=f.Surface
        if not isinstance(a,Part.Cylinder):
            continue
        if abs(a.Axis.z)<0.999999:
            raise ValueError("DEPTH_STEP_AXES")
        b=f.BoundBox
        x,y,d,start,depth=(round(t,6) for t in (a.Center.x,a.Center.y,2*a.Radius,b.ZMax,b.ZLength))
        bore=Part.makeCylinder(d/2,depth,v(x,y,start-depth))
        bottom=Part.makeCylinder(d/3,0.1,v(x,y,start-depth-0.1))
        if (depth<=0 or not isclose(f.Area,pi*d*depth,abs_tol=1e-6) or
                body.common(bore).Volume>1e-6 or
                abs(bottom.Volume-body.common(bottom).Volume)>1e-6):
            raise ValueError("DEPTH_STEP_BLIND_FLAT")
        measured.append((x,y,d,start,depth))
    expected=sorted((*h["xy_mm"],h["diameter_mm"],h["start_z_mm"],h["depth_mm"]) for h in req["holes"])
    if sorted(measured)!=expected:
        raise ValueError("DEPTH_STEP_ADDRESS")
    nominal=build()
    if nominal.cut(body).Volume+body.cut(nominal).Volume>1e-6:
        raise ValueError("DEPTH_STEP_FORM")
    return {"hole_rows": sorted(measured),"volume_mm3":round(body.Volume,8),
            "manufacturing_release_allowed":False}


if __name__=="__main__":
    import argparse
    import sys
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",type=Path)
    p.add_argument("requirements",type=Path)
    p.add_argument("--freecad-lib",required=True)
    args=p.parse_args()
    sys.path.insert(0,args.freecad_lib)
    import FreeCAD
    print(json.dumps(audit(args.step,json.loads(args.requirements.read_text())),ensure_ascii=False))
