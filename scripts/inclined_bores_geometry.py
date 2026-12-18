"""Адреса устьев и сечения двух наклонных цилиндрических стенок после импорта STEP."""
import argparse
from hashlib import sha256
import json
from math import acos, degrees, hypot, isclose, radians, tan
from pathlib import Path
import sys

BORES = ((20,15,1),(60,45,-1))
SIZE = (80,60,12)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(Part,V,step,req):
    digest=sha256(step.read_bytes()).hexdigest()
    require(digest==req.get("step_sha256"),"INCLINED_PAIR: STEP и паспорт не согласованы.")
    shape=Part.read(str(step))
    require(shape.isValid() and len(shape.Solids)==1,"INCLINED_SOLID")
    b=Part.Compound(shape.Vertexes).BoundBox
    require(all(abs(a-e)<1e-6 for a,e in zip(
        (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax),(0,0,0,*SIZE))),"INCLINED_SIZE")
    expected=Part.makeBox(*SIZE)
    walls=sorted([f for f in shape.Faces if isinstance(f.Surface,Part.Cylinder)],
                 key=lambda f:f.Surface.Center.y)
    require(len(walls)==2,"INCLINED_CYLINDERS: устья не доказывают цилиндрические стенки.")
    result=[]
    near=lambda a,b:isclose(a,b,abs_tol=1e-7,rel_tol=0)
    for wall,(x,y,sign) in zip(walls,BORES):
        c=wall.Surface
        n=c.Axis if c.Axis.z<0 else -c.Axis
        require(n.z<-.5,"INCLINED_AXIS")
        top=c.Center+n*((12-c.Center.z)/n.z)
        bottom=c.Center+n*((0-c.Center.z)/n.z)
        target=V(sign*.5,0,-(3**.5)/2)
        require((top-V(x,y,12)).Length<1e-7 and (n-target).Length<1e-7 and
                near(c.Radius,5) and near(bottom.x,x+sign*12*tan(radians(30))),
                "INCLINED_ADDRESS: изменился диаметр, вход или направление к выходу.")
        expected=expected.cut(Part.makeCylinder(5,32,top-8*target,target))
        rings=[]
        low=5*hypot(n.x,n.y)/abs(n.z)
        high=12/abs(n.z)-low
        for depth in (2,7,11.8,low-.0001,low+.0001,high-.0001,high+.0001):
            p=top+n*depth
            u=V(0,1,0);v=n.cross(u)
            pts=[p+20*a*u+20*b*v for a,b in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
            edges=wall.section(Part.Face(Part.makePolygon(pts))).Edges
            require(bool(edges),"INCLINED_RING: нет пересечения со стенкой.")
            for e in edges:
                require(isinstance(e.Curve,Part.Circle) and near(e.Curve.Radius,5)
                        and (e.Curve.Center-p).Length<1e-6,"INCLINED_RING_CIRCLE")
            closed=Part.Wire(Part.__sortEdges__(edges)).isClosed()
            sweep=sum(e.Length for e in edges)/5
            z=depth*abs(n.z);a=5*hypot(n.x,n.y)
            formula=2*(acos(max(-1,(z-12)/a))-acos(min(1,z/a)))
            require(closed==(low<depth<high) and near(sweep,formula),"INCLINED_RING_COVERAGE")
            rings.append([round(depth,9),round(degrees(sweep),7),closed])
        result.append(dict(top=[round(top.x,9),round(top.y,9)],
                           bottom_x=round(bottom.x,9),angle_deg=round(degrees(acos(abs(n.z))),8),
                           bore_mm=round(c.Radius*2,9),sign=sign,rings=rings))
    errors=[abs(shape.cut(expected).Volume),abs(expected.cut(shape).Volume)]
    require(max(errors)<1e-6 and abs(shape.Volume-expected.Volume)<1e-6,"INCLINED_BREP")
    return dict(step_sha256=digest,bores=result,brep_delta_mm3=errors)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",type=Path);p.add_argument("requirements",type=Path)
    p.add_argument("--freecad-lib",default="/usr/lib/freecad/lib")
    a=p.parse_args()
    sys.path.insert(0,a.freecad_lib)
    import FreeCAD
    import Part
    print(json.dumps(verify(Part,FreeCAD.Vector,a.step,json.loads(a.requirements.read_text()))))


if __name__=="__main__":
    main()
