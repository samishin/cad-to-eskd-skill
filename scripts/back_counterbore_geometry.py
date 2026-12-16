"""Авторский номинал корпуса; проверка STEP не заменяет приёмку листа."""
import argparse
from hashlib import sha256
import json
from math import isclose, pi
from pathlib import Path
import sys
from tempfile import TemporaryDirectory






def solid(side="back", y=28, mounting_shift=0):
    import FreeCAD, Part
    V = FreeCAD.Vector
    block = Part.makeBox(110, 74, 72)
    pocket = Part.makeBox(48, 59, 50, V(30, -1, 14))
    long_edges = [e for e in pocket.Edges if isclose(e.BoundBox.YLength, 59)]
    pocket = pocket.makeFillet(4, long_edges)
    s = block.cut(pocket)
    s = s.cut(Part.makeCylinder(5.5, 31, V(0, y, 39), V(1, 0, 0)))
    s = s.cut(Part.makeCylinder(12, 8, V(22 if side == "back" else 0, y, 39), V(1, 0, 0)))
    for yy in (18, 56):
        s = s.cut(Part.makeCylinder(4.5, 72, V(95+mounting_shift, yy, 0)))
    return s.removeSplitter()


def audit(path, req):
    import Part
    if req.get("manufacturing_release_allowed") is not False or req.get("designation") != "СПУРВ.0041":
        raise ValueError("COUNTERBORE_SCOPE")
    if sha256(path.read_bytes()).hexdigest() != req["step_sha256"]:
        raise ValueError("COUNTERBORE_STEP_HASH")
    s = Part.read(str(path))
    if not s.isValid() or len(s.Solids) != 1:
        raise ValueError("invalid or multiple solids")
    section = (s.BoundBox.XLength, s.BoundBox.YLength, s.BoundBox.ZLength)
    if any(not isclose(a, b, abs_tol=1e-6) for a, b in zip(section, (110, 74, 72))):
        raise ValueError("envelope")
    expected = (110*74*72 - (48*50-(4-pi)*16)*58
                - pi*(5.5**2*22+12**2*8+2*4.5**2*72))
    if not isclose(s.Volume, expected, abs_tol=1e-5):
        raise ValueError("volume")
    cylinders = []
    for f in s.Faces:
        a = f.Surface
        if not isinstance(a, Part.Cylinder) or abs(a.Axis.x) < 0.99999:
            continue
        b = f.BoundBox
        cylinders.append(tuple(round(i, 6) for i in
                               (a.Radius,b.XMin,b.XMax,a.Center.y,a.Center.z)))
    if sorted(cylinders) != [(5.5,0.0,22.0,28.0,39.0), (12.0,22.0,30.0,28.0,39.0)]:
        raise ValueError("bore-side/depth/axis")
    shape = solid()
    if shape.cut(s).Volume+s.cut(shape).Volume > 1e-6:
        raise ValueError("COUNTERBORE_FORM")
    from simple_bore_inventory import confirmed_through_z
    mounting=confirmed_through_z(s,0,72)
    if [(a["center_xy_mm"],a["diameter_mm"]) for a in mounting]!=[([95,18],9),([95,56],9)]:
        raise ValueError("COUNTERBORE_MOUNTING_INVENTORY")
    return {"size_mm": list(section), "volume_mm3": round(s.Volume,8),
            "bore_cylinders": sorted(cylinders),"mounting_through_z":mounting,
            "manufacturing_release_allowed": False}


def save(s, file):
    s.exportStep(str(file))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("requirements",type=Path)
    cli.add_argument("--freecad-lib",required=True)
    cli.add_argument("--negative",action="store_true")
    args=cli.parse_args()
    sys.path.insert(0,args.freecad_lib)
    import FreeCAD
    req=json.loads(args.requirements.read_text())
    result=audit(args.step,req)
    if args.negative:
        with TemporaryDirectory() as td:
            for index, shape in enumerate((solid("entry"), solid(y=28.6), solid(mounting_shift=.6))):
                assert isclose(shape.Volume, result["volume_mm3"], abs_tol=1e-5)
                wrong=Path(td)/f"wrong{index}.step"
                save(shape,wrong)
                mutated=dict(req,step_sha256=sha256(wrong.read_bytes()).hexdigest())
                try:
                    audit(wrong,mutated)
                except ValueError as ex:
                    assert str(ex)==("COUNTERBORE_FORM" if index==2 else "bore-side/depth/axis")
                else:
                    raise RuntimeError("Искажение геометрии не обнаружено.")
    print(json.dumps(result,ensure_ascii=False))
