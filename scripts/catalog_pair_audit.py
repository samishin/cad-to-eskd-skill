"""Независимая сверка каталожного PDF и STEP. Профиль только SC-45A."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from xml.etree import ElementTree as ET

AXES = ((1, 0, 0), (0, 1, 0))
RESOLUTION_MM = Decimal("0.001")  # порог численного сравнения, не допуск
REGIONS = {
    "part_top": (610, 30, 715, 70),
    "part_bottom": (631, 556, 684, 580),
    "outside": (100, 235, 155, 264),
    "bore": (385, 349, 440, 377),
    "width": (118, 378, 163, 405),
    "screw": (594, 430, 657, 460),
    "units": (455, 497, 508, 519),
    "material": (665, 497, 740, 519),
    "finish_value": (632, 518, 750, 540),
}
KEYS = ("outside", "bore", "width", "screw_major", "screw_pitch")
STEP_ID = "507e8475da7087da170102cba0a72601a336ab779be6dbcc53fab837ec94d014"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pdf_values(xml):
    ns = "{http://www.w3.org/1999/xhtml}"
    root = ET.fromstring(xml)
    pages = root.findall(f".//{ns}page")
    if len(pages) != 1 or any(abs(float(pages[0].get(k)) - v) > 0.1
                               for k, v in (("width", 792), ("height", 612))):
        raise ValueError("Ожидался один лист Letter в координатах профиля.")
    words = pages[0].findall(f".//{ns}word")
    fields = {}
    for key, (x0,y0,x1,y1) in REGIONS.items():
        fields[key] = " ".join((w.text or "") for w in words
                              if x0 <= float(w.get("xMin")) <= float(w.get("xMax")) <= x1
                              and y0 <= float(w.get("yMin")) <= float(w.get("yMax")) <= y1)
    if fields["part_top"] != "SC-45A" or fields["part_bottom"] != "SC-45A":
        raise ValueError("Обозначение SC-45A не совпадает в двух полях.")
    if fields["units"] not in ("INCHES", "MM"):
        raise ValueError("Единица документа не распознана однозначно.")
    if any(not re.fullmatch(r"(?:[0-9]+)?\.[0-9]{3}", fields[k])
           for k in ("outside", "bore", "width")):
        raise ValueError("В зоне размера отсутствует однозначное десятичное значение.")
    screw = re.fullmatch(r"([0-9]+)/([1-9][0-9]*)-([1-9][0-9]*)", fields["screw"])
    if not screw:
        raise ValueError("Не распознано дюймовое обозначение винта.")
    n, d, tpi = map(Decimal, screw.groups())
    inch = Decimal("25.4")
    coeff = inch if fields["units"] == "INCHES" else Decimal(1)
    values = {k: Decimal(fields[k])*coeff for k in ("outside", "bore", "width")}
    values.update(screw_major=inch*n/d, screw_pitch=inch/tpi)
    return fields, values


def series_values(text):
    pages = [page for page in text.split("\f") if re.search(r"^\s*SC-45A\s",page,re.M)]
    if len(pages) != 1 or not re.search(r"MAX OUTSIDE\s+MAX WIDTH",pages[0]):
        raise ValueError("Не найден однозначный ряд SC-45A с колонками максимумов.")
    rows = re.findall(r"^\s*SC-45A +([0-9.]+) +([0-9.]+) +([0-9.]+) +(\d+/\d+-\d+) +\d+ +STEP +PDF[ \t]*$",pages[0],re.M)
    if len(rows) != 1:
        raise ValueError("Не удалось однозначно прочитать ряд изготовителя.")
    bore, outside, width, screw = rows[0]
    return {"bore":bore, "outside":outside, "width":width, "screw":screw, "units":"INCHES"}


def approx(a, b, tol=1e-5):
    return abs(a-b) <= tol


def unique_sorted(seq):
    items=[]
    for value in sorted(seq):
        if not items or not approx(value, items[-1]):
            items.append(value)
    return items


def geometry(step, lib):
    sys.path.insert(0, str(lib.resolve()))
    import FreeCAD
    import Part

    if sha(step) != STEP_ID:
        raise ValueError("STEP не совпадает с закреплённым исходником. Новый экспорт требует повторной привязки профиля.")
    solid = Part.read(str(step.resolve()))
    bodies = solid.Solids
    if len(bodies) != 4:
        raise ValueError("Требуются две половины и два винта.")
    directions = [FreeCAD.Vector(*a) for a in AXES]
    halves, screws, body_checks = [], [], []
    for num, body in enumerate(bodies, 1):
        cylinders = [(i,f,f.Surface) for i,f in enumerate(body.Faces,1)
                     if isinstance(f.Surface, Part.Cylinder) and f.Area > 1e-6]
        ax = [(i,f,s) for i,f,s in cylinders
              if approx(abs(s.Axis.dot(directions[0])), 1)
              and approx(s.Center.cross(directions[0]).Length, 0)]
        detail = {"body": num, "valid": bool(body.isValid())}
        if len(ax) >= 2:
            # Наружная и внутренняя рабочие поверхности выбраны по аналитическим
            # цилиндрам на общей оси; узкие следы проточки сюда не попадают.
            cyl = sorted(ax,key=lambda e:e[1].Area, reverse=True)[:2]
            o, b = sorted(cyl, key=lambda e:e[2].Radius, reverse=True)
            w = body.BoundBox.XLength
            if (b[1].BoundBox.XLength < 0.9*w or o[1].BoundBox.XLength < 0.9*w
                    or any(f.Orientation != orient for (_,f,_),orient in ((o,"Forward"),(b,"Reversed")))):
                raise ValueError("Не доказана привязка Ø к наружной поверхности и проходной расточке.")
            halves.append((num,2*o[2].Radius,2*b[2].Radius,w))
            detail.update(role="collar_half", outer_face=o[0], bore_face=b[0])
        else:
            zones = [(i,f,s) for i,f,s in cylinders if approx(abs(s.Axis.dot(directions[1])),1)
                     and f.Orientation=="Forward"]
            if not zones:
                raise ValueError("Не найдена цилиндрическая геометрия крепежа.")
            # Для этого STEP шаг читается по повторяемым узким участкам вершины.
            # Головка не участвует; шанк и обозначение класса здесь не проверяются.
            short = [(i,f,s) for i,f,s in zones if f.BoundBox.YLength < body.BoundBox.YLength/10]
            recurrence = []
            for r in unique_sorted([s.Radius for _,_,s in short]):
                group = [(i,f,s) for i,f,s in short if approx(s.Radius,r)]
                along = unique_sorted([f.CenterOfMass.y for _,f,_ in group])
                gaps = [v-u for u,v in zip(along,along[1:])]
                if len(gaps) >= 8 and max(abs(g-median(gaps)) for g in gaps) < 1e-4:
                    recurrence.append((r, median(gaps), group, len(gaps)))
            if len(recurrence) < 1:
                raise ValueError("Нет подтверждённого ряда равноотстоящих участков винта.")
            r,p,group,n = max(recurrence,key=lambda row:row[0])
            axis_centres = [s.Center.cross(directions[1]) for _,_,s in group]
            if any(not approx((c-axis_centres[0]).Length,0) for c in axis_centres):
                raise ValueError("Период обнаружен на разных осях.")
            screws.append((num,2*r,p))
            detail.update(role="screw", crest_faces=[i for i,_,_ in group], checked_intervals=n)
        body_checks.append(detail)
    if len(halves) != 2 or len(screws) != 2:
        raise ValueError("Состав ролей не совпадает.")
    mm = {
        "outside":[(n,o) for n,o,_,_ in halves],
        "bore":[(n,b) for n,_,b,_ in halves],
        "width":[(n,w) for n,_,_,w in halves],
        "screw_major":[(n,d) for n,d,_ in screws],
        "screw_pitch":[(n,p) for n,_,p in screws],
    }
    return {"step_sha256":sha(step), "cad_version":".".join(FreeCAD.Version()[:3]),
            "bodies":body_checks,
            "mm":{k:[{"body":n,"value":round(v,8)} for n,v in rows] for k,rows in mm.items()}}


def compare(cad, fields, values, pdf_sha, series, series_sha):
    checks = {}
    for key in KEYS:
        nominal = values[key]
        rows = [{"body":r["body"],"step_mm":r["value"],
                 "delta_mm":str(Decimal(str(r["value"]))-nominal)}
                for r in cad["mm"][key]]
        role = ("catalog_limit_max" if key in ("outside","width")
                else "stated_bore" if key=="bore" else "fastener_geometry")
        checks[key] = {"pdf_mm":str(nominal), "role":role, "measurements": rows,
                       "matches":len(rows)==2 and all(abs(Decimal(r["delta_mm"]))<=RESOLUTION_MM
                                                     for r in rows)}
    equal = fields["units"] == series["units"] and fields["screw"] == series["screw"]
    equal = equal and all(Decimal(fields[k]) == Decimal(series[k]) for k in ("bore", "outside", "width"))
    return {"part":"SC-45A", "pdf_sha256":pdf_sha, "pdf_fields":fields, "cad":cad,
            "series_sha256":series_sha, "series_fields":series, "catalog_matches_print": equal,
            "numeric_resolution_mm":str(RESOLUTION_MM), "checks":checks,
            "dimensional_values_match":all(c["matches"] for c in checks.values()),
            "all_solids_valid":len(cad["bodies"])==4 and all(b["valid"] for b in cad["bodies"]),
            "release_allowed":False, "working_drawing_generated":False,
            "not_verified":["revision_equivalence", "tolerances_and_fits", "exact_alloy",
                            "roughness", "thread_form_class_handedness", "manufacturing_completeness"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",type=Path)
    p.add_argument("pdf",type=Path)
    p.add_argument("--series",type=Path,help="лист серии производителя, отличающий пределы от номиналов")
    p.add_argument("--freecad-lib",type=Path,required=True)
    p.add_argument("--only-geometry",action="store_true",help="PDF не открывается; зафиксировать чтение STEP отдельно")
    a=p.parse_args()
    try:
        cad=geometry(a.step,a.freecad_lib)
        if a.only_geometry:
            print(json.dumps(cad,ensure_ascii=False,indent=2))
            return 0
        xml=subprocess.check_output(["pdftotext","-bbox",str(a.pdf.resolve()),"-"],timeout=20)
        f,v=pdf_values(xml)
        if a.series is None:
            raise ValueError("Нужен официальный лист серии: параметр --series.")
        txt=subprocess.check_output(["pdftotext","-layout",str(a.series.resolve()),"-"],timeout=20)
        out=compare(cad,f,v,sha(a.pdf),series_values(txt.decode("utf-8")),sha(a.series))
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 0 if out["dimensional_values_match"] and out["all_solids_valid"] and out["catalog_matches_print"] else 3
    except (OSError,ValueError,RuntimeError,ET.ParseError,subprocess.SubprocessError) as e:
        print(f"Сверка не завершена: {e}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
