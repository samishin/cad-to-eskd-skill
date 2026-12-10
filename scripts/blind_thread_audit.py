"""Приёмка финального блочного PDF: три глубины, устья и исключение резьбы у близнеца."""
import argparse
import json
from pathlib import Path
from academic_audit import Gray,local_words,pdf_words,PT_PER_MM,sha,to_words
from assembly_audit import signature,near
from dimension_closure import visible

COLS=(25,48,122,176,233,278,330,397)
def f(v,n=5):return f"{v:.{n}f}".rstrip("0").rstrip(".").replace(".",",")
def audit(pdf,g):
    p=pdf_words(pdf);checks=[]
    def record(id,ok,**kw):checks.append({"id":id,"pass":ok,**kw})
    ok=len(p)==1 and all(abs(float(p[0].get(k))/PT_PER_MM-v)<.4 for k,v in (("width",420),("height",297)))
    record("one_A3",ok)
    if ok:
        w=to_words(p[0]);raster=Gray(pdf)
        record("section",local_words(w,(272,59,311,66))=="А–А (2:1)")
        record("reference_depth_marker",local_words(w,(24,225,120,231))=="* Размеры для справок.")
        segments,dots=signature(pdf)
        want=[]
        for i,row in enumerate(g["holes"]):
            threaded=row["kind"]=="internal_thread"
            truth=(row["id"],row["designation"] if threaded else "Гладкое отверстие",
                   f(row["full_profile_mm"]) if threaded else "нет",
                   f(row["cylindrical_depth_mm"]),f(row["apex_depth_mm"],2)+"*",
                   f(row["tip_angle_deg"])+"°","⌀"+f(row["pilot_mm"]))
            seen=[local_words(w,(a,196+11*i,b,207+11*i)) for a,b in zip(COLS,COLS[1:])]
            for j,(actual,expected) in enumerate(zip(seen,truth)):
                record(f"{row['id']}_cell_{j}",actual==expected,actual=actual,expected=expected)
            x=205+2*row["x_mm"]
            entry=100
            shoulder=entry+row["cylindrical_depth_mm"]*2
            apex=entry+row["apex_depth_mm"]*2
            rad=row["pilot_mm"]
            # Центральные точки должны быть пустыми до вершины и в материале после неё.
            before=raster.ratio((x+2.0,shoulder+1.2,x+3.1,apex-2.2))
            record(f"{row['id']}_nonflat_tip",before<.05 and visible(raster,(x-rad,shoulder),(x,apex)),
                   actual_pilot_axis_ink=round(before,4))
            if threaded:
                depth=entry+2*row["full_profile_mm"];major=row["major_mm"]
                points=[((x-major,entry),(x-major,depth)),((x+major,entry),(x+major,depth)),
                        ((x-major,depth),(x+major,depth))]
                want.extend(points)
                record(f"{row['id']}_visible_full_profile_mark",visible(raster,*points[-1]))
        verified=all(any((near(a,c) and near(b,d)) or (near(a,d) and near(b,c))
                         for c,d in segments) for a,b in want)
        record("thread_vector_links",verified and len(segments)==len(want) and not dots,
               expected_line_count=len(want),actual_line_count=len(segments))
    return {"verdict":"reference_pass" if all(c["pass"] for c in checks) else "fail",
            "checks":checks,"release_allowed":False,"pdf_sha256":sha(pdf)}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("pdf",type=Path)
    p=cli.parse_args()
    r=audit(p.pdf,json.loads(p.geometry.read_text(encoding="utf-8")))
    print(json.dumps(r,ensure_ascii=False,indent=2))
    raise SystemExit(0 if r["verdict"]=="reference_pass" else 3)
