"""Авторский фланец: STEP, цилиндрические элементы и независимый срез А–А."""
import argparse
from hashlib import sha256
import json
from math import cos, radians, sin
from pathlib import Path
import sys


def measure(path, lib, create=False):
    sys.path.insert(0,str(lib))
    import FreeCAD
    import Part
    v=FreeCAD.Vector
    if create:
        if path.exists():
            raise ValueError("Не перезаписываю STEP.")
        body=Part.makeCylinder(70,18)
        holes=[(0,0,15),(22,0,2.5)]
        for n,r,a,s in ((6,50,12,4),(4,32,-18,3)):
            for k in range(n):
                u=radians(a+k*360/n)
                holes.append((r*cos(u),r*sin(u),s))
        for x,y,r in holes:
            body=body.cut(Part.makeCylinder(r,18,v(x,y,0)))
        body.removeSplitter().exportStep(str(path))
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:
        raise ValueError("Нужно одно валидное тело.")
    bounds=body.BoundBox
    t=round(bounds.ZLength,6)
    if abs(bounds.ZMin)>1e-6:
        raise ValueError("Не совпали нижняя плоскость и локальный ноль эталона.")
    cylinders={}
    for face in body.Faces:
        a=face.Surface
        if isinstance(a,Part.Plane):
            continue
        if not isinstance(a,Part.Cylinder) or abs(abs(a.Axis.z)-1)>1e-6 or abs(face.BoundBox.ZLength-t)>1e-6:
            raise ValueError("Не все отверстия сквозные и параллельны Z.")
        cylinders.setdefault(round(a.Radius,6),set()).add(tuple(round(n,8) for n in (a.Center.x,a.Center.y)))
    if {r:len(c) for r,c in cylinders.items()}!={70:1,15:1,2.5:1,3:4,4:6}:
        raise ValueError("Не найдены наружная, центральная, установочная и две группы цилиндров.")
    center,=cylinders[70]
    pin,=cylinders[2.5]
    if center!=(0,0) or cylinders[15]!={center} or pin[0]<=0 or pin[1]!=0:
        raise ValueError("Эталонный вид ориентирован через ось установочного отверстия.")
    target=Part.makeCylinder(70,t)
    for r,points in cylinders.items():
        if r!=70:
            for x,y in points:
                target=target.cut(Part.makeCylinder(r,t,v(x,y,0)))
    if max(target.cut(body).Volume,body.cut(target).Volume)>1e-6:
        raise ValueError("В CAD есть геометрия, не охваченная профилем.")
    outline=[v(x,0,z) for x,z in ((-71,-1),(71,-1),(71,t+1),(-71,t+1),(-71,-1))]
    section=body.common(Part.Face(Part.makePolygon(outline)))
    lines=[sorted((round(q.Point.x,6),round(q.Point.z,6)) for q in e.Vertexes) for e in section.Edges]
    if len(lines)!=12 or not all(len(e)==2 for e in lines):
        raise ValueError("Разрез не подтвердил две отдельные сквозные полости.")
    return {"step_sha256":sha256(path.read_bytes()).hexdigest(),"center":center,"pin":pin,
            "height":t,"diameter":140,"central":30,"pin_diameter":5,
            "outer":sorted(cylinders[4]),"inner":sorted(cylinders[3]),"cut":sorted(lines)}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",action="store_true")
    args=cli.parse_args()
    print(json.dumps(measure(args.step,args.freecad_lib,args.create_training),ensure_ascii=False))
