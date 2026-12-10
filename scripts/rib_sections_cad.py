"""Две ортогональные секущие плоскости для проверенного учебного кронштейна."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

EPS=1e-5

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

DIMS={"length":120,"width":80,"base":12,"upright_x0":94,"upright_x1":110,"height":82,
      "rib_x0":22,"rib_z1":65,"rib_y0":35,"rib_width":10}
ROLE={"id":"R1","kind":"stiffening_rib","long_axis":"X","evidence":"Учебная параметрическая модель СПУРВ R1"}

def init(lib):
    sys.path.insert(0,str(lib))
    import FreeCAD as App
    import Part
    return App.Vector,Part

def elements(P,V,d):
    foot=P.makeBox(d["length"],d["width"],d["base"])
    wall=P.makeBox(d["upright_x1"]-d["upright_x0"],d["width"],d["height"]-d["base"],
                   V(d["upright_x0"],0,d["base"]))
    a,b,c=V(d["rib_x0"],d["rib_y0"],d["base"]),V(d["upright_x0"],d["rib_y0"],d["base"]),V(d["upright_x0"],d["rib_y0"],d["rib_z1"])
    rib=P.Face(P.makePolygon([a,b,c,a])).extrude(V(0,d["rib_width"],0))
    return foot.fuse(wall).removeSplitter(),rib

def make(out,lib):
    V,P=init(lib)
    body,rib=elements(P,V,DIMS)
    total=body.fuse(rib).removeSplitter()
    if not total.isValid() or len(total.Solids)!=1:
        raise ValueError("Кронштейн не образовал замкнутое тело.")
    total.exportStep(str(out))
    data={"sha256":sha(out),"role":ROLE,"geometry_mm":DIMS,
          "planes":[{"label":"А–А","normal":"Y","coordinate":40},{"label":"Б–Б","normal":"X","coordinate":64}]}
    with out.with_suffix(".json").open("x",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)

def section_plane(P,V,n,q):
    if n=="Y":
        corners=[V(-5,q,-5),V(125,q,-5),V(125,q,90),V(-5,q,90)]
    elif n=="X":
        corners=[V(q,-5,-5),V(q,85,-5),V(q,85,90),V(q,-5,90)]
    else:
        raise ValueError("Плоскость наклонная или вне проверенного случая.")
    return P.Face(P.makePolygon(corners+[corners[0]]))

def subareas(P,V,total,solid_body,rib,plane_input):
    normal,at=plane_input["normal"],plane_input["coordinate"]
    if isinstance(at,bool) or not isinstance(at,(int,float)):
        raise ValueError("Координата секущей плоскости должна быть числом.")
    if not ((normal=="Y" and 36<=at<=44) or (normal=="X" and 35<=at<=87)):
        raise ValueError("Секущая плоскость не пересекает проверенный участок ребра.")
    classifier={"Y":"longitudinal","X":"transverse"}
    plane=section_plane(P,V,normal,at)
    hit={k:s.common(plane) for k,s in (("body",solid_body),("rib",rib),("union",total))}
    if any(len(s.Faces)!=1 or s.Area<=EPS for s in hit.values()):
        raise ValueError("Сечение ребра и тела должно давать проверяемые замкнутые области.")
    if abs(hit["body"].Area+hit["rib"].Area-hit["union"].Area)>EPS:
        raise ValueError("Площади участков тела и ребра не восстанавливают CAD-разрез.")
    if hit["body"].common(hit["rib"]).Area>EPS:
        raise ValueError("Участки наложились друг на друга.")
    def path(shape):
        f=shape.Faces[0]
        if len(f.Wires)!=1 or any(not isinstance(e.Curve,P.Line) for e in f.Edges):
            raise ValueError("На сечении найден непроверенный криволинейный контур.")
        seq=f.OuterWire.OrderedVertexes
        if normal=="Y":return [[v.Point.x,v.Point.z] for v in seq]
        return [[v.Point.y,v.Point.z] for v in seq]
    return {"label":plane_input["label"],"normal":normal,"coordinate_mm":at,
            "classification":classifier[normal],"areas_mm2":{k:round(s.Area,4) for k,s in hit.items()},
            "geometry":{k:path(s) for k,s in hit.items()},
            "hatched":["body"] if normal=="Y" else ["union"]}

def extract(source,request,lib):
    V,P=init(lib)
    req=json.loads(request.read_text(encoding="utf-8"))
    digest=sha(source)
    if req.get("sha256")!=digest:
        raise ValueError("Требования не совпадают с ревизией STEP.")
    if req.get("role") != ROLE:
        raise ValueError("Функциональное назначение элемента не подтверждено; толщина сама по себе не доказывает ребро.")
    if req.get("geometry_mm") != DIMS:
        raise ValueError("Не та геометрия учебного семейства.")
    raw=P.read(str(source))
    if sha(source)!=digest or not raw.isValid() or len(raw.Solids)!=1:
        raise ValueError("Изменившийся или многотельный STEP.")
    body,rib=elements(P,V,DIMS)
    target=body.fuse(rib).removeSplitter()
    actual=raw.Solids[0]
    residual=actual.cut(target).Volume+target.cut(actual).Volume
    if residual>EPS:
        raise ValueError("STEP не совпал с телом, разложенным на тело и ребро.")
    planes=req["planes"]
    if len(planes)!=2 or [(p["label"],p["normal"]) for p in planes] != [("А–А","Y"),("Б–Б","X")]:
        raise ValueError("Нужны продольное и поперечное сечения проверенного профиля.")
    return {"profile":"reference_rib_direction","source_sha256":digest,"role":req["role"],
            "dimensions_mm":DIMS,"residual_mm3":round(residual,8),"release_allowed":False,
            "sections":[subareas(P,V,actual,body,rib,p) for p in planes]}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--make-fixture",action="store_true")
    cli.add_argument("--requirements",type=Path)
    cli.add_argument("--out",type=Path)
    p=cli.parse_args()
    try:
        if p.make_fixture:
            if p.step.exists() or p.step.with_suffix(".json").exists():
                raise ValueError("Исходник не перезаписывается.")
            make(p.step,p.freecad_lib)
        elif p.requirements and p.out:
            result=extract(p.step,p.requirements,p.freecad_lib)
            with p.out.open("x",encoding="utf-8") as stream:
                json.dump(result,stream,ensure_ascii=False,indent=2)
        else:
            cli.error("Для извлечения нужны --requirements и --out.")
    except (ValueError,OSError,RuntimeError,ImportError,KeyError,TypeError) as e:
        cli.exit(2,f"Разрез не построен: {e}\n")
if __name__=="__main__":
    main()
