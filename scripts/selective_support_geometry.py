"""Номинальный STEP сборочного комплекта с одним установленным кольцом."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from selective_fit import installed

NAME="Опора осевая"
ID="СПУРВ.0037"
ROWS=[(1,"Корпус",1),(2,"Вал",1),(3,"Втулка левая",1),(4,"Втулка правая",1),
      (5,"Кольцо 3,900",1),(6,"Кольцо 4,000",1),(7,"Кольцо 4,100",1)]
# Координаты x0, x1, внутренний, внешний радиусы. Грани зазора — x=30 и 30,2.
SECTIONS={1:[(0,50,18,35)],2:[(-12,60,0,12),(22,26,12,18)],
          3:[(0,22,12,18)],4:[(30.2,50,12,18)],6:[(26,30,12,17)]}

def definition():
    rows=[dict(position=p,designation=f"{ID}.{p:02}",name=n,qty=q,
               note="Подбор" if p>=5 else "") for p,n,q in ROWS]
    select=dict(designation=ID,revision="01",gap_id="axial_ring_to_right_bush",
                tt_ref="ТТ 1",mode="exactly_one",limits_um=[180,220],
                positions={str(r["position"]):r["designation"] for r in rows[4:]})
    return dict(designation=ID,revision="01",name=NAME,manufacturing_release_allowed=False,
                rows=rows,selection=select)

def selection(r):
    s=r["selection"]
    return {**s,"positions":{int(p):n for p,n in s["positions"].items()}}

def validate(r):
    if any(r.get(k)!=v for k,v in definition().items()) or r["manufacturing_release_allowed"] is not False:
        raise ValueError("SELECTIVE_SUPPORT_CONTRACT")

def bodies():
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    def shell(a,b,i,o):
        origin=V(a,0,0); axis=V(1,0,0)
        out=Part.makeCylinder(o,b-a,origin,axis)
        return out.cut(Part.makeCylinder(i,b-a,origin,axis)) if i else out
    result={}
    for p,s in SECTIONS.items():
        a,*rest=[shell(*item) for item in s]
        for b in rest:a=a.fuse(b)
        result[p]=a.removeSplitter()
    return result

def audit(path,r):
    import FreeCAD
    import Part
    validate(r)
    if sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("STEP_HASH")
    g=Part.read(str(path))
    expected=bodies()
    if g.isNull() or not g.isValid() or len(g.Solids)!=len(expected):
        raise ValueError("SELECTIVE_STEP_OCCURRENCE")
    used={}
    for p,q in expected.items():
        matches=[i for i,t in enumerate(g.Solids) if abs(t.Volume-q.Volume)<1e-5
                 and t.cut(q).Volume+q.cut(t).Volume<1e-6]
        if len(matches)!=1 or matches[0] in used.values():
            raise ValueError("SELECTIVE_STEP_BINDING")
        used[p]=matches[0]
    ring=g.Solids[used[6]];stop=g.Solids[used[4]]
    def end(shape,x):
        return [f for f in shape.Faces if isinstance(f.Surface,Part.Plane)
                and max(abs(f.BoundBox.XMin-x),abs(f.BoundBox.XMax-x))<1e-7]
    if len(end(ring,30))!=1 or len(end(stop,30.2))!=1:
        raise ValueError("SELECTIVE_STEP_GAP_TARGET")
    gap=round(stop.BoundBox.XMin-ring.BoundBox.XMax,6)
    return {**installed(selection(r),r["rows"],{p:1 for p in used}),
            "gap_mm":gap,"solids":len(used),"measurement_from_nominal":False}

def main():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("step",type=Path);c.add_argument("requirements",type=Path)
    c.add_argument("--freecad-lib",required=True);c.add_argument("--create-training",action="store_true")
    a=c.parse_args();sys.path.insert(0,a.freecad_lib)
    if a.create_training:
        if a.step.exists():c.error("STEP уже существует.")
        import FreeCAD,Part
        Part.Compound(list(bodies().values())).exportStep(str(a.step))
    else:
        print(json.dumps(audit(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))

if __name__=="__main__":
    main()
