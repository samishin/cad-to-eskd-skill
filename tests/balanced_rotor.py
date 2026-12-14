"""Два одинаковых модуля, разные фазы: PDF/STEP и независимая векторная проверка."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from two_plane_balance import evaluate
from balanced_rotor_sheet import draw,audit

P=ROOT/"examples/balanced-rotor"
R=json.loads((P/"requirements.json").read_text())

def reject(f,code):
    try:
        f()
    except ValueError as ex:
        assert str(ex)==code,ex
    else:
        raise AssertionError("Не обнаружена подмена: "+code)

def run(lib):
    protocol=P/"protocol.json"
    assert sha256(protocol.read_bytes()).hexdigest()==R["protocol_sha256"]
    cases=json.loads(protocol.read_text())["cases"]
    req=R["balance"]
    reports={}
    for c in cases:
        o=c["observation"];r=evaluate(req,o);reports[c["id"]]=r
        assert r["status"]==c["expected"] and not r["release_allowed"]
        p,q=r["tolerance_plane_results"]
        for k in (0,1):
            # Независимая сверка двух законов сохранения, а не только модулей.
            x,y=[v[k] for v in o["vectors_g_mm"]]
            a,b=[u["vector_g_mm"][k] for u in (p,q)]
            assert a+b==x+y and -60*a+60*b==-90*x+90*y
    fail=reports["opposed_18"]
    assert fail["resultant_g_mm"]==[0.,0.] and fail["first_moment_g_mm2"]==[-3240.,0.]
    assert [r["observed_g_mm"] for r in fail["tolerance_plane_results"]]==[27.,27.]
    assert reports["opposed_13"]["tolerance_plane_results"][0]["interval_g_mm"]==[18.75,20.25]
    o=cases[1]["observation"]
    for patch in (dict(phase_ref=None),dict(unit="g_mm_per_kg"),dict(source_planes_mm=[-60,60]),
                  dict(state_id="before_final"),dict(error_kind="machine_minimum_residual"),
                  dict(vectors_g_mm=[18,18]),dict(errors_g_mm=[.5]),dict(behavior="flexible")):
        assert evaluate(req,dict(o,**patch))["status"]=="not_established"
    r=evaluate(req,dict(o,vectors_g_mm=[[0,18],[0,-18]]))
    assert r["status"]=="outside_limit" and r["first_moment_g_mm2"]==[0.,-3240.]
    # Граница принятия: 19,25 + 0,75 = 20; на 0,01 выше — не доказано.
    for x,b in ((19.25,"within_limit"),(19.26,"inconclusive")):
        assert evaluate(req,dict(o,vectors_g_mm=[[x,0],[x,0]]))["status"]==b

    script=ROOT/"scripts/balanced_rotor_geometry.py"
    args=["/usr/bin/python3",str(script)]
    g=json.loads(subprocess.check_output([*args,str(P/"rotor.step"),str(P/"requirements.json"),
                                          "--freecad-lib",lib],text=True))
    audit(P/"drawing.pdf",g,R)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        for bad,code in (("annulus","ROTOR_PDF_ANNULUS"),("plane","ROTOR_PDF_PLANE"),
                         ("table","ROTOR_PDF_TABLE"),("limit","ROTOR_PDF_TABLE")):
            pdf=w/(bad+".pdf");draw(pdf,g,R,bad)
            reject(lambda:audit(pdf,g,R),code)
        alt=w/"changed.step"; req=w/"requirements.json"
        code=("import sys; sys.path[:0]=sys.argv[1:3];"
              "from balanced_rotor_geometry import shape,PROFILE;"
              "p=[(x+1 if x==90 else x,y) for x,y in PROFILE];"
              "shape(p).exportStep(sys.argv[3])")
        subprocess.run(["/usr/bin/python3","-c",code,lib,str(ROOT/"scripts"),str(alt)],
                       check=True,capture_output=True)
        req.write_text(json.dumps(dict(R,step_sha256=sha256(alt.read_bytes()).hexdigest())))
        p=subprocess.run([*args,str(alt),str(req),"--freecad-lib",lib],text=True,capture_output=True)
        assert p.returncode and "ROTOR_STEP_FORM" in p.stderr,p
    print("PASS: фазы, перенос векторов, интервалы; 4 подмены PDF и 1 подмена STEP.")

if __name__=="__main__":
    run(sys.argv[1])
