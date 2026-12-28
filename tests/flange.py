"""Геометрия, привязка требований и отрицательные прогоны конечного PDF."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from flange_sheet import check,drawing
from profile_preflight import route,PROFILES

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("lib")
cli.add_argument("--cad-python",default="/usr/bin/python3")
args=cli.parse_args()
src=root/"examples/flange"
orig=src/"drawing.pdf"
stored=json.loads((src/"acceptance.json").read_text())
g=json.loads((src/"geometry.json").read_text())
def geometry(step,req):
    return subprocess.run([args.cad_python,str(root/"scripts/flange_geometry.py"),str(step),str(req),
                           "--freecad-lib",args.lib],capture_output=True,text=True,timeout=25)
nom=geometry(src/"flange.step",src/"requirements.json")
assert nom.returncode==0 and json.loads(nom.stdout)==g,nom.stderr
assert stored["pdf_sha256"]==sha256(orig.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as work:
    r=Path(work)
    meta=drawing(r/"regenerated.pdf",g)
    assert check(orig,g,meta)==stored
    for name in ("lost_diameter_tolerance","hidden_surface_finish","wrong_count"):
        p=r/(name+".pdf")
        with fitz.open(orig) as pdf:
            page=pdf[0]
            key={"lost_diameter_tolerance":"±0,03","hidden_surface_finish":"1,6","wrong_count":"6 отв."}[name]
            boxes=page.search_for(key)
            assert len(boxes)==1,(name,boxes)
            box=boxes[0]
            if name=="hidden_surface_finish":
                page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
                assert key in page.get_text()
            else:
                page.add_redact_annot(box)
                page.apply_redactions(graphics=0,text=0)
                if name=="wrong_count":
                    page.insert_text((box.x0,box.y1-3),"8",fontsize=9)
            pdf.save(p)
        try:check(p,g,meta)
        except ValueError as exc:
            assert any(k in str(exc) for k in ("bore", "holes")),exc
        else:raise AssertionError(name)
    req=g["requirements"]
    bad=r/"bad.json"
    bad.write_text(json.dumps({**req,"step_sha256":"0"*64}))
    assert "не привязаны" in geometry(src/"flange.step",bad).stderr
    t=dict(req["tolerances_mm"])
    t.pop("pcd")
    bad.write_text(json.dumps({**req,"tolerances_mm":t}))
    assert "Не задан" in geometry(src/"flange.step",bad).stderr
    mutated=r/"skew.step"
    subprocess.run([args.cad_python,"-c","""import sys; sys.path.insert(0,sys.argv[1])
import FreeCAD as A; import Part; from math import cos,sin,pi
V=A.Vector
b=Part.read(sys.argv[2]).fuse(Part.makeCylinder(4.5,16,V(44,0,0))).removeSplitter()
b.cut(Part.makeCylinder(4.5,16,V(44*cos(pi/180),44*sin(pi/180),0))).removeSplitter().exportStep(sys.argv[3])
""",args.lib,str(src/"flange.step"),str(mutated)],check=True,capture_output=True,timeout=25)
    bad.write_text(json.dumps({**req,"step_sha256":sha256(mutated.read_bytes()).hexdigest()}))
    result=geometry(mutated,bad)
    assert result.returncode==2 and "неравномерный" in result.stderr,result.stderr
    # Actual STEP: regular 4/6/8 arrays, including micron-rounded diagonals.
    # No new registered portfolio sheets: isolated fixture only.
    for n,pcd,phase in ((4,86,0),(6,86,0),(8,86,0),(8,86,15)):
        sample=r/f"array-{n}-{phase}.step"
        subprocess.run([args.cad_python,"-c",'''import sys; sys.path.insert(0,sys.argv[1])
import FreeCAD as A; import Part; from math import cos,sin,tau,pi
V=A.Vector
n,pcd,phase=int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])*pi/180
b=Part.makeCylinder(54.25,11).fuse(Part.makeCylinder(30.5,25,V(0,0,11))).cut(Part.makeCylinder(24.5,36))
for i in range(n):
    angle=phase+i*tau/n
    b=b.cut(Part.makeCylinder(3.5,11,V(pcd/2*cos(angle),pcd/2*sin(angle),0)))
b.exportStep(sys.argv[2])
''',args.lib,str(sample),str(n),str(pcd),str(phase)],check=True,capture_output=True,timeout=25)
        bad.write_text(json.dumps({**req,"step_sha256":sha256(sample.read_bytes()).hexdigest()}))
        result=geometry(sample,bad)
        if phase:
            assert result.returncode==2 and "не ориентирован" in result.stderr,result.stderr
            continue
        assert result.returncode==0,result.stderr
        measured=json.loads(result.stdout)
        assert measured["diameters"]["pcd"]==pcd and len(measured["hole_centers"])==n
        assert max(measured["reconstruction_gap_mm3"])<=1e-4
        out=r/f"array-{n}.pdf"
        meta=drawing(out,measured)
        assert check(out,measured,meta)["release_allowed"] is False
        repeated=r/f"array-{n}-repeat.pdf";drawing(repeated,measured)
        assert out.read_bytes()==repeated.read_bytes()
    # При том же PCD перемещённая ось отстоит от своего номинала на ~0,768 мм.
    from math import sin,pi
    assert abs(88*sin(pi/360)-.767935)<1e-5

assert len(PROFILES)==15
full=["solid","coaxial_hub","through_bore","single_equal_bolt_circle"]
r=route("flange",full)
assert r["route"]=="draft" and r["auto_draft_candidate"]
assert r["missing_required_features"]==[] and not r["release_allowed"]
for dropped in full:
    r=route("flange",[f for f in full if f!=dropped])
    assert r["route"]=="manual" and not r["auto_draft_candidate"]
    assert r["missing_required_features"]==[dropped] and not r["release_allowed"]
r=route("flange",["solid","angled_hole"])
assert r["route"]=="manual" and r["unhandled_features"]==["angled_hole"]
assert r["missing_required_features"]==["coaxial_hub","single_equal_bolt_circle","through_bore"]
cli=subprocess.check_output([sys.executable,str(root/"scripts/profile_preflight.py"),
                             "flange",*full,"angled_hole"],text=True)
assert json.loads(cli)["route"]=="manual" and json.loads(cli)["missing_required_features"]==[]
assert not route("gear",["solid","flank"])["auto_draft_candidate"]
assert not any(route(f,["solid"])["release_allowed"] for f in PROFILES)
print("PASS: реальный STEP и А3; подмена массива, неверная ревизия, потерянный допуск, скрытая шероховатость и неверное число отверстий выявлены.")
print("PASS: маршрутизатор различает 15 семейств и блокирует смешанную геометрию вне профиля.")
