"""Синтетические наблюдения и реальные STEP-контроли, не тест КОМПАС."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from kompas_dimension_trial import TARGET_GEOMETRY,evaluate

def verify(support,auto,values,expected,disturb=None,kind=None):
    rows={name:dict(cad_ab_um=ab,support=support,auto=auto,pdf_um=pdf,
                    reopened=True,pdf_visible=True,object_kind=kind)
          for (name,ab),pdf in zip(TARGET_GEOMETRY.items(),values)}
    if disturb:
        name,changes=disturb
        rows[name].update(changes)
    r=evaluate({"source":"simulation","cases":rows})
    assert r["result"]==expected and r["manufacturing_release_allowed"] is False,r

if len(sys.argv)>1 and sys.argv[1]=="--cad":
    sys.path.insert(0,sys.argv[2])
    import FreeCAD,Part
    v=FreeCAD.Vector
    with TemporaryDirectory() as work:
        for name,(a,b) in TARGET_GEOMETRY.items():
            body=Part.makeBox(40,24,12)
            for x,d in ((10,a),(28,b)):
                body=body.cut(Part.makeCylinder(d/2000,12,v(x,12,0)))
            p=Path(work)/(name+".step")
            body.exportStep(str(p))
            s=Part.read(str(p))
            assert s.isValid() and len(s.Solids)==1
            by_x={round(f.Surface.Center.x,6):round(2000*f.Surface.Radius)
                  for f in s.Faces if isinstance(f.Surface,Part.Cylinder)}
            assert by_x=={10:a,28:b},(name,by_x)
    sys.exit()

verify("A",True,[8000,8400,8000],"expected_auto_response")
verify("B",True,[8000,8000,8600],"wrong_auto_support")
verify("A",False,[8000,8000,8000],"manual_nominal")
verify("none",None,[8000,8000,8000],"static_not_associative")
verify("none",True,[8000,8000,8000],"coordinate_auto_without_model_support",kind="dimension")
verify("none",True,[8000,8000,8000],"not_verified")
verify("none",True,[8000,8000,8000],"not_verified",kind="text")
verify("none",True,[8000,8000,8000],"not_verified",("only_a",{"support":None}),kind="dimension")
verify("none",True,[8000,8400,8000],"inconsistent_response",kind="dimension")
verify("none",None,[8000,8000,8000],"not_verified",kind="dimension")
verify("A",True,[8000,8000,8000],"inconsistent_response")
verify("A",True,[8000,8400,8000],"not_verified",("only_a",{"cad_ab_um":[8400,8600]}))
verify("A",True,[8000,8400,8000],"not_verified",("only_b",{"pdf_visible":False}))
verify("A",True,[8000,8400,8000],"not_verified",("only_a",{"reopened":False}))
verify("A",True,[8000,8400,8000],"not_verified",("base",{"support":None}))
verify("A",True,[8000,8400,8000],"inconsistent_response",("only_b",{"support":"B"}))
result=evaluate({"source":"kompas_operator","cases":{}})
assert result["result"]=="not_verified" and result["reason"]=="kompas_build"
subprocess.run(["/usr/bin/python3",__file__,"--cad",
                sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib"],check=True,timeout=30)
print("PASS: реальная геометрия STEP, изолированные правки, авто, чужая опора, ручной номинал и статическая имитация; КОМПАС не запускался.")
