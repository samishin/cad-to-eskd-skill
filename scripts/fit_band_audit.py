"""Приёмка участков в итоговом PDF: участок, поле допуска, дробь посадки и числа."""
import argparse
import json
from pathlib import Path
from academic_audit import Gray,local_words,pdf_words,PT_PER_MM,sha,to_words
from fit_band_values import limits,range_text
from dimension_closure import visible

def audit(pdf,g):
    p=pdf_words(pdf)
    checks=[]
    def record(label,good,**e):
        checks.append({"id":label,"pass":good,**e})
    size_ok=len(p)==1 and all(abs(float(p[0].get(k))/PT_PER_MM-n)<.4 for k,n in (("width",297),("height",210)))
    record("one_A4",size_ok)
    if size_ok:
        w=to_words(p[0]);raster=Gray(pdf)
        def word(label,box,expect):
            seen=local_words(w,box)
            record(label,seen==expect,expected=expect,actual=seen)
        word("origin_label",(43,122,135,128),"Отсчёт от левого торца")
        word("length",(131,27,142,33),"40")
        word("boundary_offset",(110,39,122,45),"20")
        word("scale",(272,183,285,190),"2:1")
        ink=raster.ratio((135.65,66,136.35,111))
        record("actual_band_line",ink>=.24 and visible(raster,(136,61),(136,117)),ink_ratio=round(ink,4))
        record("actual_length_line",visible(raster,(96,33),(176,33)))
        record("actual_band_offset_line",visible(raster,(96,45),(136,45)))
        for zone,box in zip(g["bands"],((110,63,117,84),(150,63,157,84))):
            i=zone["id"];shaft=zone["shaft"];hole=zone["hole"]
            word(f"{i}_diameter",box,f"⌀30{shaft}")
            tab_y=153 if i=="I" else 168
            word(f"{i}_start_end",(42,tab_y-3,69,tab_y+3),f"{zone['x_mm'][0]}–{zone['x_mm'][1]}")
            word(f"{i}_numerator",(89,tab_y-6,104,tab_y-.9),hole)
            word(f"{i}_denominator",(89,tab_y+1,104,tab_y+6),shaft)
            record(f"{i}_fraction_bar",raster.ratio((90,tab_y-.35,102,tab_y+.35))>.20)
            data=limits(g["nominal_mm"],hole,shaft)
            word(f"{i}_hole_limit",(114,tab_y-3,145,tab_y+3),range_text(data["hole_um"]))
            word(f"{i}_shaft_limit",(150,tab_y-3,183,tab_y+3),range_text(data["shaft_um"]))
            word(f"{i}_result",(194,tab_y-3,261,tab_y+3),
                 data["kind"]+" "+ "…".join(str(v) for v in data["magnitudes_um"]))
    return {"verdict":"reference_pass" if all(c["pass"] for c in checks) else "fail",
            "checks":checks,"release_allowed":False,"pdf_sha256":sha(pdf)}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("pdf",type=Path)
    p=cli.parse_args()
    res=audit(p.pdf,json.loads(p.geometry.read_text(encoding="utf-8")))
    print(json.dumps(res,ensure_ascii=False,indent=2))
    raise SystemExit(0 if res["verdict"]=="reference_pass" else 3)
