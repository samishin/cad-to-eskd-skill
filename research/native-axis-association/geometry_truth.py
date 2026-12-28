"""Generate and independently reimport a parametric plate for a native CAD test."""
import hashlib
import json
from pathlib import Path
import tempfile
import FreeCAD as App
import Part

V = App.Vector
STAGES = (("s0_initial",30,30),("s1_move_A",33,30),("s2_move_B",33,27),("s3_restore",30,30))

def build():
    d=App.newDocument("AxisWitness")
    stock=d.addObject("Part::Box","Stock")
    stock.Length,stock.Width,stock.Height=80,50,12
    current=stock
    for name,y in (("A",12),("B",38)):
        h=d.addObject("Part::Cylinder","Hole"+name)
        h.Radius,h.Height=3,14
        h.Placement.Base=V(30,y,-1)
        obj=d.addObject("Part::Cut","Cut"+name)
        obj.Base,obj.Tool=current,h
        current=obj
    d.recompute()
    return d

def measure(shape):
    if not shape.isValid() or len(shape.Solids)!=1:
        raise ValueError("not a single valid solid")
    def eq(a,b):return abs(a-b)<1e-6
    b=shape.optimalBoundingBox()
    if not all(eq(x,y) for x,y in zip((b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax),(0,80,0,50,0,12))):
        raise ValueError("wrong stock or coordinate frame")
    holes={}
    for f in shape.Faces:
        a=f.Surface
        if not isinstance(a,Part.Cylinder):continue
        box=f.optimalBoundingBox()
        if not all(eq(x,y) for x,y in ((a.Radius,3),(abs(a.Axis.z),1),(box.ZMin,0),(box.ZMax,12))):
            raise ValueError("wrong diameter, direction or depth")
        y=round(a.Center.y,6)
        if y in holes:raise ValueError("duplicate feature")
        holes[y]=round(a.Center.x,6)
    if set(holes)!={12,38}:raise ValueError("wrong transverse spacing or feature set")
    return {"A":holes[12],"B":holes[38],"stock_x":80,"dia":6}

def generate(out):
    original=build()
    p=out/"parametric-plate.FCStd"
    original.saveAs(str(p))
    App.closeDocument(original.Name)
    d=App.openDocument(str(p))
    evidence={}
    for label,a,b in STAGES:
        for i,x in (("A",a),("B",b)):
            hole=d.getObject("Hole"+i)
            old_y=hole.Placement.Base.y
            hole.Placement.Base=V(x,old_y,-1)
        d.recompute()
        model=d.CutB.Shape
        assert measure(model)=={"A":a,"B":b,"stock_x":80,"dia":6}
        path=out/(label+".step")
        model.exportStep(str(path))
        reread=measure(Part.read(str(path)))
        assert reread==measure(model)
        evidence[label]=dict(**reread,step_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    # Restoring is proven geometrically, not by requiring STEP header bytes to match.
    assert measure(Part.read(str(out/"s0_initial.step")))==measure(Part.read(str(out/"s3_restore.step")))
    App.closeDocument(d.Name)
    return evidence

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    p=parser.parse_args().out
    p.mkdir(parents=True,exist_ok=False)
    print(json.dumps(generate(p),indent=2))
