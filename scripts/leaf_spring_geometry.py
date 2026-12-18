"""Авторская учебная модель; жёсткость и пригодность для изготовления не подтверждает."""
from math import cos, sin, pi, isclose
from pathlib import Path
import argparse
from hashlib import sha256
import json
import sys
A=pi/6
R=14
h=.8
start=33
span=(8-2*R*(1-cos(A)))/sin(A)
x2=start+2*R*sin(A)+span*cos(A)
centers=((9,-6),(19,6))


def profile(offset,y):
    # +offset — верхний эквидистантный контур средней линии.
    v=lambda p:V(p[0],y,p[1])
    c1=(start,R)
    c2=(x2,8-R)
    first=lambda t:v((c1[0]+(R-offset)*sin(t),c1[1]-(R-offset)*cos(t)))
    second=lambda t:v((c2[0]-(R+offset)*sin(t),c2[1]+(R+offset)*cos(t)))
    return [
        Part.makeLine(v((0,offset)),first(0)),
        Part.Arc(first(0),first(A/2),first(A)).toShape(),
        Part.makeLine(first(A),second(A)),
        Part.Arc(second(A),second(A/2),second(0)).toShape(),
        Part.makeLine(second(0),v((110,8+offset))),
    ]


def stock():
    u,l=profile(h,-12),profile(-h,-12)
    edges=u+[Part.makeLine(u[-1].valueAt(u[-1].LastParameter),l[-1].valueAt(l[-1].LastParameter))]
    edges+=l[::-1]+[Part.makeLine(l[0].valueAt(0),u[0].valueAt(0))]
    contour=Part.Wire(Part.__sortEdges__(edges))
    assert contour.isClosed()
    return Part.Face(contour).extrude(V(0,24,0))


def model(points):
    s=stock()
    for x,y in points:
        s=s.cut(Part.makeCylinder(2,4,V(x,y,-2),V(0,0,1))).removeSplitter()
    return s


def verify(p):
    s=Part.read(str(p))
    if not s.isValid() or len(s.Solids)!=1:raise ValueError("SPRING_SOLID")
    circle=[]; profile=[]
    for f in s.Faces:
        a=f.Surface
        if not isinstance(a,Part.Cylinder):continue
        if abs(a.Axis.z)>.999:
            circle.append((round(a.Center.x,7),round(a.Center.y,7),round(a.Radius,7)))
        elif abs(a.Axis.y)>.999:
            profile.append(round(a.Radius,7))
    if sorted(circle)!=[(9,-6,2),(19,6,2)]:raise ValueError("SPRING_HOLE_ADDRESS")
    if sorted(profile)!=[13.2,13.2,14.8,14.8]:raise ValueError("SPRING_TRANSITION_PROFILE")
    expected=model(centers)
    if max(abs(s.cut(expected).Volume),abs(expected.cut(s).Volume))>=1e-6:
        raise ValueError("SPRING_SHAPE")
    volume=(start+2*R*A+span+110-x2)*1.6*24-2*pi*2**2*1.6
    if not isclose(s.Volume,volume,rel_tol=0,abs_tol=1e-6):raise ValueError("SPRING_VOLUME")
    return dict(volume=s.Volume, radii=sorted(profile),hole_centers=sorted(circle),
                arc1_start=start,arc2_end=x2,rise=8,l=110,width=24,thickness=1.6)


def import_cad():
    global Part,V
    import FreeCAD
    import Part
    V=FreeCAD.Vector


def measured(step,req):
    digest=sha256(step.read_bytes()).hexdigest()
    if digest!=req.get("step_sha256"):
        raise ValueError("SPRING_PAIR")
    report=verify(step)
    # Сравнение целого тела в verify уже связывает эквидистанты с импортом.
    def coords(offset):
        return [[(v.x,v.z) for v in edge.discretize(Number=16)] for edge in profile(offset,0)]
    report["contour_xz"]=[coords(h),coords(-h)]
    report["step_sha256"]=digest
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",type=Path);p.add_argument("requirements",type=Path)
    p.add_argument("--freecad-lib",default="/usr/lib/freecad/lib")
    a=p.parse_args()
    sys.path.insert(0,a.freecad_lib)
    import_cad()
    print(json.dumps(measured(a.step,json.loads(a.requirements.read_text()))))
