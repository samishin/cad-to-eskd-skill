"""Собственная учебная деталь: измерение STEP и сверка реконструкции."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from math import hypot

def geometry(lib, step, create=False):
    sys.path.insert(0,str(lib))
    import FreeCAD as A
    import Part
    v=A.Vector
    # z=0 — задний торец. Это авторские номиналы, не данные из чужого листа.
    def body(r=(30,45), b=(18,22,24), z=(24,38,44,48,58), h=3.5, p=37):
        st,fl,g0,g1,end=z
        s=Part.makeCylinder(r[0],fl).fuse(Part.makeCylinder(r[1],end-fl,v(0,0,fl)))
        for rr,lo,hi in ((b[0],0,st),(b[1],st,end),(b[2],g0,g1)):
            s=s.cut(Part.makeCylinder(rr,hi-lo,v(0,0,lo)))
        for x,y in ((p,0),(0,p),(-p,0),(0,-p)):
            s=s.cut(Part.makeCylinder(h,end-fl,v(x,y,fl)))
        return s.removeSplitter()
    if create:
        body().exportStep(str(step))
    s=Part.read(str(step))
    if not s.isValid() or len(s.Solids)!=1 or len(s.Solids[0].Faces)!=len(s.Faces):
        raise ValueError("STEP не является одним валидным телом.")
    cyl=set()
    for f in s.Faces:
        a=f.Surface; box=f.BoundBox
        if isinstance(a,Part.Plane) and box.ZLength<1e-5:
            continue
        if not isinstance(a,Part.Cylinder) or abs(abs(a.Axis.z)-1)>1e-5:
            raise ValueError("Поддерживаются только осевые цилиндры и торцы.")
        cyl.add(tuple(round(q,6) for q in (a.Center.x,a.Center.y,a.Radius,box.ZMin,box.ZMax)))
    axis=[c[2:] for c in cyl if c[:2]==(0,0)]
    holes=[c for c in cyl if c[:2]!=(0,0)]
    planes=sorted({n for _,a,b in axis for n in (a,b)})
    if len(planes)!=6 or len(axis)!=6 or len(holes)!=4 or planes[0]!=0:
        raise ValueError("Другое число элементов или иная схема.")
    _,st,fl,g0,g1,end=planes
    def one(a,b):
        values=[r for r,l,h in axis if (l,h)==(a,b)]
        if len(values)!=1:raise ValueError("Не доказан единственный цилиндр на заданном интервале.")
        return values[0]
    rear,front,small,groove=one(0,fl),one(fl,end),one(0,st),one(g0,g1)
    seat=one(st,g0)
    if seat!=one(g1,end):raise ValueError("Посадочные пояски разного диаметра.")
    p=round(hypot(*holes[0][:2]),6);h=holes[0][2]
    targets={(p,0),(0,p),(-p,0),(0,-p)}
    if {a[:2] for a in holes}!=targets or any(a[2:]!=(h,fl,end) for a in holes):
        raise ValueError("Не подтверждён массив сквозных отверстий.")
    if not (0<small<seat<groove<rear<p-h<p+h<front):
        raise ValueError("Несовместимые радиусы для этого профиля.")
    m=body((rear,front),(small,seat,groove),(st,fl,g0,g1,end),h,p)
    gaps=[s.cut(m).Volume,m.cut(s).Volume]
    if max(map(abs,gaps))>1e-5:raise ValueError("Измеренные элементы не закрывают STEP.")
    return dict(rear=rear,front=front,small=small,seat=seat,groove=groove,
                st=st,fl=fl,g0=g0,g1=g1,end=end,h=h,p=p,
                gap_mm3=gaps,step_sha256=sha256(step.read_bytes()).hexdigest())

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",action="store_true")
    args=cli.parse_args()
    if args.create_training and args.step.exists():cli.error("Не перезаписываю существующий STEP.")
    print(json.dumps(geometry(args.freecad_lib,args.step,args.create_training),ensure_ascii=False,indent=2))
