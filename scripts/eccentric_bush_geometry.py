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


def read(path, lib, create=None,*,live=False):
    sys.path.insert(0,str(lib))
    import FreeCAD
    import Part
    v=FreeCAD.Vector
    if create is not None:
        if path.exists():
            raise ValueError("Не перезаписываю STEP.")
        shape(Part,v,(60,64,30,5,40,44,8,create)).exportStep(str(path))
    digest=sha256(path.read_bytes()).hexdigest()
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:
        raise ValueError("Нужно одно валидное тело.")
    if live:
        solid=body.Solids[0]
        if not (len(body.Faces)==len(solid.Faces) and len(body.Edges)==len(solid.Edges) and len(body.Vertexes)==len(solid.Vertexes)):
            raise ValueError("ECC_LIVE_BODY: лишняя оболочка или свободная геометрия.")
    groups={}
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Plane):
            if live and abs(abs(a.Axis.z)-1)>1e-8:raise ValueError("ECC_LIVE_PLANE: неподдерживаемая наклонная грань.")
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
    if sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError("STEP изменился при проверке.")
    out={"size":dims,"section":sorted(map(canon,wires)),"step_sha256":digest}
    if live:
        out["live_layout"]=live_layout(out)
        out["status"]="verified_geometry"
        out["full_BRep_rebuild_max_diff_mm3"]=max(abs(body.cut(rebuilt).Volume),abs(rebuilt.cut(body).Volume))
        out["datum_step_mm"]=[0,0,0]
    return out

def live_layout(g):
    """Narrow range around the witnessed A3 2:1 layout. Axes and step order from read()."""
    od,fl,L,h,d,D,H,e=g["size"];limits=((58,62),(62,66),(28,31),(5,6),(36,40),(40,44),(8,10),(6,7.5))
    if any(not a<=x<=b or abs(x-round(x,2))>1e-6 for x,(a,b) in zip(g["size"],limits)):
        raise ValueError("ECC_LIVE_LAYOUT: номинал вне ограниченной компоновки А3 или более двух десятичных знаков.")
    if not (fl-od>=2 and D-d>=2 and L-H-h>=9 and (od-D)/2-e>=.5):
        raise ValueError("ECC_LIVE_LAYOUT: слишком тонкая номинальная стенка или недостаточно места для ступеней.")
    return {"profile":"eccentric_bush","bounds_mm":dict(zip(("outer","flange","length","shoulder","bore","counter","depth","offset"),limits)),
            "nominal_precision_decimals":2,"nominal_wall_min_mm":.5,"axes":"outer Z at X=Y=0; bore Z at X=e>0,Y=0; lower flange starts Z=0"}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--create-training",type=float,metavar="E")
    cli.add_argument("--live",action="store_true")
    a=cli.parse_args()
    try:print(json.dumps(read(a.step,a.freecad_lib,a.create_training,live=a.live),ensure_ascii=False))
    except (OSError,ValueError,TypeError) as e:cli.exit(2,str(e)+"\n")
