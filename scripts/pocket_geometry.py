"""Проверка модели фрезерованной плиты с одним глухим карманом."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
from probe_contract import ProfileMismatch, ProfileUnsupported, ProbeSourceChanged
from math import isfinite

E=1e-5
FIELDS={"length","width","thickness","pocket_length","pocket_width","offset_x","offset_y","depth","plan_radius","floor_radius"}

def rounded_tool(P,V,x0,y0,z0,w,h,height,r,blend):
    def box(x,y,a,b):return P.makeBox(a,b,height,V(x,y,z0))
    def cyl(x,y):return P.makeCylinder(r,height,V(x,y,z0))
    a=box(x0+r,y0,w-2*r,h).fuse(box(x0,y0+r,w,h-2*r))
    for x in (x0+r,x0+w-r):
        for y in (y0+r,y0+h-r):
            a=a.fuse(cyl(x,y))
    a=a.removeSplitter()
    if blend:
        bottom=[e for e in a.Edges if abs(e.BoundBox.ZMin-z0)<E and e.BoundBox.ZLength<E]
        if len(bottom)!=8:raise ValueError("Не доказана цепь восьми кромок дна.")
        a=a.makeFillet(blend,bottom)
    return a

def read(step,req,lib):
    dg=sha256(step.read_bytes()).hexdigest()
    if dg!=req.get("step_sha256") or any(not isinstance(req.get(k),str) or not req[k].strip() for k in ("source","designation","material")):
        raise ValueError("Нет подтверждённой привязки требований к STEP.")
    r,t=req.get("roughness_um",{}),req.get("tolerances_mm",{})
    if set(r)!={"floor_ra","wall_ra"} or set(t)!=FIELDS or not all(
        type(q) in (float,int) and isfinite(q) and 0<q<=limit for values,limit in ((r,25),(t,1)) for q in values.values()):
        raise ValueError("Должны быть заданы допуски всех десяти размеров и шероховатость дна/стенок.")
    g=geometry_only(step,lib)
    if sha256(step.read_bytes()).hexdigest()!=dg:raise ValueError("STEP изменился при проверке.")
    return {"requirements":req,**g}

def geometry_only(step,lib):
    """Exact same geometry/reconstruction gate, without engineering requirements."""
    sys.path.insert(0,str(lib))
    import FreeCAD as A
    import Part as P
    v=A.Vector
    dg=sha256(step.read_bytes()).hexdigest()
    sh=P.read(str(step))
    if sh.isNull() or not sh.isValid() or len(sh.Solids)!=1 or len(sh.Solids[0].Faces)!=len(sh.Faces):
        raise ProfileUnsupported("Нужен один валидный солид.")
    b=sh.optimalBoundingBox(False,False)
    if max(abs(x) for x in (b.XMin,b.YMin,b.ZMin))>E:
        raise ProfileUnsupported("Начало координат должно быть на нижнем углу плиты.")
    L,W,T=(round(x,6) for x in (b.XLength,b.YLength,b.ZLength))
    def horizontal(z):
        return [f for f in sh.Faces if isinstance(f.Surface,P.Plane) and
                f.BoundBox.ZLength<E and abs(f.BoundBox.ZMin-z)<E]
    top=horizontal(T)
    if len(top)!=1 or len(top[0].Wires)!=2:raise ProfileMismatch("Верхняя грань не содержит одного замкнутого кармана.")
    mouth=next(w for w in top[0].Wires if not w.isSame(top[0].OuterWire))
    box=mouth.optimalBoundingBox(False,False)
    px,py,pw,ph=(round(x,6) for x in (box.XMin,box.YMin,box.XLength,box.YLength))
    rs=[e.Curve.Radius for e in mouth.Edges if isinstance(e.Curve,P.Circle)]
    if len(rs)!=4 or len(mouth.Edges)!=8 or max(rs)-min(rs)>E:
        raise ProfileMismatch("Не подтверждены четыре одинаковых плановых скругления.")
    plan=round(max(rs),6)
    floors=[f for f in sh.Faces if isinstance(f.Surface,P.Plane) and f.BoundBox.ZLength<E and E<f.BoundBox.ZMin<T-E]
    if len(floors)!=1:raise ProfileMismatch("Не подтверждено единое плоское дно.")
    z=round(floors[0].BoundBox.ZMin,6)
    bs=[f.Surface.MinorRadius for f in sh.Faces if isinstance(f.Surface,P.Toroid)]
    if len(bs)!=4 or max(bs)-min(bs)>E:raise ProfileMismatch("Не доказано донное скругление по всему периметру.")
    blend=round(max(bs),6)
    if not (140<=L<=160 and 90<=W<=105 and 20<=T<=27 and 65<=pw<=95 and 42<=ph<=60
            and min(px,py,L-px-pw,W-py-ph)>=12 and 6<=z<=T-7 and 3<=plan<=8 and .35<=blend<=1):
        raise ProfileUnsupported("Деталь вне проверенного окна А3.")
    cutter=rounded_tool(P,v,px,py,z,pw,ph,T-z+2,plan,blend)
    rebuilt=P.makeBox(L,W,T).cut(cutter).removeSplitter()
    if not rebuilt.isValid() or len(rebuilt.Solids)!=1:raise ProfileUnsupported("Не подтверждена реконструкция плиты.")
    gaps=[abs(sh.cut(rebuilt).Volume),abs(rebuilt.cut(sh).Volume)]
    if max(gaps)>1e-4 or abs(rebuilt.Volume-sh.Volume)>1e-4:raise ProfileMismatch("Геометрия STEP не закрывается выбранным профилем.")
    if sha256(step.read_bytes()).hexdigest()!=dg:raise ProbeSourceChanged("STEP изменился при проверке.")
    geom=dict(zip(("length","width","thickness","pocket_length","pocket_width","offset_x","offset_y","depth","plan_radius","floor_radius"),
              (L,W,T,pw,ph,px,py,round(T-z,6),plan,blend)))
    return {"dimensions_mm":geom,"boolean_gap_mm3":gaps,"release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    a=cli.parse_args()
    try:print(json.dumps(read(a.step,json.loads(a.requirements.read_text()),a.freecad_lib),ensure_ascii=False,indent=2))
    except (ValueError,OSError) as exc:cli.exit(2,str(exc)+"\n")
