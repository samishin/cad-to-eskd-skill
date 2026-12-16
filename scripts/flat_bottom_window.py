"""Геометрическая проверка осевого окна для двух зон дна. Не подбор инструмента."""
import argparse
import json
from pathlib import Path

FIELDS = ("ring_depth_um", "center_depth_um", "center_offset_um", "axial_error_um",
          "plate_min_um", "required_web_um", "radial_partition_ref",
          "common_depth_datum_ref", "profile_evidence_ref")

def pair(raw,lo=0):
    if (not isinstance(raw,list) or len(raw)!=2 or
            any(type(n) is not int for n in raw) or not lo<=raw[0]<=raw[1]):
        raise ValueError("Ожидается упорядоченная пара целых пределов в мкм.")
    return raw

def audit(data):
    if not isinstance(data,dict):
        raise ValueError("Ожидается объект JSON.")
    result={"manufacturing_release_allowed":False}
    if data.get("scope")!="axial_two_zone_bottom":
        return dict(result,result="not_verified",missing=["supported_scope"])
    missing=[key for key in FIELDS if data.get(key) is None]
    if missing:
        return dict(result,result="not_verified",missing=missing)
    for k in FIELDS[-3:]:
        if not isinstance(data[k],str) or not data[k].strip():
            raise ValueError(f"{k}: нужна непустая ссылка на подтверждение.")
    r0,r1=pair(data["ring_depth_um"],1)
    c0,c1=pair(data["center_depth_um"],1)
    p0,p1=pair(data["center_offset_um"])
    u,t,w=(data[k] for k in ("axial_error_um","plate_min_um","required_web_um"))
    if any(type(n) is not int for n in (u,t,w)) or not (u>=0 and 0<w<t):
        raise ValueError("Некорректны предел ошибки, толщина или минимальная перемычка.")
    # При задании d глубины кольца лежат в d±u, а центра — в d±u плюс [p0,p1].
    lows={"ring":r0+u,"center":c0+u-p0}
    highs={"ring":r1-u,"center":c1-u-p1,"web":t-w-u-p1}
    l,h=max(lows.values()),min(highs.values())
    return dict(result,result="geometry_window" if l<=h else "no_geometry_window",
                lower_um=l,upper_um=h,
                lower_constraints=[k for k,v in lows.items() if v==l],
                upper_constraints=[k for k,v in highs.items() if v==h])

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input",type=Path)
    try:
        result=audit(json.loads(cli.parse_args().input.read_text(encoding="utf-8")))
    except (ValueError,OSError) as exc:
        cli.exit(2,f"Ошибка исходных данных: {exc}\n")
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit({"geometry_window":0,"no_geometry_window":1,"not_verified":2}[result["result"]])
