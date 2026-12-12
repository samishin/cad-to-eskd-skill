"""STEP эксцентриковой втулки: измерение цилиндров и продольного среза."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def shape(part, vector, dims):
    od,flange,length,shoulder,bore,counter,depth,offset=dims
    base=part.makeCylinder(od/2,length).fuse(part.makeCylinder(flange/2,shoulder))
    base=base.cut(part.makeCylinder(bore/2,length,vector(offset,0,0)))
    return base.cut(part.makeCylinder(counter/2,depth,vector(offset,0,length-depth))).removeSplitter()


def read(path, lib, create=None):
    sys.path.insert(0,str(lib))
    import FreeCAD
    import Part
    v=FreeCAD.Vector
    if create is not None:
        if path.exists():
            raise ValueError("Не перезаписываю STEP.")
        shape(Part,v,(60,64,30,5,40,44,8,create)).exportStep(str(path))
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:
        raise ValueError("Нужно одно валидное тело.")
    groups={}
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Plane):
            continue
        if not isinstance(a,Part.Cylinder) or abs(abs(a.Axis.z)-1)>1e-8:
            raise ValueError("Неизвестный тип поверхности или непараллельные оси.")
        key=tuple(round(q,8) for q in (a.Center.x,a.Center.y))
        dims=tuple(round(q,8) for q in (a.Radius,f.BoundBox.ZMin,f.BoundBox.ZMax))
        groups.setdefault(key,set()).add(dims)
    if len(groups)!=2 or (0,0) not in groups or any(len(rows)!=2 for rows in groups.values()):
        raise ValueError("Не найдены две раздельные оси с двумя ступенями на каждой.")
    outer=sorted(groups.pop((0,0)))
    ((e,y),internal),=groups.items()
    (od,ext0,L),(flange,bottom,h)=outer
    (bore,bore0,z),(counter,step,top)=sorted(internal)
    if not (e>0 and y==0 and bottom==bore0==0 and L==top and h==ext0
            and 0<h<step<L and z==step and bore<counter<od<flange and e+counter<od):
        raise ValueError("Оси, ступени или порядок поверхностей не соответствуют эталону.")
    dims=(2*od,2*flange,L,h,2*bore,2*counter,L-step,e)
    rebuilt=shape(Part,v,dims)
    if max(abs(body.cut(rebuilt).Volume),abs(rebuilt.cut(body).Volume))>1e-6:
        raise ValueError("В STEP осталась непроверенная геометрия.")
    boundary=[v(x,0,z) for x,z in ((-35,-1),(35,-1),(35,L+1),(-35,L+1),(-35,-1))]
    sec=body.common(Part.Face(Part.makePolygon(boundary)))
    wires=[[(round(k.Point.x,8),round(k.Point.z,8)) for k in w.OrderedVertexes] for w in sec.Wires]
    if sorted(map(len,wires))!=[8,8]:
        raise ValueError("Не подтверждены две восьмиугольные области разреза.")
    # Снимок для воспроизводимости PDF не должен зависеть от стартовой вершины OCC.
    def canon(poly):
        return min(tuple(p[i:]+p[:i]) for p in (poly,poly[::-1]) for i in range(len(p)))
    return {"size":dims,"section":sorted(map(canon,wires)),
            "step_sha256":sha256(path.read_bytes()).hexdigest()}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",type=float,metavar="E")
    a=cli.parse_args()
    print(json.dumps(read(a.step,a.freecad_lib,a.create_training),ensure_ascii=False))
