"""Одна ступенчатая учебная деталь: прямобочные шлицы и конусный сбег."""

import argparse
from hashlib import sha256
import json
from math import hypot, sin
from pathlib import Path
import sys

START, FULL_END, RUN_END, STEP, END = 16,166,174,196,212
N, ROOT, TIP, FLANK = 8,18,20,7


def build(Part,v,full_end=FULL_END):
    core=Part.makeCylinder(ROOT,RUN_END-START,v(0,0,START))
    tail=Part.makeCylinder(17.5,STEP-RUN_END,v(0,0,RUN_END))
    left=Part.makeCylinder(15,START)
    right=Part.makeCylinder(14,END-STEP,v(0,0,STEP))
    envelope=Part.makeCylinder(TIP,full_end-START,v(0,0,START)).fuse(
        Part.makeCone(TIP,ROOT,RUN_END-full_end,v(0,0,full_end)))
    teeth=[]
    for i in range(N):
        bar=Part.makeBox(8,FLANK,RUN_END-START,v(15,-FLANK/2,START))
        bar.rotate(v(),v(0,0,1),i*360/N)
        teeth.append(bar.common(envelope))
    return core.multiFuse([left,tail,right,*teeth]).removeSplitter()


def departure(target_mm_per_100,s=100,r=19):
    return r*sin(target_mm_per_100*s/(r*100))


def read(path,lib,create=False):
    sys.path.insert(0,str(lib))
    import FreeCAD,Part
    v=FreeCAD.Vector
    if create:
        if path.exists():raise ValueError("SPLINE_EXPORT: STEP уже существует.")
        build(Part,v).exportStep(str(path))
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:
        raise ValueError("SPLINE_SOLID: нужно одно валидное тело.")
    r=lambda n:round(n,6)
    conics=[]
    cylinders=[]
    flanks=[]
    caps=[]
    for f in body.Faces:
        a=f.Surface
        b=f.BoundBox
        if isinstance(a,Part.Plane):
            if r(abs(a.Axis.z))==1:
                caps.append(r(b.ZMin))
            elif r(a.Axis.z)==0 and r(b.ZMin)==START and r(b.ZMax)==RUN_END:
                flanks.append(abs(r(a.Position.x*a.Axis.x+a.Position.y*a.Axis.y)))
            else:
                raise ValueError("SPLINE_FLANK: плоскость боковины или граница шлица неверна.")
        elif isinstance(a,(Part.Cylinder,Part.Cone)):
            if hypot(a.Center.x,a.Center.y)>1e-7 or r(abs(a.Axis.z))!=1:
                raise ValueError("SPLINE_AXIS: поверхность не соосна.")
            box=(r(b.ZMin),r(b.ZMax))
            if isinstance(a,Part.Cone):
                conics.append(box)
            else:
                cylinders.append((r(a.Radius),*box))
        else:
            raise ValueError("SPLINE_FLANK: неподдерживаемая поверхность.")
    if set(caps)!={0,START,RUN_END,STEP,END} or len(flanks)!=2*N or set(flanks)!={FLANK/2}:
        raise ValueError("SPLINE_FLANK: неверны шаг, количество или ширина плоских боковин.")
    if len(conics) not in (N,N+1) or set(conics)!={(FULL_END,RUN_END)}:
        raise ValueError("SPLINE_RUNOUT: STEP не подтверждает границу полного профиля и сбега.")
    tips=[c for c in cylinders if c[0]==TIP]
    if len(tips)!=N or set(tips)!={(TIP,START,FULL_END)}:
        raise ValueError("SPLINE_LENGTH: не подтверждены вершины полного профиля.")
    if {c for c in cylinders if c[0]!=TIP}!={(15,0,START),(ROOT,START,RUN_END),(17.5,RUN_END,STEP),(14,STEP,END)}:
        raise ValueError("SPLINE_DIAMETER: диаметры шеек или впадин не подтверждены.")
    ideal=build(Part,v)
    if body.cut(ideal).Volume+ideal.cut(body).Volume>1e-6:
        raise ValueError("SPLINE_SHAPE: не подтверждены фаза восьми шлицев или форма сбега.")

    def section(z):
        plane=Part.makePlane(55,55,v(-27.5,-27.5,z))
        f,=body.common(plane).Faces
        return f

    face=section(80)
    if len(face.Wires)!=1:
        raise ValueError("SPLINE_SECTION: неожиданная форма поперечного сечения.")
    # Собираем реальные дуги и стороны сечения для векторного изображения.
    edges=[]
    for e in face.OuterWire.OrderedEdges:
        points=[(r(p.x),r(p.y)) for p in e.discretize(Number=9 if isinstance(e.Curve,Part.Circle) else 2)]
        if e.Orientation=="Reversed":points.reverse()
        edges.append(points)
    for a,b in zip(edges,edges[1:]+edges[:1]):
        if hypot(a[-1][0]-b[0][0],a[-1][1]-b[0][1])>1e-5:
            raise ValueError("SPLINE_SECTION: несвязный контур.")
    for z,tip in ((17,20),(165,20),(170,19),(175,17.5)):
        sec=section(z)
        measured=max(hypot(p.Point.x,p.Point.y) for p in sec.Vertexes)
        if abs(measured-tip)>1e-5:
            raise ValueError("SPLINE_SECTION: неожиданный радиус в контрольном сечении.")
    return dict(axial=[0,START,FULL_END,RUN_END,STEP,END], edges=edges,diameters=[30,36,40,35,28],
                teeth=N,width=FLANK, flank_faces=len(flanks), volume_mm3=body.Volume,
                step_sha256=sha256(path.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",action="store_true")
    a=cli.parse_args()
    print(json.dumps(read(a.step,a.freecad_lib,a.create_training),ensure_ascii=False))
