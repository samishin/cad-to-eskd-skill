"""Два тела, соосные половины одного номинального цилиндра."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

def validate(r):
    if (r["designation"],r["name"],r["material"],r["revision"],r["size_mm"],r["bore_mm"],
        r["axis_x_mm"],r["ra_um"],r["match_marking"],r["drawing_profile"])!=(
        "СПУРВ.0035","Направляющая разъёмная","Сталь 45 ГОСТ 1050-2013","01",[112,76,60],
        [40,0,.020],[56,.080],1.6,"same_observed_pair_id_both_halves","gost_r_2_109_10_1_6"
    ) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("PAIR_CONTRACT")

def nominal(centers=(56,56),d=40,one=False):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    halves=[]
    for sign,x in zip((-1,1),centers):
        a,b=(-25,-30) if sign<0 else (0,0)
        g=Part.makeBox(112,25,76,V(0,a,0))
        for u in (0,98):g=g.fuse(Part.makeBox(14,30,76,V(u,b,0)))
        g=g.cut(Part.makeCylinder(d/2,76,V(x,0,0)))
        for u in (7,105):
            for z in (18,58):
                g=g.cut(Part.makeCylinder(4,60,V(u,-30,z),V(0,1,0)))
        halves.append(g.removeSplitter())
    return halves[0] if one else Part.Compound(halves)

def audit(p,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(p.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(p))
    if g.isNull() or not g.isValid() or len(g.Solids)!=2:raise ValueError("STEP_TWO_HALVES")
    actual=sorted(g.Solids,key=lambda t:t.BoundBox.YMin)
    axes=[]
    for body,sign in zip(actual,(-1,1)):
        bb=body.BoundBox
        if abs(bb.YMax if sign<0 else bb.YMin)>1e-8:raise ValueError("STEP_SEAM")
        outer=[f.Surface for f in body.Faces if isinstance(f.Surface,Part.Cylinder)
               and abs(abs(f.Surface.Axis.z)-1)<1e-9]
        if len(outer)!=1:raise ValueError("STEP_BORE")
        a=outer[0]
        axes.append([a.Center.x,a.Center.y,2*a.Radius])
    if any(abs(x-y)>1e-7 for x,y in zip(*axes)):raise ValueError("STEP_BORE_NOT_SHARED")
    for a,b in zip(actual,nominal().Solids):
        if a.cut(b).Volume+b.cut(a).Volume>1e-5:raise ValueError("STEP_NOMINAL")
    return {"body_roles":["lower","upper"],"common_bore_mm":axes[0][2],
            "common_axis_x_mm":axes[0][0],"pair_id_from_geometry":False}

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
