"""Офлайн-проверка закреплённой внешней пары ODRI, не часть счётчика ЕСКД."""
import argparse
from hashlib import sha256
import json
from math import atan2, degrees
from pathlib import Path
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(step, pdf, lib):
    require(sha256(step.read_bytes()).hexdigest() ==
            "da8c5bccfcbc091438b04bd4a652c89f295885178bda264c6984aa338a9b8423", "Другой STEP.")
    require(sha256(pdf.read_bytes()).hexdigest() ==
            "0852549d752323ea368046485bc507b1579cd199dcfd841aa7ee5a8b167d61dc", "Другой PDF.")
    sys.path.insert(0,str(lib))
    import FreeCAD  # загрузка ядра перед Part
    import Part
    body=Part.read(str(step))
    require(len(body.Solids)==1 and body.isValid(),"Не подтверждено одно валидное тело.")
    faces=[f.Surface for f in body.Faces]
    eq=lambda a,b:abs(a-b)<1e-6
    cylinders=[s for s in faces if type(s).__name__=="Cylinder" and eq(abs(s.Axis.y),1)]
    coaxial=[s for s in cylinders if eq(s.Center.x,0) and eq(s.Center.z,0)]
    lands=[s for s in coaxial if eq(s.Radius,4.57)]
    bores=[s for s in coaxial if eq(s.Radius,2)]
    roots=[s for s in faces if type(s).__name__=="Plane" and eq(s.Axis.y,0)
           and eq(abs(s.Axis.dot(s.Position)),3.57)]
    angles=sorted(degrees(atan2(s.Position.x,s.Position.z))%360 for s in roots)
    gaps=[b-a for a,b in zip(angles,angles[1:]+[angles[0]+360])] if angles else []
    ends=sorted(s.Position.y for s in faces if type(s).__name__=="Plane" and eq(abs(s.Axis.y),1))
    fillets=[s for s in cylinders if eq(s.Radius,.5) and s not in coaxial]
    require(len(lands)==10 and len(bores)==1 and len(roots)==10 and len(fillets)==20,
            "Не подтверждены пояски, отверстие, впадины или скругления.")
    require(not any(eq(s.Radius,3.57) for s in coaxial) and all(eq(g,36) for g in gaps),
            "Размер по впадинам ошибочно принят за цилиндр или нарушен шаг.")
    require(len(ends)==2 and eq(ends[1]-ends[0],6.7),"Не подтверждена осевая ширина.")
    require(not eq(max(v.Point.x for v in body.Vertexes)-min(v.Point.x for v in body.Vertexes),9.14),
            "Фикстура больше не показывает ошибку измерения по вершинам.")
    txt=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True,timeout=20)
    pages=[page for page in txt.split("\f") if page.strip()]
    require(len(pages)==1 and all(mark in txt for mark in ("4 H7","6,70 ±0,10","9,14 ±0,02",
            "7,14 ±0,02","36°","R0",",50","(20 : 1)")),"Не подтверждены надписи на одном листе.")
    return {"valid_solid":True,"aligned_nominals":{"bore_diameter_mm":4,"crest_diameter_mm":9.14,
            "width_mm":6.7,"opposed_root_planes_mm":7.14,"pitch_deg":36,"root_fillet_mm":0.5},
            "root_geometry":"planes_not_cylinder","revision_confirmed":False,
            "eskd_verified":False,"manufacturing_release_allowed":False,"counts_towards_corpus":False}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("pdf",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    arg=cli.parse_args()
    try:
        print(json.dumps(verify(arg.step,arg.pdf,arg.freecad_lib),ensure_ascii=False,indent=2))
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
        cli.exit(2,f"Внешняя пара не принята: {exc}\n")
