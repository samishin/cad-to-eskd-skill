"""Два геометрических пояска после STEP. Микрорельеф в B-Rep не представлен."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def nominal(groove_start=27):
    from FreeCAD import Vector as V
    import Part

    axis=V(1,0,0)
    def cylinder(r,length,start=0):
        return Part.makeCylinder(r,length,V(start,0,0),axis)
    outer=cylinder(32,10).fuse(cylinder(29,50,10))
    return outer.cut(cylinder(22.5,60).fuse(cylinder(24,6,groove_start))).removeSplitter()


def audit(path,req):
    from FreeCAD import Vector as V
    import Part

    if sha256(path.read_bytes()).hexdigest()!=req["step_sha256"]:
        raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:
        raise ValueError("STEP_SOLID")
    cylinders=[]
    for f in g.Faces:
        a=f.Surface
        if not isinstance(a,Part.Cylinder):
            continue
        if (abs(abs(a.Axis.x)-1)>1e-8 or abs(a.Axis.y)>1e-8 or abs(a.Axis.z)>1e-8
                or abs(a.Center.y)>1e-8 or abs(a.Center.z)>1e-8):
            raise ValueError("STEP_AXIS")
        bb=f.BoundBox
        cylinders.append([round(bb.XMin,7),round(bb.XMax,7),round(2*a.Radius,7)])
    want=[[0,10,64],[0,27,45],[10,60,58],[27,33,48],[33,60,45]]
    if sorted(cylinders)!=want:
        raise ValueError("STEP_BANDS")
    b=nominal()
    if b.cut(g).Volume+g.cut(b).Volume>1e-6:
        raise ValueError("STEP_NOMINAL")
    return dict(cylinders=want,volume_mm3=g.Volume,texture_measured=False)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path)
    cli.add_argument("--freecad-lib",required=True);cli.add_argument("--create-training",action="store_true")
    p=cli.parse_args()
    sys.path.insert(0,p.freecad_lib)
    try:
        if p.create_training:
            if p.step.exists():
                raise ValueError("Не перезаписывать существующий STEP.")
            nominal().exportStep(str(p.step))
            return
        print(json.dumps(audit(p.step,json.loads(p.requirements.read_text())),ensure_ascii=False))
    except (OSError,ValueError,RuntimeError) as exc:
        cli.error(str(exc))


if __name__=="__main__":
    main()
