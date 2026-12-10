"""Проверка зафиксированной расшифровки PP-MP0114 и снимка геометрии."""
import argparse, hashlib, json
from decimal import Decimal
from pathlib import Path
import sys

def load(p): return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def compare(g,r):
    if g["source_sha256"]!=r["step_sha256"]:
        raise ValueError("Снимок относится к другому STEP.")
    if not g["valid"] or g["bodies"]!=1:
        raise ValueError("Не подтверждено одно валидное тело.")
    dims=dict(zip(("width","depth","height"),g["plane_spans_mm"]))
    radii=g["corner_radii_mm"]
    dims.update(corner_count=len(radii),
      corner_radius=radii[0] if radii and max(radii)==min(radii) else None,
      vertical_x=g["vertical"]["center"][0],vertical_y=g["vertical"]["center"][1],
      slot_r=g["slot_r_mm"],slot_depth=g["slot_depth_mm"],
      upper_x=g["upper"]["center"][0],upper_z=g["upper"]["center"][2],
      lower_x=g["lower"]["center"][0],lower_z=g["lower"]["center"][2],
      lower_d=2*Decimal(str(g["lower"]["radius"])),
      side_y=g["side"]["center"][1],side_z=g["side"]["center"][2],
      tilt_d=2*Decimal(str(g["inclined"]["radius"])),tilt_angle=g["inclination_deg"],
      rim_level=g["cylindrical_rim_low_z_mm"])
    if dims.keys()!=r["checks"].keys():
        raise ValueError("Состав проверяемых величин изменён.")
    results={}
    for k,s in r["checks"].items():
        v=dims[k]
        resolution=None if k=="corner_count" else r["precision_rules"].get("angle" if k=="tilt_angle" else str(len(s.partition(".")[2])))
        # Согласие с записью листа в пределах её округления, а не
        # принятие проектной разницы по допуску на изготовление.
        eps=Decimal("0") if k=="corner_count" else Decimal(1).scaleb(-len(s.partition(".")[2]))/2
        numeric=v is not None and abs(Decimal(str(v))-Decimal(s))<=eps
        results[k]={"source":s,"geometry":str(v),"equal_at_print_precision":numeric,
                    "source_general_plus_minus":resolution,
                    "binding":"profile_candidate_review" if k=="rim_level" else "profile_geometry"}
    return {"designation":r["designation"],"source_pdf_revision":r["revision"],
      "step_sha256":g["source_sha256"],"pdf_sha256":r["pdf_sha256"],
      "numeric_checks":results,"count_agree":sum(x["equal_at_print_precision"] for x in results.values()),
      "all_numeric_agree":all(x["equal_at_print_precision"] for x in results.values()),
      "feature_landmark_rim_not_tip":g["cylindrical_rim_low_z_mm"] != g["cone_tip_low_z_mm"],
      "side_reaches_lower_axis_probe":g["side_reaches_lower_axis_probe"],
      "verified_source_only":r["threads"],
      "unresolved":["Одинаковая ревизия именно рабочего STEP и PDF",
      "Классы резьб и их полная спецификация для выпуска по ЕСКД",
      "Смысл и единицы знака шероховатости 63",
      "Общие отклонения для записи 8 без десятичной точки",
      "Окончательная привязка размера 2.4 на наклонной расточке",
      "Нормоконтроль, комплектность и допуск к производству"],
      "release_allowed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("geometry",type=Path);p.add_argument("pdf",type=Path)
    p.add_argument("--source-map",type=Path,default=Path(__file__).resolve().parents[1]/"references/argon-source.json")
    a=p.parse_args()
    try:
        g,r=load(a.geometry),load(a.source_map)
        if sha(a.pdf)!=r["pdf_sha256"]: raise ValueError("PDF не совпал с визуально проверенным исходником.")
        j=compare(g,r)
        print(json.dumps(j,ensure_ascii=False,indent=2))
        sys.exit(0 if j["all_numeric_agree"] else 3)
    except (ValueError,OSError,KeyError) as e:
        print(f"Сверка не завершена: {e}",file=sys.stderr);sys.exit(2)
