"""Номинальный STEP учебного фланцевого вала, ось X."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

# Левая шейка, база, бурт, фланец, узкий наружный пояс фланца.
OUTER = [(0,12),(20,12),(20,15),(58,15),(58,22),(70,22),(70,36),
         (82,36),(82,34),(84,34)]
BORE = [(84,22),(82,22),(82,6),(50,6),(50,0)]

def validate(r):
    expected = dict(designation="СПУРВ.0036", name="Вал фланцевый", revision="01",
                    material="Сталь 45 ГОСТ 1050-2013", manufacturing_release_allowed=False,
                    surface_id="annulus_x84_r22_r34", datum_axis="neck_x20_x58",
                    path_diameter_mm=60, limit_mm=.02, kind="circular_face_runout",
                    lengths_mm=[84,20,58,70,2,2,32],
                    diameters_mm=[24,30,44,72,68,44,12],
                    finish_ra=[.8,1.6,3.2,6.3])
    if any(r.get(k)!=v for k,v in expected.items()) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("RUNOUT_CONTRACT")

def solid():
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    pts=[V(x,y,0) for x,y in [(0,0),*OUTER,*BORE,(0,0)]]
    return Part.Face(Part.makePolygon(pts)).revolve(V(0,0,0),V(1,0,0),360)

def audit(path,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:raise ValueError("STEP_SOLID")
    b=solid()
    if g.cut(b).Volume+b.cut(g).Volume>1e-6:raise ValueError("STEP_FORM")
    a=[f for f in g.Faces if isinstance(f.Surface,Part.Plane)
       and abs(f.BoundBox.XMin-84)<1e-8 and abs(f.BoundBox.XMax-84)<1e-8]
    if len(a)!=1 or len(a[0].Wires)!=2:raise ValueError("STEP_RUNOUT_FACE")
    radii=sorted(e.Curve.Radius for e in a[0].Edges if isinstance(e.Curve,Part.Circle))
    if len(radii)!=2 or max(abs(a-b) for a,b in zip(radii,[22,34]))>1e-8:
        raise ValueError("STEP_RUNOUT_FACE")
    d=[f for f in g.Faces if isinstance(f.Surface,Part.Cylinder)
       and abs(f.Surface.Radius-15)<1e-8 and abs(f.BoundBox.XMin-20)<1e-8
       and abs(f.BoundBox.XMax-58)<1e-8 and abs(abs(f.Surface.Axis.x)-1)<1e-9]
    if len(d)!=1:raise ValueError("STEP_DATUM_NECK")
    return {"face_radii_mm":radii,"controlled_x_mm":84,"datum_x_mm":[20,58],
            "actual_runout_known":False}

def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    a=c.parse_args();sys.path.insert(0,a.freecad_lib)
    if a.create_training:
        if a.step.exists():c.error("STEP уже существует.")
        solid().exportStep(str(a.step))
    else:
        print(json.dumps(audit(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))

if __name__=="__main__":
    main()
