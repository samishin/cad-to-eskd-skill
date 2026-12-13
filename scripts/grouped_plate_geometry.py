"""Два номинальных STEP для четырёх исполнений: проверяется именно дно цековки."""

import argparse
from hashlib import sha256
import json
from math import pi
from pathlib import Path
import sys


def make(side):
    from FreeCAD import Vector as V
    import Part

    b=Part.makeBox(60,44,10,V(-30,-12,0))
    for x,y,r in ((0,0,2),(0,20,2.5),(-18,0,3),(18,0,3)):
        b=b.cut(Part.makeCylinder(r,10,V(x,y,0)))
    return b.cut(Part.makeCylinder(5,2,V(side*18,0,0))).removeSplitter()


def read(path, side, expected_hash):
    from FreeCAD import Vector as V
    import Part

    if sha256(path.read_bytes()).hexdigest()!=expected_hash:
        raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:
        raise ValueError("STEP_SOLID")
    # Неоднозначной нормали и разбитого дна узкий профиль не принимает.
    rings=[f for f in g.Faces if isinstance(f.Surface,Part.Plane)
           and abs(f.BoundBox.ZMin-2)<1e-7 and abs(f.BoundBox.ZMax-2)<1e-7
           and abs(f.Area-(25-9)*pi)<1e-6]
    if len(rings)!=1:
        raise ValueError("STEP_FLOOR")
    floor=rings[0].CenterOfMass
    if abs(floor.x-side*18)>1e-7 or abs(floor.y)>1e-7:
        raise ValueError("STEP_FIGURE")
    edges=[e.Curve for e in rings[0].Edges if isinstance(e.Curve,Part.Circle)]
    if (len(edges)!=2 or sorted(round(e.Radius,7) for e in edges)!=[3,5]
            or any((e.Center-floor).Length>1e-7 for e in edges)):
        raise ValueError("STEP_FLOOR")
    want=make(side)
    if want.cut(g).Volume+g.cut(want).Volume>1e-6:
        raise ValueError("STEP_NOMINAL")
    # Роли якорей — верх Ø4, верх Ø5, низ Ø4, центр дна Ø10/Ø6.
    top=V(0,0,10)
    det=(V(0,20,10)-top).dot((V(0,0,0)-top).cross(floor-top))
    return dict(x_mm=round(floor.x,7), floor_z_mm=round(floor.z,7), floor_area_mm2=rings[0].Area,
                det_mm3=round(det,7), volume_mm3=g.Volume)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("requirements",type=Path)
    cli.add_argument("--freecad-lib",required=True)
    cli.add_argument("--create-training",action="store_true")
    p=cli.parse_args()
    sys.path.insert(0,p.freecad_lib)
    mirror=p.step.with_name("mirror.step")
    req=json.loads(p.requirements.read_text())
    if p.create_training:
        if mirror.exists() or p.step.exists():
            cli.error("Пути STEP уже существуют.")
        for path,side in ((p.step,1),(mirror,-1)):
            make(side).exportStep(str(path))
        return
    try:
        g=[read(p.step,1,req["step_sha256"]),read(mirror,-1,req["mirror_sha256"])]
    except (OSError,ValueError,RuntimeError) as exc:
        cli.error(str(exc))
    print(json.dumps({"figures":g,"manufacturing_release_allowed":False}))


if __name__=="__main__":
    main()
