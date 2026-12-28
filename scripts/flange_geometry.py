"""Геометрия фланца со ступицей: независимая реконструкция из STEP."""
import argparse
from hashlib import sha256
import json
from math import hypot,atan2,cos,sin,tau,isfinite
from pathlib import Path
import sys
from probe_contract import ProfileMismatch, ProfileUnsupported, ProbeSourceChanged

KEYS={"outer","hub","bore","holes","pcd","total","plate"}
EPS=2e-5

def measure(step, req, lib):
    if set(req)!={"step_sha256","source","designation","material","tolerances_mm","roughness_um"}:
        raise ValueError("Нужны материал и явные требования учебного фланца.")
    digest=sha256(step.read_bytes()).hexdigest()
    if digest!=req["step_sha256"] or any(not isinstance(req[k],str) or not req[k].strip() for k in ("source","designation","material")):
        raise ValueError("Требования не привязаны к ревизии STEP.")
    tol,rough=req["tolerances_mm"],req["roughness_um"]
    if (set(tol)!=KEYS or set(rough)!={"bore_ra","back_ra"}
        or not all(type(x) in (float,int) and isfinite(x) and 0<x<=1 for x in tol.values())
        or not all(type(x) in (float,int) and isfinite(x) and 0<x<=25 for x in rough.values())):
        raise ValueError("Не задан один из допусков или шероховатость нужной поверхности.")
    g=geometry_only(step,lib)
    if sha256(step.read_bytes()).hexdigest()!=digest:raise ValueError("STEP изменился при проверке.")
    return {"requirements":req,**g}

def geometry_only(step,lib):
    """Exact same geometry/reconstruction gate, without engineering requirements."""
    sys.path.insert(0,str(lib))
    import FreeCAD as A
    import Part
    v=A.Vector
    digest=sha256(step.read_bytes()).hexdigest()
    sh=Part.read(str(step))
    if sh.isNull() or not sh.isValid() or len(sh.Solids)!=1 or len(sh.Faces)!=len(sh.Solids[0].Faces):
        raise ProfileUnsupported("Ожидался один валидный STEP-солид.")
    planes=set(); cyl={}
    for f in sh.Faces:
        a=f.Surface; box=f.BoundBox
        if isinstance(a,Part.Plane) and box.ZLength<EPS:
            planes.add(round((box.ZMin+box.ZMax)/2,6))
        elif isinstance(a,Part.Cylinder) and abs(abs(a.Axis.z)-1)<EPS:
            k=tuple(round(x,6) for x in (a.Center.x,a.Center.y,a.Radius,box.ZMin,box.ZMax))
            cyl[k]=(float(a.Center.x),float(a.Center.y))
        else:
            raise ProfileUnsupported("Неподдерживаемые поверхности: этот профиль не для фасок, пазов или косых отверстий.")
    if len(planes)!=3:raise ProfileMismatch("Нужны три торца по Z: задний, уступ и передний.")
    z0,z1,z2=sorted(planes)
    if abs(z0)>EPS:raise ProfileUnsupported("Установите начало Z на задний торец.")
    outer=[x for x in cyl if x[3:]==(z0,z1) and hypot(*x[:2])<EPS]
    hub=[x for x in cyl if x[3:]==(z1,z2) and hypot(*x[:2])<EPS]
    bore=[x for x in cyl if x[3:]==(z0,z2) and hypot(*x[:2])<EPS]
    if not(len(outer)==len(hub)==len(bore)==1):
        centres={(p[0],p[1]) for p in cyl if p[3:]==(z0,z1)} & {(p[0],p[1]) for p in cyl if p[3:]==(z1,z2)} & {(p[0],p[1]) for p in cyl if p[3:]==(z0,z2)}
        if centres and all(hypot(*p)>=EPS for p in centres):
            raise ProfileUnsupported("Соосный центр смещён от начала XY; автоматическое преобразование системы координат не поддержано.")
        raise ProfileMismatch("Не доказаны соосные наружный цилиндр, ступица и сквозное отверстие.")
    ro,rh,rb=(x[0][2] for x in (outer,hub,bore))
    holes=sorted(set(cyl)-{outer[0],hub[0],bore[0]},key=lambda p:atan2(p[1],p[0])%tau)
    n=len(holes)
    if n not in (4,6,8):raise ProfileMismatch("Поддерживается один массив из 4, 6 или 8 отверстий.")
    # Use unrounded STEP axis centres for reconstruction, not rounded diagonal keys.
    # Radial estimate is rotation invariant for the classification gate; after proving
    # X phase, use exact paired extrema to preserve reconstruction fidelity.
    rp=max(hypot(*cyl[p]) for p in holes)
    rr=holes[0][2]
    targets=[(rp*cos(i*tau/n),rp*sin(i*tau/n)) for i in range(n)]
    angle0=atan2(holes[0][1],holes[0][0])
    regular_targets=[(rp*cos(angle0+i*tau/n),rp*sin(angle0+i*tau/n)) for i in range(n)]
    if not all(abs(p[2]-rr)<EPS and p[3:]==(z0,z1) for p in holes) or any(
        sum(hypot(p[0]-x,p[1]-y)<EPS for p in holes)!=1 for x,y in regular_targets):
        raise ProfileMismatch("Массив неравномерный или не сквозной.")
    if any(sum(hypot(p[0]-x,p[1]-y)<EPS for p in holes)!=1 for x,y in targets):
        raise ProfileUnsupported("Массив равномерный, но не ориентирован первой парой вдоль X; поворот модели не выполняется.")
    xs=[cyl[p][0] for p in holes]
    rp=(max(xs)-min(xs))/2
    targets=[(rp*cos(i*tau/n),rp*sin(i*tau/n)) for i in range(n)]
    if any(sum(hypot(p[0]-x,p[1]-y)<EPS for p in holes)!=1 for x,y in targets):
        raise ProfileMismatch("Массив неравномерный после расчёта по точной паре осей X.")
    if not (20<=rb<rh-4 and rh+rr+4<rp<ro-rr-4 and ro<=65 and 5<=z1<=25 and z1+5<=z2<=42 and 3<=rr<=6):
        raise ProfileUnsupported("Геометрия вне проверенного окна однолистовой компоновки.")
    m=Part.makeCylinder(ro,z1).fuse(Part.makeCylinder(rh,z2-z1,v(0,0,z1))).cut(Part.makeCylinder(rb,z2))
    for x,y in targets:m=m.cut(Part.makeCylinder(rr,z1,v(x,y,0)))
    if not m.isValid() or len(m.Solids)!=1:raise ProfileUnsupported("Не подтверждена реконструкция.")
    gaps=[abs(sh.cut(m).Volume),abs(m.cut(sh).Volume)]
    if max(gaps)>1e-4 or abs(m.Volume-sh.Volume)>1e-4:raise ProfileMismatch("Осталась геометрия, не закрытая размерной схемой.")
    if sha256(step.read_bytes()).hexdigest()!=digest:raise ProbeSourceChanged("STEP изменился при проверке.")
    return {"diameters":{"outer":2*ro,"hub":2*rh,"bore":2*rb,"holes":2*rr,"pcd":round(2*rp,5)},
            "total":z2,"plate":z1,"hole_centers":[[round(x,6),round(y,6)] for x,y in targets],
            "reconstruction_gap_mm3":gaps,"release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    a=cli.parse_args()
    try: print(json.dumps(measure(a.step,json.loads(a.requirements.read_text()),a.freecad_lib),ensure_ascii=False,indent=2))
    except (ValueError,OSError) as exc:cli.exit(2,str(exc)+"\n")
