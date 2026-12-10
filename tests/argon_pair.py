"""Живой прогон двух реальных STEP, защита от подмен PDF и ошибок привязки."""
import argparse, copy, json
from pathlib import Path
import subprocess, sys
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
for k in ("short_step","long_step","pdf_rev_a","pdf_old"):
    p.add_argument(k,type=Path)
p.add_argument("--freecad-lib",required=True)
a=p.parse_args()
def run(cmd,code=0):
    r=subprocess.run(cmd,capture_output=True,encoding="utf-8",timeout=30)
    assert r.returncode==code,(r.returncode,r.stdout[:400],r.stderr)
    return r.stdout
def geom(step):
    return json.loads(run(["/usr/bin/python3",str(root/"scripts/argon_geometry.py"),str(step),"--freecad-lib",a.freecad_lib]))
def verify(g,pdf,code=0):
    f=work/"geometry.json"
    f.write_text(json.dumps(g))
    s=run([sys.executable,str(root/"scripts/argon_pair.py"),str(f),str(pdf)],code)
    return json.loads(s) if s else None
with tempfile.TemporaryDirectory() as d:
    work=Path(d)
    g=geom(a.short_step)
    j=verify(g,a.pdf_rev_a)
    assert j["count_agree"]==19 and j["release_allowed"] is False
    assert g["raw_aabb_mm"][1]>16.9 and g["plane_spans_mm"]==g["tight_aabb_mm"]==[18,16,17]
    assert len(geom(a.long_step)["views_mm"])==4
    verify(geom(a.long_step),a.pdf_rev_a,2)
    verify(g,a.pdf_old,2)
    for k,target,override,field in (
      ("сырой AABB","plane_spans_mm",g["raw_aabb_mm"],"depth"),
      ("глубина вместо кромки","cylindrical_rim_low_z_mm",g["cone_tip_low_z_mm"],"rim_level"),
      ("ошибочно вертикальный канал","inclination_deg",0,"tilt_angle")):
        bad=copy.deepcopy(g);bad[target]=override
        out=verify(bad,a.pdf_rev_a,3)
        assert not out["numeric_checks"][field]["equal_at_print_precision"],k
        assert out["release_allowed"] is False
    assert j["numeric_checks"]["lower_d"]["source_general_plus_minus"]=="0.25"
    assert j["numeric_checks"]["vertical_x"]["source_general_plus_minus"]=="0.75"
    assert j["numeric_checks"]["side_y"]["source_general_plus_minus"] is None
    f=work/"geometry.json";f.write_text(json.dumps(g))
    audit=work/"audit.json";audit.write_text(json.dumps(j))
    pdf=work/"sheet.pdf"
    run([sys.executable,str(root/"scripts/argon_sheet.py"),str(f),str(audit),str(pdf)])
    with fitz.open(pdf) as doc:
        page=doc[0]; text=page.get_text()
        assert len(doc)==1 and abs(page.rect.width-420*72/25.4)<.02 and abs(page.rect.height-297*72/25.4)<.02
        assert all(t in text for t in ("НЕ ДЛЯ ПРОИЗВОДСТВА","19/19","2,410","2,053","Ø6,10","Rev. A","63","M6×1,0"))
        paths=page.get_drawings()
        assert any(p["type"]=="s" and abs(p["rect"].width-72*72/25.4)<.04 and abs(p["rect"].height-64*72/25.4)<.04 for p in paths)
        assert len(page.get_links())==3
print("Проверены 2 исходных STEP, 2 редакции PDF, 3 ошибки замера, точность записи и 1 лист А3.")
