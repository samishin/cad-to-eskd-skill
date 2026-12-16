"""Авторский номинал корпуса; проверка STEP не заменяет приёмку листа."""
import json
from math import isclose, pi
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.append("/usr/lib/freecad/lib")
import FreeCAD
import Part

V = FreeCAD.Vector


def solid(side="back", y=28):
    block = Part.makeBox(110, 74, 72)
    pocket = Part.makeBox(48, 59, 50, V(30, -1, 14))
    long_edges = [e for e in pocket.Edges if isclose(e.BoundBox.YLength, 59)]
    pocket = pocket.makeFillet(4, long_edges)
    s = block.cut(pocket)
    s = s.cut(Part.makeCylinder(5.5, 31, V(0, y, 39), V(1, 0, 0)))
    s = s.cut(Part.makeCylinder(12, 8, V(22 if side == "back" else 0, y, 39), V(1, 0, 0)))
    for yy in (18, 56):
        s = s.cut(Part.makeCylinder(4.5, 72, V(95, yy, 0)))
    return s.removeSplitter()


def audit(path):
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
    return {"size_mm": list(section),"volume_mm3": s.Volume,
            "bore_cylinders": sorted(cylinders), "drawing_status": "draft_unaccepted",
            "manufacturing_release_allowed": False}


def save(s, file):
    s.exportStep(str(file))


if __name__ == "__main__":
    path = Path(sys.argv[1])
    save(solid(), path)
    result = audit(path)
    with TemporaryDirectory() as td:
        for index, shape in enumerate((solid("entry"), solid(y=28.6))):
            assert isclose(shape.Volume, result["volume_mm3"], abs_tol=1e-5)
            wrong = Path(td)/f"wrong{index}.step"
            save(shape, wrong)
            try:
                audit(wrong)
            except ValueError as ex:
                assert str(ex) == "bore-side/depth/axis"
            else:
                raise RuntimeError("Искажение геометрии не обнаружено.")
    print(json.dumps(result, indent=2))
