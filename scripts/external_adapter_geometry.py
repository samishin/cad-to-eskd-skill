"""Адресная первичная проверка двух внешних пар, ещё не приёмка ЕСКД."""
from collections import Counter
import argparse,json,sys
from hashlib import sha256
from math import degrees,hypot,isclose
from pathlib import Path
NEAR=lambda a,b:isclose(a,b,abs_tol=1e-6,rel_tol=0)

def load(name):
    s=Part.read(str(name))
    assert s.isValid() and len(s.Solids)==1
    return s

def local(x,z):
    return round(x+125,6),round(z+50,6)

def adapter(s,expected=True):
    b=s.optimalBoundingBox()
    assert all(NEAR(a,c) for a,c in zip((b.XLength,b.YLength,b.ZLength),(425,10,100)))
    hs=[]; cones={}
    for f in s.Faces:
        a=f.Surface
        if isinstance(a,Part.Cylinder):
            assert NEAR(abs(a.Axis.y),1)
            hs.append((*local(a.Center.x,a.Center.z),round(2*a.Radius,6)))
        elif isinstance(a,Part.Cone):
            assert NEAR(abs(a.Axis.y),1) and NEAR(degrees(a.SemiAngle),45)
            side="+Y" if NEAR(f.BoundBox.YMax,b.YMax) else "-Y"
            assert NEAR(a.Axis.y,1 if side=="+Y" else -1)
            assert NEAR(f.BoundBox.YLength,4.25) and NEAR(f.BoundBox.XLength,17.5)
            cones[local(a.Center.x,a.Center.z)]=side
    assert Counter(h[2] for h in hs)=={3.3:4,4.2:2,9.:8}
    assert sorted(cones)==sorted((x,z) for x,z,d in hs if d==9)
    groups={"+Y":sorted((x,z) for (x,z),side in cones.items() if side=="+Y"),"-Y":sorted((x,z) for (x,z),side in cones.items() if side=="-Y")}
    if expected:
        assert groups=={"+Y":[(86,30),(86,70),(284,30),(284,70)],
                         "-Y":[(380,35),(380,65),(410,35),(410,65)]},"CSK_FACE_ADDRESS"
    return dict(holes=sorted(hs),cones=groups,volume=s.Volume)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("step",type=Path)
    cli.add_argument("requirements",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    opt=cli.parse_args()
    sys.path.insert(0,str(opt.freecad_lib))
    import FreeCAD,Part
    req=json.loads(opt.requirements.read_text())
    if sha256(opt.step.read_bytes()).hexdigest()!=req["step_sha256"]:
        raise ValueError("MEC_SOURCE_REVISION")
    if req["source_datums"]["A"]["plane"]!="+Y":
        raise ValueError("MEC_SOURCE_DATUM_A")
    body=load(opt.step)
    if not NEAR(body.optimalBoundingBox().YMax,req["source_datums"]["A"]["y_mm"]):
        raise ValueError("MEC_SOURCE_DATUM_A")
    print(json.dumps(adapter(body),ensure_ascii=False))
