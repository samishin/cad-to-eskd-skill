"""Два разноуровневых по плану отверстия с разными окончаниями."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def run(step,lib,create=False):
    sys.path.insert(0,str(lib))
    import FreeCAD as A
    import Part
    v=A.Vector

    def build(L,W,T,ports):
        body=Part.makeBox(L,W,T)
        for p in ports:
            for dia,depth in ((p["bore"],p["depth"]),(p["counter"],p["counter_depth"])):
                body=body.cut(Part.makeCylinder(dia/2,depth,v(p["x"],p["y"],T-depth)))
        return body.removeSplitter()

    if create:
        build(116,72,34,[dict(x=32,y=22,bore=10,depth=34,counter=24,counter_depth=6),
                         dict(x=84,y=50,bore=14,depth=22,counter=28,counter_depth=9)]).exportStep(str(step))
    solid=Part.read(str(step))
    if not solid.isValid() or len(solid.Solids)!=1 or len(solid.Faces)!=len(solid.Solids[0].Faces):
        raise ValueError("STEP должен содержать одно валидное тело.")
    bounds=solid.BoundBox
    if max(abs(x) for x in (bounds.XMin,bounds.YMin,bounds.ZMin))>1e-6:
        raise ValueError("Не подтверждён локальный ноль плиты.")
    L,W,T=(round(x,6) for x in (bounds.XLength,bounds.YLength,bounds.ZLength))
    axes={}
    for face in solid.Faces:
        a=face.Surface
        b=face.BoundBox
        if isinstance(a,Part.Plane):
            continue
        if not isinstance(a,Part.Cylinder) or abs(abs(a.Axis.z)-1)>1e-6:
            raise ValueError("Не поддерживается непараллельная оси Z цилиндрическая грань.")
        key=round(a.Center.x,6),round(a.Center.y,6)
        axes.setdefault(key,set()).add(tuple(round(n,6) for n in (2*a.Radius,b.ZMin,b.ZMax)))
    if len(axes)!=2 or any(len(spans)!=2 for spans in axes.values()):
        raise ValueError("Не найдено два разных двухступенчатых отверстия.")
    ports=[]
    for (x,y),spans in sorted(axes.items()):
        (bore,z0,join),(counter,start,top)=sorted(spans)
        if join!=start or top!=T or not 0<=z0<join<T or not 0<bore<counter:
            raise ValueError("Не подтверждены общая граница ступеней и глубины.")
        if min(x,y,L-x,W-y)<=counter/2:
            raise ValueError("Отверстие вскрывает боковую поверхность.")
        ports.append(dict(x=x,y=y,bore=bore,depth=T-z0,counter=counter,counter_depth=T-start,
                          termination="through" if z0==0 else "blind"))
    a,b=ports
    if not (a["termination"]=="through" and b["termination"]=="blind"
            and b["x"]-a["x"]>(a["counter"]+b["counter"])/2 and b["y"]!=a["y"]):
        raise ValueError("Нужны невырожденные смещённые оси: сквозное слева, глухое справа.")
    expected=build(L,W,T,ports)
    gaps=[solid.cut(expected).Volume,expected.cut(solid).Volume]
    if max(abs(x) for x in gaps)>1e-5:
        raise ValueError("Признаки не восстанавливают импортированный STEP.")
    return dict(size_mm=[L,W,T],ports=ports,gaps_mm3=gaps,step_sha256=sha256(step.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",action="store_true")
    p=cli.parse_args()
    if p.create_training and p.step.exists():
        cli.error("Не перезаписываю существующую модель.")
    print(json.dumps(run(p.step,p.freecad_lib,p.create_training),ensure_ascii=False,indent=2))
