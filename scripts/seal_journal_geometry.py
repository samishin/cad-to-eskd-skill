"""Номинальный профиль учебного вала с отдельной рабочей шейкой."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

OUTER=[(0,19),(1,20),(30,20),(30,18),(34,18),(34,20),(57,20),
       (57,26),(69,26),(70,25),(70,14),(94,14),(95,13)]
BORE=[(95,5),(77,5),(77,0)]
KEY={"designation":"СПУРВ.0039","name":"Вал уплотнительный","revision":"01",
     "material":"Сталь 45 ГОСТ 1050-2013","manufacturing_release_allowed":False,
     "seal_zone_um":[11100,12900],"contact_center_um":12000,"center_tolerance_um":400,
     "axial_travel_um":350,"contact_half_width_um":150,"max_abs_angle_deg":.05,
     "lengths_mm":[30,34,57,70,95,18],"diameters_mm":[40,36,40,52,28,10],
     "chamfers_mm":1,"finish_ra":[.32,1.6,3.2,6.3]}


def validate(r):
    if any(r.get(k)!=v for k,v in KEY.items()) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("SEAL_CONTRACT")
    span=r["center_tolerance_um"]+r["axial_travel_um"]+r["contact_half_width_um"]
    if r["seal_zone_um"] != [r["contact_center_um"]-span,r["contact_center_um"]+span]:
        raise ValueError("SEAL_CHAIN")


def solid(outer=None):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    points=[V(x,r,0) for x,r in [(0,0),*(OUTER if outer is None else outer),*BORE,(0,0)]]
    return Part.Face(Part.makePolygon(points)).revolve(V(),V(1,0,0),360)


def audit(path,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:
        raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:
        raise ValueError("STEP_SOLID")
    b=solid()
    if g.cut(b).Volume+b.cut(g).Volume>1e-6:
        raise ValueError("STEP_FORM")
    cylinders=sorted([round(f.BoundBox.XMin,6),round(f.BoundBox.XMax,6),round(f.Surface.Radius*2,6)]
        for f in g.Faces if isinstance(f.Surface,Part.Cylinder) and abs(abs(f.Surface.Axis.x)-1)<1e-9)
    if cylinders!=[[1,30,40],[30,34,36],[34,57,40],[57,69,52],[70,94,28],[77,95,10]]:
        raise ValueError("STEP_CYLINDERS")
    return {"cylinders":cylinders,"volume_mm3":round(g.Volume,8),"actual_lead_known":False}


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
