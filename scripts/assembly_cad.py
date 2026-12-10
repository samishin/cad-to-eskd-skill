"""Приёмка положения и количества тел в учебном роликовом узле."""
import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

KEY="СПУРВ.0007"
SPECS=[
    (1,"СПУРВ.0007.001","Кронштейн",1),
    (2,"СПУРВ.0007.002","Втулка опорная",2),
    (3,"СПУРВ.0007.003","Ролик",1),
    (4,"СПУРВ.0007.004","Ось",1),
    (5,"СПУРВ.0007.005","Втулка дистанционная",2),
]
EPS=1e-5

def setup(directory):
    sys.path.insert(0,str(directory))
    import FreeCAD as App
    import Part
    return App.Vector,Part

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def models(V,P):
    def cyl(x0,x1,r):
        return P.makeCylinder(r,x1-x0,V(x0,40,44),V(1,0,0))
    def ring(x0,x1,r):
        return cyl(x0,x1,r).cut(cyl(x0-1,x1+1,9)).removeSplitter()
    base=P.makeBox(160,80,12)
    l=P.makeBox(14,80,50,V(8,0,12)).cut(cyl(7,23,16))
    r=P.makeBox(14,80,50,V(138,0,12)).cut(cyl(137,153,16))
    frame=base.fuse([l,r]).removeSplitter()
    return [(1,"frame",frame),(2,"left_bush",ring(8,22,16)),(2,"right_bush",ring(138,152,16)),
            (3,"roller",ring(36,124,26)),(4,"shaft",cyl(2,158,9)),
            (5,"left_spacer",ring(32,36,13)),(5,"right_spacer",ring(124,128,13))]

def bom():
    return [{"position":i,"designation":d,"name":t,"quantity":n,"section":"Детали"} for i,d,t,n in SPECS]

def create(path,lib):
    V,P=setup(lib)
    items=models(V,P)
    import FreeCAD as App
    import Import
    d=App.newDocument("TeachingAssembly")
    try:
        children=[]
        for i,ident,s in items:
            obj=d.addObject("Part::Feature",ident)
            obj.Label=f"{i} · {ident}"
            obj.Shape=s
            children.append(obj)
        d.recompute()
        Import.export(children,str(path))
    finally:
        App.closeDocument(d.Name)
    data={"assembly":KEY,"revision":"Учебная А","step_sha256":sha(path),"parts":bom(),
          "roles_confirmed":{"shaft":"solid_nonhollow_shaft"}}
    with path.with_suffix(".json").open("x",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)

def bbox(s):
    b=s.BoundBox
    return [b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]

def assure_no_overlap(parts):
    for (i,s),(j,t) in combinations(parts,2):
        if s.common(t).Volume>EPS:
            raise ValueError(f"Детали {i} и {j} геометрически пересекаются; комплект не подтверждён.")

def extract(path,requirements,lib):
    V,P=setup(lib)
    m=json.loads(requirements.read_text(encoding="utf-8"))
    digest=sha(path)
    if m.get("assembly")!=KEY or m.get("revision")!="Учебная А" or m.get("step_sha256")!=digest:
        raise ValueError("Спецификация другой ревизии или другого STEP.")
    if m.get("roles_confirmed")!={"shaft":"solid_nonhollow_shaft"}:
        raise ValueError("Назначение оси не подтверждено; исключение из штриховки неприменимо.")
    rows=m["parts"]
    if not isinstance(rows,list) or len(rows)!=5 or any(type(r.get("position")) is not int or
          type(r.get("quantity")) is not int or r["quantity"]<1 for r in rows):
        raise ValueError("Некорректный состав спецификации.")
    pos={r["position"]:r for r in rows}
    for ref in bom():
        if ref["position"] not in pos or any(pos[ref["position"]].get(k)!=ref[k]
                for k in ("designation","name","section")):
            raise ValueError("Позиции или обозначения в источнике не совпадают с учебной КД.")
    raw=P.read(str(path))
    if not raw.isValid() or sha(path)!=digest:
        raise ValueError("STEP недействителен или изменился во время проверки.")
    source=list(raw.Solids)
    expected=models(V,P)
    if len(source)!=len(expected):
        raise ValueError(f"В STEP {len(source)} тел; для этого узла требуется {len(expected)}.")
    matched=[]
    for i,ident,shape in expected:
        bound=bbox(shape)
        possible=[]
        for index,o in enumerate(source):
            if all(abs(a-b)<EPS for a,b in zip(bound,bbox(o))) and abs(o.Volume-shape.Volume)<EPS:
                if o.cut(shape).Volume+shape.cut(o).Volume<EPS:
                    possible.append(index)
        if len(possible)!=1:
            raise ValueError(f"Не найдено однозначное тело позиции {i} ({ident}) в нужном положении.")
        matched.append((i,ident,source.pop(possible[0])))
    if source:
        raise ValueError("Есть лишние или неподтверждённые вхождения.")
    assure_no_overlap([(ident,s) for _,ident,s in matched])
    counts=Counter(i for i,_,_ in matched)
    declared={i:r["quantity"] for i,r in pos.items()}
    if declared!=dict(counts):
        raise ValueError(f"Количество в спецификации {declared} не соответствует телам STEP {dict(counts)}.")
    plane=P.Face(P.makePolygon([V(-5,40,-5),V(165,40,-5),V(165,40,75),V(-5,40,75),V(-5,40,-5)]))
    targets={1:(64,6),2:(15,57),3:(90,63),4:(155,47),5:(34,55)}
    instance=[]
    for i,ident,s in matched:
        sec=s.common(plane)
        if not sec.Faces or any(len(f.Wires)!=1 or any(not isinstance(e.Curve,P.Line) for e in f.Edges) for f in sec.Faces):
            raise ValueError("Контуры разреза не входят в проверенный профиль.")
        polys=[[[v.Point.x,v.Point.z] for v in f.OuterWire.OrderedVertexes] for f in sec.Faces]
        x,z=targets[i]
        aim=any(f.isInside(V(x,40,z),1e-6,False) for f in sec.Faces)
        instance.append({"position":i,"occurrence":ident,"bbox_mm":bbox(s),"section_polygons":polys,
                         "label_target_xz_mm":[x,z] if aim else None,"hatch":i!=4})
    if any(sum(r["label_target_xz_mm"] is not None for r in instance if r["position"]==i)!=1 for i in pos):
        raise ValueError("Одна из позиций не имеет единственной подтверждённой точки выноски.")
    return {"designation":KEY,"source_sha256":digest,"requirements_sha256":sha(requirements),
            "revision":m["revision"],"parts":rows,"instances":instance,"release_allowed":False}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--make-fixture",action="store_true");cli.add_argument("--requirements",type=Path)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    try:
        if a.make_fixture:
            if a.step.exists() or a.step.with_suffix(".json").exists():
                raise ValueError("Новый учебный STEP не перезаписывает существующий файл.")
            create(a.step,a.freecad_lib)
        elif a.requirements and a.out:
            r=extract(a.step,a.requirements,a.freecad_lib)
            with a.out.open("x",encoding="utf-8") as stream:
                json.dump(r,stream,ensure_ascii=False,indent=2)
        else:
            cli.error("Укажи --requirements и --out.")
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as e:
        cli.exit(2,f"Сборка не подтверждена: {e}\n")
if __name__=="__main__":
    main()
