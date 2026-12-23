"""Reopen the original synthetic fixture and pin the addressed surfaces."""
import argparse, json, math, sys
from pathlib import Path
from hashlib import sha256
ID="СПУРВ.0054"
def validate(r):
    expected={"designation":ID,"revision":"01","blank":[90,64,25],"pocket":[64,40,15],
       "bore_centers":[[-15,0],[15,0]],"bore_diameter":8,"zone_floor_y":[-10,10],
       "zone_wall":{"bore":1,"z":[5,15]},"tolerance":{"linear":.2,"depth":.1,"diameter":.05},
       "floor_ra_before_coating":3.2,"material":None,"coating":None}
    if any(k not in r or r[k]!=v for k,v in expected.items()) or r.get("manufacturing_release_allowed") is not False:
        raise ValueError("COATING_UNSUPPORTED_REQUIREMENTS")
def read(file,r):
    import FreeCAD as A, Part
    v=A.Vector
    validate(r)
    if sha256(file.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("COATING_STEP_HASH")
    s=Part.read(str(file))
    if not s.isValid() or len(s.Solids)!=1 or len(s.Faces)!=13:raise ValueError("COATING_GEOMETRY_TOPOLOGY")
    # Independent reference B-Rep: reject interior changes between discrete probes.
    e=Part.makeBox(90,64,25,v(-45,-32,0)).cut(Part.makeBox(64,40,11,v(-32,-20,15)))
    for x in (-15,15):e=e.cut(Part.makeCylinder(4,17,v(x,0,-1)))
    if s.cut(e).Volume>1e-6 or e.cut(s).Volume>1e-6:raise ValueError("COATING_GEOMETRY_VOLUME")
    sections=[]
    for z in (2,7,10,14):
        section=s.section(Part.makePlane(110,90,v(-55,-45,z)))
        hits=sorted((round(q.Curve.Center.x,7),round(q.Curve.Center.y,7),round(q.Curve.Radius,7))
                    for q in section.Edges if isinstance(q.Curve,Part.Circle))
        if hits!=[(-15,0,4),(15,0,4)]:raise ValueError("COATING_GEOMETRY_AXES")
        sections.append(hits)
    floor=[f for f in s.Faces if f.BoundBox.ZLength<1e-7 and abs(f.BoundBox.ZMin-15)<1e-7]
    if len(floor)!=1:raise ValueError("COATING_GEOMETRY_FLOOR")
    areas=[]
    for x,dy in ((-15,0),(15,0),(-15,3)):
        wall=[f for f in s.Faces if isinstance(f.Surface,Part.Cylinder) and abs(f.Surface.Center.x-x)<1e-7]
        if len(wall)!=1 or abs(wall[0].BoundBox.ZLength-15)>1e-7:raise ValueError("COATING_GEOMETRY_WALL")
        areas.append(floor[0].common(Part.makePlane(64,20,v(-32,-10+dy,15))).Area+
              wall[0].common(Part.makeBox(10,10,10,v(x-5,-5,5))).Area)
    if any(abs(a-(1280+48*math.pi))>1e-6 for a in areas):raise ValueError("COATING_ZONE_AREA")
    return {"areas_mm2":areas,"sections":sections,"solid_count":1,"manufacturing_release_allowed":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("step",type=Path);p.add_argument("requirements",type=Path);p.add_argument("--freecad-lib",required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib);print(json.dumps(read(a.step,json.loads(a.requirements.read_text()))))
