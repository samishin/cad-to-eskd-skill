"""Проверка одной номинальной поверхности и двух явно заданных участков."""
import argparse
import hashlib
import json
from pathlib import Path
from rib_sections_cad import init

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(m,hash_now):
    if (m.get("origin")!="left_end_x0" or m.get("axis")!="X" or m.get("source")!="Учебная КД СПУРВ.0008 A"
        or m.get("step_sha256")!=hash_now or m.get("nominal_mm")!=30 or m.get("length_mm")!=40):
        raise ValueError("Не подтверждён источник требований, начало отсчёта или та же ревизия STEP.")
    bands=m.get("bands")
    if not isinstance(bands,list) or len(bands)!=2:
        raise ValueError("Две зоны должны быть явно заданы; толерантность не извлекается из одного цилиндра.")
    if [(r.get("id"),r.get("x_mm")) for r in bands]!=[("I",[0,20]),("II",[20,40])]:
        raise ValueError("Пределы участков не подтверждены.")
    if {r.get("shaft") for r in bands}!={"g6","p6"} or any(r.get("hole")!="H7" for r in bands):
        raise ValueError("Не подтверждены обе посадки, включая поле отверстия.")
    return bands

def make(path,lib):
    V,P=init(lib)
    P.makeCylinder(15,40,V(0,0,0),V(1,0,0)).exportStep(str(path))
    r={"source":"Учебная КД СПУРВ.0008 A","axis":"X","origin":"left_end_x0",
       "step_sha256":sha(path),"nominal_mm":30,"length_mm":40,
       "bands":[{"id":"I","x_mm":[0,20],"hole":"H7","shaft":"g6"},
                {"id":"II","x_mm":[20,40],"hole":"H7","shaft":"p6"}]}
    with path.with_suffix(".json").open("x",encoding="utf-8") as f:json.dump(r,f,ensure_ascii=False,indent=2)

def run(step, req,lib):
    V,P=init(lib);raw=P.read(str(step))
    m=json.loads(req.read_text(encoding="utf-8"))
    bands=validate(m,sha(step))
    if not raw.isValid() or len(raw.Solids)!=1 or len(raw.Faces)!=3 or sum(isinstance(f.Surface,P.Cylinder) for f in raw.Faces)!=1:
        raise ValueError("Не подтверждена одна непрерывная цилиндрическая грань; ступень или разрезание грани не допускаются этим профилем.")
    target=P.makeCylinder(15,40,V(0,0,0),V(1,0,0))
    diff=raw.cut(target).Volume+target.cut(raw).Volume
    if diff>1e-5:
        raise ValueError("Цилиндр не совпал с эталонной номинальной геометрией.")
    return {"profile":"reference_fit_bands","source_sha256":sha(step),"requirements_sha256":sha(req),
            "nominal_mm":30,"length_mm":40,"cylindrical_faces":1,"bands":bands,
            "symmetric_difference_mm3":round(diff,7),"release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--make-fixture",action="store_true");cli.add_argument("--requirements",type=Path);cli.add_argument("--out",type=Path)
    p=cli.parse_args()
    try:
        if p.make_fixture:
            if p.step.exists() or p.step.with_suffix(".json").exists():raise ValueError("Исходник не перезаписывается.")
            make(p.step,p.freecad_lib)
        else:
            if not p.requirements or not p.out:cli.error("Нужны --requirements и --out.")
            data=run(p.step,p.requirements,p.freecad_lib)
            with p.out.open("x",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as e:
        cli.exit(3,"Не подтверждено: "+str(e)+"\n")
