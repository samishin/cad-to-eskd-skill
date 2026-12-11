"""Две половины ломаного вертикального разреза: измерение STEP через B-Rep."""
import argparse
from hashlib import sha256
from math import hypot
import json
from pathlib import Path
import sys


def measure(path, lib, create):
    sys.path.insert(0,str(lib))
    import FreeCAD as A
    import Part
    v=A.Vector

    if create:
        if path.exists():
            raise ValueError("Не перезаписываю STEP.")
        body=Part.makeCylinder(70,24)
        for x,y,d,depth in ((-30,0,10,24),(40,30,12,15),(40,30,20,5)):
            body=body.cut(Part.makeCylinder(d/2,depth,v(x,y,24-depth)))
        body.removeSplitter().exportStep(str(path))
    body=Part.read(str(path))
    if len(body.Solids)!=1 or not body.isValid():
        raise ValueError("Требуется одно валидное тело.")
    groups={}
    for face in body.Faces:
        a=face.Surface
        if isinstance(a,Part.Plane):
            continue
        if not isinstance(a,Part.Cylinder) or abs(abs(a.Axis.z)-1)>1e-6:
            raise ValueError("Неподдерживаемая форма или наклон оси.")
        key=tuple(round(n,6) for n in (a.Center.x,a.Center.y))
        dims=tuple(round(n,6) for n in (a.Radius,face.BoundBox.ZMin,face.BoundBox.ZMax))
        groups.setdefault(key,set()).add(dims)
    if len(groups)!=3 or len(groups.get((0,0),()))!=1:
        raise ValueError("Не определены наружный цилиндр и две отдельные оси.")
    R,bottom,top=groups.pop((0,0)).pop()
    if bottom!=0:
        raise ValueError("Нижняя грань не совпала с локальным нулём.")
    axes=sorted(groups)
    a,b=axes
    if not (a[0]<0 and a[1]==0 and b[0]>0 and b[1]>0 and len(groups[a])==1 and len(groups[b])==2):
        raise ValueError("Геометрия не соответствует узкому учебному профилю.")
    expected=Part.makeCylinder(R,top)
    for x,y in axes:
        for r,z0,z1 in groups[x,y]:
            expected=expected.cut(Part.makeCylinder(r,z1-z0,v(x,y,z0)))
    gaps=(body.cut(expected).Volume,expected.cut(body).Volume)
    if max(map(abs,gaps))>1e-6:
        raise ValueError("Неучтённый объём в STEP.")

    def slice_half(direction,lo,hi,offset=0):
        dx,dy=direction
        corners=[v(x*dx-offset*dy,x*dy+offset*dx,z)
                 for x,z in ((lo,-1),(hi,-1),(hi,top+1),(lo,top+1))]
        section=body.common(Part.Face(Part.makePolygon(corners+corners[:1])))
        return [[(round(w.Point.x*dx+w.Point.y*dy,6),round(w.Point.z,6))
                  for w in e.Vertexes] for e in section.Edges]
    direction=tuple(z/hypot(*b) for z in b)
    left=slice_half((1,0),-R-1,0)
    right=slice_half(direction,0,R+1)
    if not all(len(e)==2 for e in left+right):
        raise ValueError("Ожидались прямолинейные следы стенок.")
    return {"step_sha256":sha256(path.read_bytes()).hexdigest(),"radius":R,"top":top,"axes":axes,"branches":[(-1,0),direction],
            "ports":[sorted(groups[p]) for p in axes],"cuts":[left,right],"gaps_mm3":gaps,
            "offaxis_right":slice_half(direction,0,R+1,3)}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",action="store_true")
    args=cli.parse_args()
    print(json.dumps(measure(args.step,args.freecad_lib,args.create_training),ensure_ascii=False))
