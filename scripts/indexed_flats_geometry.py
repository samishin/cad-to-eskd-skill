"""Приёмка переоткрытого STEP учебного вала с индексированными лысками."""
import argparse
import json
from pathlib import Path
import sys

def nominal(app, part, mirrored=False):
    v = app.Vector
    body = part.makeCylinder(20, 60, v(20,0,0), v(1,0,0))
    for x in (0,80):
        body = body.fuse(part.makeCylinder(12, 20, v(x,0,0), v(1,0,0)))
    for x, length, y, z, width, height in ((30,16,-25,15,50,10),
            (60,14,-25 if mirrored else 15,-25,10,50)):
        body = body.cut(part.makeBox(length,width,height,v(x,y,z)))
    return body.removeSplitter()

def measure(shape, app, part):
    if not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError("INDEXED_FLATS_SOLID")
    b = shape.BoundBox
    if any(abs(a-c)>1e-6 for a,c in zip(
            (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax),(0,100,-20,20,-20,20))):
        raise ValueError("INDEXED_FLATS_ENVELOPE")
    planes = []
    for face in shape.Faces:
        b = face.BoundBox
        if not isinstance(face.Surface,part.Plane) or b.XLength < 1:
            continue
        if b.ZLength < 1e-7:
            planes.append(["Z",round(b.ZMin,6),round(b.XMin,6),round(b.XMax,6)])
        if b.YLength < 1e-7:
            planes.append(["Y",round(b.YMin,6),round(b.XMin,6),round(b.XMax,6)])
    if sorted(planes)!=[["Y",15,60,74],["Z",15,30,46]]:
        raise ValueError(f"INDEXED_FLATS_SIDE {planes}")
    expected=nominal(app,part)
    differences=[shape.cut(expected),expected.cut(shape)]
    if any(not diff.isNull() and (not diff.isValid() or abs(diff.Volume)>1e-5) for diff in differences):
        raise ValueError("INDEXED_FLATS_BREP")
    return {"flats":sorted(planes),"volume_mm3":round(shape.Volume,6)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("step", type=Path)
    p.add_argument("requirements", type=Path, nargs="?")
    p.add_argument("--freecad-lib", default="/usr/lib/freecad/lib")
    p.add_argument("--write", choices=["nominal","mirror"])
    a=p.parse_args()
    sys.path.insert(0,a.freecad_lib)
    import FreeCAD as App
    import Part
    if a.write:
        nominal(App,Part,a.write=="mirror").exportStep(str(a.step))
    else:
        print(json.dumps(measure(Part.read(str(a.step)),App,Part)))
