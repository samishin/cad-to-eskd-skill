"""Проверка номинальной опоры и опорного участка на общей грани подошвы."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

def validate(r):
    if (r["designation"],r["name"],r["material"],r["revision"],r["size_mm"],
        r["recess_mm"],r["hole_mm"],r["datum"],r["perpendicularity_mm"])!=(
        "СПУРВ.0032","Опора","Сталь 45 ГОСТ 1050-2013","01",[120,60,40],
        [12,6],[58,30,18],{"id":"А","face":"sole_z0","from_end":"stepped_x0",
        "x_mm":[10,40],"y_mm":[0,60]},.05) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("DATUM_CONTRACT")

def nominal(right_step=False):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    return (Part.makeBox(120,60,40)
            .cut(Part.makeBox(12,60,6,V(108 if right_step else 0,0,34)))
            .cut(Part.makeCylinder(9,40,V(58,30,0))).removeSplitter())

def audit(p,r):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    validate(r)
    if sha256(p.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(p))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:raise ValueError("STEP_SOLID")
    b=nominal()
    if g.cut(b).Volume+b.cut(g).Volume>1e-5:raise ValueError("STEP_FORM_OR_ORIENTATION")
    soles=[f for f in g.Faces if isinstance(f.Surface,Part.Plane)
           and max(abs(f.BoundBox.ZMin),abs(f.BoundBox.ZMax))<1e-7]
    if len(soles)!=1:raise ValueError("STEP_SOLE")
    datum=r["datum"]
    (x,X),(y,Y)=datum["x_mm"],datum["y_mm"]
    face=Part.makePlane(X-x,Y-y,V(x,y,0))
    if abs(face.common(soles[0]).Area-(X-x)*(Y-y))>1e-5:raise ValueError("STEP_DATUM_AREA")
    holes=[f.Surface for f in g.Faces if isinstance(f.Surface,Part.Cylinder)]
    if not holes or any(max(abs(c.Center.x-58),abs(c.Center.y-30),abs(c.Radius-9),
                            abs(abs(c.Axis.z)-1))>1e-7 for c in holes):
        raise ValueError("STEP_BORE_AXIS")
    return {"size_mm":[120,60,40],"bore_mm":[58,30,18],"datum_x_mm":[x,X],
            "sole_faces":1,"datum_area_mm2":face.Area,"as_built_inspection":False}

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
