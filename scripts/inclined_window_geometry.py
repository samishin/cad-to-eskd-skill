"""Наклонное окно из переводов профиля и предварительный геометрический отсев."""

import argparse
from hashlib import sha256
import json
from math import atan, degrees, sqrt
from pathlib import Path
import sys

Z=(0,6,12,18,24)
NOMINAL=(-3,-1.5,0,1.5,3)
BENT=(-3,-2.5,2,.5,3)


def body(centers):
    from FreeCAD import Vector as V
    import Part

    def wire(x,z):
        rn=.5/sqrt(2)
        pts=[(-2.5,-6),(2.5,-6),(3,-5.5),(3,5.5),(2.5,6),(-2.5,6),(-3,5.5),(-3,-5.5)]
        mids={1:(2.5+rn,-5.5-rn),3:(2.5+rn,5.5+rn),5:(-2.5-rn,5.5+rn),7:(-2.5-rn,-5.5-rn)}
        def v(p):
            return V(p[0]+x,p[1],z)
        edges=[]
        for i,p in enumerate(pts):
            q=pts[(i+1)%len(pts)]
            edges.append(Part.Arc(v(p),v(mids[i]),v(q)).toShape() if i in mids else Part.makeLine(v(p),v(q)))
        return Part.Wire(edges)

    if tuple(centers)==NOMINAL:
        # Единственный линейчатый интервал, а не аппроксимация ступенями.
        stations=(0,4)
    else:
        stations=range(5)
    tool=Part.makeLoft([wire(centers[i],Z[i]) for i in stations],True,True)
    result=Part.makeBox(70,48,24,V(-35,-24,0)).cut(tool).removeSplitter()
    if not result.isValid() or len(result.Solids)!=1:
        raise ValueError("Не построено корректное учебное тело.")
    return result


def inspect(path):
    from FreeCAD import Vector as V  # FreeCAD должен загружаться раньше Part.
    import Part

    g=Part.read(str(path))
    if g.isNull() or not g.isValid() or len(g.Solids)!=1:
        raise ValueError("Некорректное STEP-тело.")
    sections=[]
    for z in Z:
        hole=Part.makePlane(40,30,V(-20,-15,z)).cut(g)
        if len(hole.Faces)!=1 or len(hole.Edges)!=8 or abs(hole.Area-(71+.25*3.141592653589793))>1e-6:
            raise ValueError(f"Z={z}: не подтверждён замкнутый профиль окна 6×12 с R0,5.")
        bb=hole.BoundBox
        sections.append([round(x,7) for x in (bb.XMin,bb.XMax,bb.YMin,bb.YMax)])
    box=g.BoundBox
    return g,dict(sections_mm=sections,bounds_mm=[box.XLength,box.YLength,box.ZLength],
                  volume_mm3=g.Volume,center_mm=list(g.Solids[0].CenterOfMass))


def screen(readback, edge_uncertainty_mm=0):
    """Только односторонний тест: сечение вне торцевой огибающей исключает маршрут."""
    if not 0 <= edge_uncertainty_mm <= .1:
        raise ValueError("Не задана область неопределённости учебной пробы.")
    sections=readback["sections_mm"]
    first,last=sections[0],sections[-1]
    result=[]
    for z,c in zip(Z,sections):
        expected=[a+(b-a)*z/24 for a,b in zip(first,last)]
        result.append(max(expected[0]-c[0],c[1]-expected[1],expected[2]-c[2],c[3]-expected[3],0))
    reserve=max(0,max(result)-2*edge_uncertainty_mm)
    return dict(conclusion="fixed_straight_wire_excluded" if reserve>1e-7 else "no_sampled_obstruction",
                gap_mm=round(max(result),7),min_gap_mm=round(reserve,7),station_gaps_mm=result,
                chord_angle_deg=degrees(atan(((last[0]+last[1])-(first[0]+first[1]))/48)),
                process_confirmed=False)


def catalog_limit(rows, operating_z_mm, *, z_parameter_confirmed):
    """Не интерполирует рекламные точки и не принимает толщину детали за Z."""
    if z_parameter_confirmed is not True:
        return None
    matches=[angle for z,angle in rows if z==operating_z_mm]
    return matches[0] if len(matches)==1 else None


def audit(path,req):
    if sha256(path.read_bytes()).hexdigest()!=req["step_sha256"]:
        raise ValueError("STEP_HASH")
    g,metrics=inspect(path)
    diagnostic=screen(metrics,.05)
    if diagnostic["conclusion"]=="fixed_straight_wire_excluded":
        raise ValueError(f"STEP_INTERNAL_UNDERCUT: {diagnostic['gap_mm']:.2f} мм.")
    nominal=body(NOMINAL)
    if nominal.cut(g).Volume+g.cut(nominal).Volume>1e-6:
        raise ValueError("STEP_NOMINAL: сечения совпали, но полного совпадения тела нет.")
    return dict(metrics,diagnostic=diagnostic,manufacturing_release_allowed=False)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path)
    cli.add_argument("--freecad-lib",required=True)
    cli.add_argument("--create-training",choices=("nominal","bent"))
    p=cli.parse_args()
    sys.path.insert(0,p.freecad_lib)
    try:
        if p.create_training:
            if p.step.exists():
                raise ValueError("Не перезаписывать существующий STEP.")
            body(NOMINAL if p.create_training=="nominal" else BENT).exportStep(str(p.step))
            return
        print(json.dumps(audit(p.step,json.loads(p.requirements.read_text())),ensure_ascii=False))
    except (OSError,ValueError,RuntimeError) as exc:
        cli.error(str(exc))


if __name__=="__main__":
    main()
