"""Два диаметра на одном торце, угловая выборка и подмены A2/STEP."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import math
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from face_runout_sampling import assess
from runout_shaft_sheet import draw,audit

P=ROOT/"examples/runout-shaft"
R=json.loads((P/"requirements.json").read_text())

def readings(d, spacing, phase=0):
    ts=[(Fraction(phase,48)+Fraction(i,spacing))%1 for i in range(spacing)]
    return [(t,round((.006+.002*(d/2-24))*math.sin(24*math.pi*float(t)),12)) for t in ts]

def reject(call,msg):
    try:
        call()
    except ValueError as ex:
        assert str(ex)==msg, ex
    else:
        raise AssertionError("Не обнаружена подмена: "+msg)

def run(lib):
    m=dict(R,binding_verified=True,method_ref="Учебный синтетический профиль",
           slope_bound_ref="Точная производная эталона",slope_bound_mm_per_turn="1.358",
           point_error_bound_mm=0)
    zero=assess(R,dict(m,samples=readings(60,24)))
    assert zero["observed_mm"]==0 and zero["state"]=="inconclusive"
    assert math.isclose(zero["upper_mm"],1.358/24)
    peak=assess(R,dict(m,samples=readings(60,24,1)))
    assert peak["observed_mm"]==.036 and peak["state"]=="outside_limit"
    assert .012 == max(z for _,z in readings(48,24,1))-min(z for _,z in readings(48,24,1))
    assert assess(R,dict(m,path_diameter_mm=48,samples=readings(48,24,1)))["state"]=="not_established"
    assert assess(R,dict(m,samples=readings(60,1440),point_error_bound_mm=.008))["state"]=="inconclusive"
    for patch in ({"datum_axis":"other_neck"},{"surface_id":"back"},{"revision":"02"},
                  {"kind":"total_face_runout"},{"binding_verified":False}):
        assert assess(R,dict(m,samples=readings(60,24,1),**patch))["state"]=="not_established"
    no_slope=assess(R,dict(m,samples=readings(60,24),slope_bound_ref=None))
    assert no_slope["upper_mm"] is None and no_slope["state"]=="inconclusive"
    flat=[(Fraction(i,100),0) for i in range(100)]
    assert assess(R,dict(m,samples=flat))["state"]=="within_limit"
    clustered=[(t/2,z) for t,z in flat]
    assert assess(R,dict(m,samples=clustered))["state"]=="inconclusive"
    assert assess(R,dict(m,samples=flat+flat[:1]))["state"]=="not_established"

    geom=[sys.executable if sys.executable.startswith("/usr/bin/") else "/usr/bin/python3",
          str(ROOT/"scripts/runout_shaft_geometry.py")]
    cmd=[*geom,str(P/"shaft.step"),str(P/"requirements.json"),"--freecad-lib",lib]
    g=json.loads(subprocess.check_output(cmd,text=True))
    audit(P/"drawing.pdf",g,R)
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        for mutation,err in (("wrong_circle","PDF_RUNOUT_CIRCLE"),
                             ("no_circle","PDF_RUNOUT_CIRCLE"),
                             ("wrong_target","PDF_RUNOUT_FRAME"),
                             ("total","PDF_RUNOUT_FRAME"),
                             ("wrong_datum","PDF_RUNOUT_DATUM"),
                             ("wrong_text","PDF_RUNOUT_REQUIREMENTS")):
            pdf=w/(mutation+".pdf")
            draw(pdf,g,R,mutation)
            reject(lambda:audit(pdf,g,R),err)
        script=(
            "import sys;sys.path[:0]=sys.argv[1:3];"
            "from runout_shaft_geometry import solid;"
            "import FreeCAD,Part;"
            "V=FreeCAD.Vector;"
            "solid().cut(Part.makeCylinder(24,2,V(82,0,0),V(1,0,0))).exportStep(sys.argv[3])"
        )
        alt=w/"changed.step"
        subprocess.run(["/usr/bin/python3","-c",script,lib,str(ROOT/"scripts"),str(alt)],
                       check=True,capture_output=True)
        req=w/"requirements.json"
        req.write_text(json.dumps(dict(R,step_sha256=sha256(alt.read_bytes()).hexdigest())))
        p=subprocess.run([*geom,str(alt),str(req),"--freecad-lib",lib],
                         capture_output=True,text=True)
        assert p.returncode and "STEP_FORM" in p.stderr,p
    print("PASS: круг, база, неопределённость выборки, 6 подмен PDF и 1 подмена STEP.")

if __name__=="__main__":
    run(sys.argv[1])
