"""Измерить наружный конус и ступени соосной учебной втулки в STEP."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def build(Part,v,z,h,H,R,b,c,r0,r1):
    return Part.makeCylinder(R,h).fuse(Part.makeCone(r0,r1,H-h,v(0,0,h))).cut(
        Part.makeCylinder(b,H)).cut(Part.makeCylinder(c,z)).removeSplitter()


def read(path,lib,create=False):
    sys.path.insert(0,str(lib))
    import FreeCAD,Part
    v=FreeCAD.Vector
    if create:
        if path.exists():
            raise ValueError("STEP уже существует.")
        build(Part,v,6,8,48,29,8,12,20,18).exportStep(str(path))
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:
        raise ValueError('CONE_BODY: нужно одно валидное тело.')
    def q(value):
        return round(value,8)
    cylinders=[]
    cones=[]
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Plane):
            continue
        if (not isinstance(a,(Part.Cylinder,Part.Cone)) or
                abs(abs(a.Axis.z)-1)>1e-8 or q(a.Center.x)!=0 or q(a.Center.y)!=0):
            raise ValueError('CONE_TYPE: неподдерживаемая поверхность или несоосность.')
        lo,hi=q(f.BoundBox.ZMin),q(f.BoundBox.ZMax)
        if isinstance(a,Part.Cone):
            ends=[(q(p.Point.z),q(p.Point.Length**2-p.Point.z**2)) for p in f.Vertexes]
            cones.append((lo,hi,q(min(r for z,r in ends if z==lo)**.5),
                              q(min(r for z,r in ends if z==hi)**.5)))
        else:
            cylinders.append((q(a.Radius),lo,hi))
    (b,b0,H),(c,c0,z),(R,R0,h)=sorted(cylinders)
    (lo,hi,r0,r1),=cones
    if not (b0==z and c0==R0==0 and lo==h and hi==H and 0<z<h<H and b<c<r1<r0<R):
        raise ValueError('CONE_ORDER: не подтверждены ступени и направление конуса.')
    rebuilt=build(Part,v,z,h,H,R,b,c,r0,r1)
    if max(abs(body.cut(rebuilt).Volume),abs(rebuilt.cut(body).Volume))>1e-6:
        raise ValueError('CONE_BODY: лишняя или недостающая геометрия.')
    rect=[v(x,0,k) for x,k in ((-R-2,-1),(R+2,-1),(R+2,H+1),(-R-2,H+1),(-R-2,-1))]
    sec=body.common(Part.Face(Part.makePolygon(rect)))
    def canon(w):
        p=[(q(k.Point.z),q(k.Point.x)) for k in w.OrderedVertexes]
        return min(tuple(a[i:]+a[:i]) for a in (p,p[::-1]) for i in range(len(p)))
    wires=sorted(canon(w) for w in sec.Wires)
    if list(map(len,wires))!=[8,8]:
        raise ValueError('CONE_SECTION: ожидались две отдельные области разреза.')
    plane=Part.makePlane(2*R+4,2*R+4,v(-R-2,-R-2,18))
    control=body.section(plane)
    if len(control.Edges)!=2 or not all(isinstance(e.Curve,Part.Circle) for e in control.Edges):
        raise ValueError('CONE_CONTROL: нет двух кругов в фиксированном сечении.')
    slice_diameter=max(q(2*e.Curve.Radius) for e in control.Edges)
    return {'size':[z,h,H,2*R,2*b,2*c,2*r0,2*r1],'section':wires,'slice18_diameter':slice_diameter,
            'step_sha256':sha256(path.read_bytes()).hexdigest()}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('step',type=Path)
    p.add_argument('--freecad-lib',type=Path,required=True)
    p.add_argument('--create-training',action='store_true')
    a=p.parse_args()
    print(json.dumps(read(a.step,a.freecad_lib,a.create_training),ensure_ascii=False))
