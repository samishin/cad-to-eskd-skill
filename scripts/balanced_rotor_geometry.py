"""Номинальный монолитный двухдисковый учебный ротор вспомогательной машины."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ID="СПУРВ.0038"
NAME="Ротор двухдисковый"
PROFILE=[(-106,18),(-90,18),(-90,70),(-74,70),(-74,22),(-46,22),(-46,24),
         (46,24),(46,22),(74,22),(74,70),(90,70),(90,18),(106,18)]

def definition():
    balance=dict(designation=ID,revision="01",behavior="rigid",state_id="finished_after_balance",
                 axis_id="axis_x",datum_ref="midpoint_between_working_necks",
                 phase_ref="shared_fixture_reference",
                 source_planes_mm=[-90,90],tolerance_planes_mm=[-60,60],
                 limits_g_mm=[20,20])
    return dict(designation=ID,name=NAME,revision="01",material="Сталь 45 ГОСТ 1050-2013",
                manufacturing_release_allowed=False,balance=balance,
                profile=[list(p) for p in PROFILE],correction_annulus_radii_mm=[50,62])

def validate(r):
    if any(r.get(k)!=v for k,v in definition().items()) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("BALANCE_ROTOR_CONTRACT")

def shape(profile=PROFILE):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    return Part.Face(Part.makePolygon([V(x,y,0) for x,y in
             [(profile[0][0],0),*profile,(profile[-1][0],0),(profile[0][0],0)]])
             ).revolve(V(),V(1,0,0),360)

def audit(path,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:raise ValueError("ROTOR_STEP_SOLID")
    b=shape()
    if g.cut(b).Volume+b.cut(g).Volume>1e-6:raise ValueError("ROTOR_STEP_FORM")
    for x in (-90,90):
        a=[f for f in g.Faces if isinstance(f.Surface,Part.Plane)
           and max(abs(f.BoundBox.XMin-x),abs(f.BoundBox.XMax-x))<1e-7]
        if len(a)!=1 or len(a[0].Wires)!=2 or not a[0].isInside(FreeCAD.Vector(x,56,0),1e-7,True):
            raise ValueError("ROTOR_STEP_FACE")
    for low,high in ((-74,-46),(46,74)):
        a=[f for f in g.Faces if isinstance(f.Surface,Part.Cylinder)
           and max(abs(f.BoundBox.XMin-low),abs(f.BoundBox.XMax-high),
                   abs(f.Surface.Radius-22))<1e-7]
        if len(a)!=1:raise ValueError("ROTOR_STEP_NECK")
    return {"length_mm":212,"correction_planes_mm":[-90,90],"tolerance_planes_mm":[-60,60],
            "disks":2,"nominal_only":True}

def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    a=c.parse_args();sys.path.insert(0,a.freecad_lib)
    if a.create_training:
        if a.step.exists():c.error("STEP уже существует.")
        shape().exportStep(str(a.step))
    else:
        print(json.dumps(audit(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))

if __name__=="__main__":
    main()
