"""Номинальный профиль после гибки: дуги, толщина, отверстия нормальны к полкам."""
import argparse
from hashlib import sha256
import json
from math import pi
from pathlib import Path
import sys
from z_bracket_model import geometry, shift, validate, S,W,R,HOLES

def profile(second=-90):
    p,c,q,d,t=geometry(second)
    def side(h):
        r=[(shift(x,a+pi/2,h),shift(y,a+pi/2,h)) for x,y,a in (p,q,t)]
        return [(r[0][0],r[0][1]),(r[0][1],shift(c,(p[2]+q[2])/2+pi/2,h-(R+S/2)),r[1][0]),
                (r[1][0],r[1][1]),
                (r[1][1],shift(d,(q[2]+t[2])/2+pi/2,h+(1 if second<0 else -1)*(R+S/2)),r[2][0]),
                (r[2][0],r[2][1])]
    return side(S/2),side(-S/2)

def nominal(second=-90):
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    left,right=profile(second)
    chain=left+[(left[-1][-1],right[-1][-1])]+[seg[::-1] for seg in reversed(right)]+[(right[0][0],left[0][0])]
    def vec(p):
        return V(p[0],0,p[1])
    edges=[Part.makeLine(*map(vec,e)) if len(e)==2 else Part.Arc(*map(vec,e)).toShape() for e in chain]
    solid=Part.Face(Part.Wire(edges)).extrude(V(0,W,0))
    for (p,_,a),(distance,y,diameter) in zip(geometry(second)[::2],HOLES):
        x,z=shift(p,a,distance)
        u,v=shift((0,0),a+pi/2,1)
        solid=solid.cut(Part.makeCylinder(diameter/2,S+2,V(x-u*(S/2+1),y,z-v*(S/2+1)),V(u,0,v)))
    return solid.removeSplitter()

def audit(path,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:
        raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:
        raise ValueError("STEP_SOLID")
    b=nominal()
    if g.cut(b).Volume+b.cut(g).Volume>1e-5:
        raise ValueError("STEP_FOLDS_OR_HOLES")
    terminal=geometry()[-1]
    return {"terminal_xz_mm":terminal[1],"terminal_tangent_deg":-30,"volume_mm3":g.Volume,
            "k_confirmed_by_geometry":False}

def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    p=c.parse_args();sys.path.insert(0,p.freecad_lib)
    if p.create_training:
        if p.step.exists():c.error("Не перезаписывать существующий STEP.")
        nominal().exportStep(str(p.step))
    else:
        try:
            print(json.dumps(audit(p.step,json.loads(p.requirements.read_text())),ensure_ascii=False))
        except (ValueError,RuntimeError,OSError) as exc:
            c.error(str(exc))

if __name__=="__main__":
    main()
