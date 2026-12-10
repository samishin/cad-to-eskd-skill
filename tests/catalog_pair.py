"""Мутации именно PDF, геометрия считывается из исходного STEP неизменно."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import sys
import json
import fitz

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("step", type=Path)
p.add_argument("pdf", type=Path)
p.add_argument("--series", type=Path, required=True)
p.add_argument("--cad-python", default="/usr/bin/python3")
p.add_argument("--freecad-lib", required=True)
a=p.parse_args()

def run(step,pdf,expected,series=None):
    r=subprocess.run([a.cad_python,str(root/"scripts/catalog_pair_audit.py"),
                      str(step),str(pdf),"--freecad-lib",a.freecad_lib,"--series",
                      str(series or a.series)],capture_output=True,encoding="utf-8",timeout=30)
    assert r.returncode==expected,(r.returncode,r.stdout,r.stderr)
    return json.loads(r.stdout) if r.stdout else None

def alter(dst,replacements,source=None,page_num=0):
    with fitz.open(source or a.pdf) as d:
        page=d[page_num]
        insert=[]
        for old,new,xlow,xhigh in replacements:
            targets=[e for e in page.search_for(old) if xlow<e.x0<xhigh]
            assert len(targets)==1,(old,targets)
            rect=targets[0]
            page.add_redact_annot(rect,fill=False)
            insert.append((rect,new))
        page.apply_redactions(images=0,graphics=0,text=0)
        for rect,new in insert:
            if new:
                page.insert_text((rect.x0,rect.y1-3),new,fontsize=12)
        d.save(dst)

original=run(a.step,a.pdf,3)
assert original["dimensional_values_match"] and not original["all_solids_valid"] and not original["release_allowed"]
assert original["checks"]["width"]["role"]=="catalog_limit_max"
assert original["checks"]["outside"]["role"]=="catalog_limit_max"
assert original["checks"]["bore"]["role"]=="stated_bore"
assert original["catalog_matches_print"]
print("Исходник: совпало 5 значений; выпуск запрещён.")
with tempfile.TemporaryDirectory() as work:
    dest=Path(work)/"mutated.pdf"
    scenarios=[
      ("подмена диаметра расточки", [("2.812","2.813",380,435)], {"bore"}),
      ("сохранение чисел, подмена привязок", [("2.812","4.250",380,435),("4.250","2.812",90,152)], {"outside","bore"}),
      ("дюймы подписаны как мм", [("INCHES","MM",450,505)], {"outside","bore","width"}),
      ("подмена шага 24 → 20 ниток", [("3/8-24","3/8-20",590,650)], {"screw_pitch"}),
      ("подмена наружного диаметра резьбы", [("3/8-24","5/8-24",590,650)], {"screw_major"}),
      ("округление ширины на листе", [(".880",".879",117,156)], {"width"}),
      ("единица удалена", [("INCHES","",450,505)], None),
      ("несовпадающий артикул", [("SC-45A","SC-46A",620,638)], None),
    ]
    for name,replacements,fails in scenarios:
        dest.unlink(missing_ok=True)
        alter(dest,replacements)
        out=run(a.step,dest,3 if fails else 2)
        if fails:
            assert not out["catalog_matches_print"] and not out["release_allowed"],name
            assert {k for k,v in out["checks"].items() if not v["matches"]}==fails,(name,out["checks"])
        print("Поймано:",name)
    step_renamed=Path(work)/"SC-45A.step"
    step_renamed.write_bytes(a.step.read_bytes()+b"\n")
    assert run(step_renamed,a.pdf,2) is None
    print("Поймано: изменённый STEP с тем же именем.")
