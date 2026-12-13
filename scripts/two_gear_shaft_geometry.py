"""Экспериментальная геометрия: два эвольвентных венца без внешнего аддона."""

import argparse
import cmath
from hashlib import sha256
import json
from math import atan2, degrees, hypot, radians
from pathlib import Path
import sys

from gear_handedness import handedness
from gear_span import geometry, span

TEETH = 30
BETA = radians(20)
PARAM = (2,TEETH,radians(20),BETA)
INTERVALS = {"А": (24,38), "Б": (62,76)}
AXIAL = (0,8,24,38,62,76,98,110)


def load(freecad_lib, partdesign=None):
    sys.path.insert(0,str(freecad_lib))
    if partdesign is not None:
        sys.path[:0] = [str(partdesign),str(partdesign.parent)]
    import FreeCAD,Part
    return FreeCAD,Part


def build(path,fc,partdesign):
    if path.exists():
        raise ValueError("GEAR_EXPORT: выходной STEP уже существует.")
    App,Part=load(fc,partdesign)
    import _PartDesign
    from fcgear import involute,fcgear
    v=App.Vector
    g=geometry(*PARAM)
    module=g["module_transverse"]
    make=fcgear.FCWireBuilder()
    # Нормальные радиальные высоты переводим в коэффициенты торцового генератора.
    involute.CreateExternalGear(make,module,TEETH,degrees(g["alpha_transverse"]),split=True,
                                addCoeff=2/module,dedCoeff=2.5/module,filletCoeff=.38,shiftCoeff=0)
    wire=Part.Wire([o.toShape() for o in make.wire])
    if not wire.isClosed() or not wire.isValid():
        raise ValueError("GEAR_PROFILE: торцовый контур не замкнут или невалиден.")
    doc=App.newDocument("TwoGearShaft")
    try:
        wheels=[]
        for index,(a,b) in enumerate(INTERVALS.values()):
            body=doc.addObject("PartDesign::Body","Wheel"+str(index))
            profile=body.newObject("PartDesign::Feature","Profile")
            profile.Shape=wire.copy()
            doc.recompute()
            h=body.newObject("PartDesign::AdditiveHelix","Helix")
            h.Profile=profile
            axis=next(o for o in body.Origin.OriginFeatures if o.Name.startswith("Z_Axis"))
            h.ReferenceAxis=(axis,[""])
            h.Mode=0  # шаг спирали за оборот и высота
            h.Pitch=g["lead"]
            h.Height=b-a
            h.LeftHanded=bool(index)
            h.Reversed=False
            h.Refine=True
            doc.recompute()
            s=h.Shape.copy()
            if s.isNull() or not s.isValid() or len(s.Solids)!=1:
                raise ValueError("GEAR_HELIX: не получено одно валидное тело.")
            s.translate(v(0,0,a))
            wheels.append(s)
        shaft=Part.makeCylinder(20,90,v(0,0,8)).fuse(Part.makeCylinder(15,8)).fuse(
            Part.makeCylinder(16,12,v(0,0,98)))
        if any(shaft.common(wheel).Volume<=0 for wheel in wheels):
            raise ValueError("GEAR_FUSE: венец не пересекается с валом по объёму.")
        whole=shaft.multiFuse(wheels).removeSplitter()
        if not whole.isValid() or len(whole.Solids)!=1:
            raise ValueError("GEAR_FUSE: вал не является одним валидным телом.")
        whole.exportStep(str(path))
    finally:
        App.closeDocument(doc.Name)


def read(path,fc):
    App,Part=load(fc)
    v=App.Vector
    s=Part.read(str(path))
    if not s.isValid() or len(s.Solids)!=1:
        raise ValueError("GEAR_REOPEN: нужен один валидный STEP solid.")
    g=geometry(*PARAM)
    axial=set()
    journals=set()
    for face in s.Faces:
        a=face.Surface
        b=face.BoundBox
        if isinstance(a,Part.Plane) and abs(abs(a.Axis.z)-1)<1e-8:
            axial.add(round(b.ZMin,5))
        if (isinstance(a,Part.Cylinder) and abs(abs(a.Axis.z)-1)<1e-8
                and hypot(a.Center.x,a.Center.y)<1e-7):
            journals.add((round(2*a.Radius,6),round(b.ZMin,5),round(b.ZMax,5)))
    if axial!=set(AXIAL) or journals!={(30,0,8),(40,8,24),(40,38,62),(40,76,98),(32,98,110)}:
        raise ValueError("GEAR_SHAFT: плоскости или шейки вне задания.")
    found={}
    for tag,(a,b) in INTERVALS.items():
        phases=[]
        meas=[]
        for z in (a+1,a+5,a+9,b-1):
            sec=s.section(Part.makePlane(80,80,v(-40,-40,z)))
            points=sec.section(Part.makeCircle(g["diameter"]/2,v(0,0,z))).Vertexes
            if len(points)!=2*TEETH:
                raise ValueError("GEAR_FLANKS: не подтверждены обе боковины всех зубьев.")
            angles=[atan2(p.Point.y,p.Point.x) for p in points]
            harmonic=sum(cmath.exp(2j*TEETH*t) for t in angles)/len(angles)
            if abs(harmonic)<.9:
                raise ValueError("GEAR_FLANKS: не подтверждён период двух пересечений.")
            phases.append((z,degrees(cmath.phase(harmonic))/(2*TEETH)))
            # Радиусы стыков кривых в сечении, не габарит координат.
            rad=[hypot(p.Point.x,p.Point.y) for p in sec.Vertexes]
            root,tip=2*min(rad),2*max(rad)
            if abs(g["tip_diameter"]-tip)>.008 or abs(g["root_diameter"]-root)>.008:
                raise ValueError("GEAR_RADII: вершины или впадины вне проверенной аппроксимации.")
            meas.append((z,root,tip,len(points)))
        d=handedness(phases,2*TEETH,g["diameter"],21)
        expect=20 if tag=="А" else -20
        if not d["beta_interval_deg"][0]<expect<d["beta_interval_deg"][1]:
            raise ValueError("GEAR_NATIVE_HAND: знак или угол не соответствует этому венцу.")
        d.update(slices=meas, span=span(*PARAM,4,b-a))
        if not d["span"]["feasible"]:
            raise ValueError("GEAR_NATIVE_SPAN: W не помещается на венце.")
        found[tag]=d
    return dict(axial=sorted(axial),journals=sorted(journals),rims=found,volume_mm3=s.Volume,
                step_sha256=sha256(path.read_bytes()).hexdigest(),manufacturing_release_allowed=False)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",type=Path,metavar="PARTDESIGN_DIRECTORY")
    a=cli.parse_args()
    if a.create_training:
        build(a.step,a.freecad_lib,a.create_training)
    print(json.dumps(read(a.step,a.freecad_lib),ensure_ascii=False))
