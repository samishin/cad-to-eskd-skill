"""Integration smoke tests for the standalone read-only geometry probe."""
import hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]).resolve();OUT.mkdir(parents=True,exist_ok=True)
CAD=sys.argv[2] if len(sys.argv)>2 else "/usr/bin/python3"
LIB=sys.argv[3] if len(sys.argv)>3 else "/usr/lib/freecad/lib"
SCRIPT=ROOT/"scripts/probe_profile.py"
sys.path.insert(0,str(ROOT/"scripts"))
from probe_profile import decide,live_profiles,READY_FOR_PREPARE

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(step,name,*args):
    pre=sha(step);listing=sorted(p.name for p in step.parent.iterdir())
    proc=subprocess.run([sys.executable,str(SCRIPT),str(step),"--cad-python",CAD,"--freecad-lib",LIB,*args],capture_output=True,text=True,timeout=140)
    assert proc.returncode==0,(name,proc.stderr,proc.stdout)
    data=json.loads(proc.stdout)
    assert data["source_sha256_before"]==data["source_sha256_after"]==pre
    assert data["source_unchanged"] is True and sha(step)==pre
    assert sorted(p.name for p in step.parent.iterdir())==listing,"probe modified source directory"
    assert not data["requirements_assigned"] and not data["manufacturing_release_allowed"]
    for row in data["tested_gates"]:
        assert row["parent_snapshot_sha256_before"]==row["parent_snapshot_sha256_after"]==pre
        assert row["manufacturing_release_allowed"] is False
        if row["status"]=="accepted":
            assert row["snapshot_sha256_before"]==row["snapshot_sha256_after"]==pre
            assert not ({"requirements","material","tolerances_mm","roughness_um"}&row["geometry"].keys())
    (OUT/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    print(name,data["route"],data["accepted_profiles"],[(r["profile"],r["reason_code"]) for r in data["tested_gates"]],flush=True)
    return data

with tempfile.TemporaryDirectory(prefix="spurv-probe-test-") as tmp:
    wd=Path(tmp)/"Синтетика тест";wd.mkdir()
    # Models generated using actual FreeCAD, not filenames/metadata as evidence.
    cmd='''import sys,math;sys.path.insert(0,sys.argv[1]);import FreeCAD as A;import Part
from pathlib import Path
p=Path(sys.argv[2]);V=A.Vector
Part.makeBox(41,32,17).exportStep(str(p/"random-block.step"))
Part.makeBox(60,40,22).cut(Part.makeCylinder(5,42,V(20,-1,11),V(0,1,0))).exportStep(str(p/"side-bore.step"))
def flange(phase=0,skew=False):
    s=Part.makeCylinder(60,14).fuse(Part.makeCylinder(35,16,V(0,0,14))).cut(Part.makeCylinder(24,30))
    for i in range(8):
        a=math.radians(45*i+phase+(1 if skew and i==1 else 0))
        s=s.cut(Part.makeCylinder(4.5,14,V(48*math.cos(a),48*math.sin(a),0)))
    return s.removeSplitter()
flange().exportStep(str(p/"new nominal.step"))
flange(phase=7).exportStep(str(p/"rotated-phase.step"))
flange(skew=True).exportStep(str(p/"skewed-array.step"))
'''
    subprocess.run([CAD,"-c",cmd,LIB,str(wd)],check=True,capture_output=True,timeout=60)
    # Copy test inputs to a Unicode path, explicitly preserving fixture bytes.
    fixtures={
      "flange":("examples/flange/flange.step","flange","prepare_candidate"),
      "pocket":("examples/pocket/pocket.step","pocket","prepare_candidate"),
      "slot-guide":("examples/slots/guide/plate.step","slot","prepare_candidate" if "slot" in READY_FOR_PREPARE and "slot" in (live_profiles() or {}) else "manual"),
      "slot-bridge":("examples/slots/bridge/plate.step","slot","prepare_candidate" if "slot" in READY_FOR_PREPARE and "slot" in (live_profiles() or {}) else "manual"),
      "shaft":("examples/demo-pair/shaft.step","shaft","manual"),
      "eccentric-bush":("examples/eccentric-bush/bush.step","eccentric_bush","prepare_candidate"),
      "conical-sleeve":("examples/conical-sleeve/sleeve.step","conical_sleeve","prepare_candidate"),
      "assembly":("examples/hlr-0080/SPURV-0080.step",None,"manual"),
      "bushing":("examples/bushing.step",None,"manual")
    }
    summary={}
    for name,(rel,accepted,route) in fixtures.items():
        src=ROOT/rel;dst=wd/(name+".step");dst.write_bytes(src.read_bytes());assert sha(src)==sha(dst)
        r=run(dst,name)
        assert r["accepted_profiles"]==([accepted] if accepted else []),(name,r)
        assert r["route"]==route,(name,r["route"],route)
        summary[name]={"accepted":r["accepted_profiles"],"route":r["route"],"sha256":sha(dst)}
    for name in ("random-block","side-bore","new nominal","rotated-phase","skewed-array"):
        src=wd/(name+".step");r=run(src,name.replace(" ","-"))
        assert r["accepted_profiles"]==(["flange"] if name=="new nominal" else [])
        assert r["route"]==("prepare_candidate" if name=="new nominal" else "manual")
        if name=="new nominal":
            f=r["tested_gates"][0]["geometry"]
            assert f["diameters"]=={"outer":120.0,"hub":70.0,"bore":48.0,"holes":9.0,"pcd":96.0} and len(f["hole_centers"])==8 and f["plate"]==14 and f["total"]==30
        if name=="rotated-phase":assert r["tested_gates"][0]["reason_code"]=="unsupported"
        if name=="skewed-array":assert r["tested_gates"][0]["reason_code"]=="geometry_mismatch"
        summary[name]={"accepted":r["accepted_profiles"],"route":r["route"],"sha256":sha(src)}
        (OUT/(name+".step")).write_bytes(src.read_bytes())
    # Actual hard timeout on system CAD; status must be unknown, not mismatch.
    r=run(wd/"flange.step","hard-timeout","--timeout","0.05")
    assert r["route"]=="manual" and all(g["reason_code"]=="timeout" for g in r["tested_gates"])
    r=run(wd/"flange.step","no-cad","--cad-python","/nonexistent/spurv-cad")
    assert r["route"]=="manual" and all(g["reason_code"]=="dependency_unavailable" for g in r["tested_gates"])
    # Damaged STEP input can never certify a profile.
    bad=wd/"damaged.step";bad.write_text("NOT A STEP FILE",encoding="ascii")
    r=run(bad,"damaged")
    assert r["route"]=="manual" and not r["accepted_profiles"] and all(g["status"]=="unknown" for g in r["tested_gates"])
    # No shape recognition by file naming: one positive nominal remains exact
    # after being renamed to a misleading name already tested as a fixture.
    misleading=wd/"looks-like-shaft.step";misleading.write_bytes((wd/"new nominal.step").read_bytes())
    r=run(misleading,"misleading-name");assert r["candidate_profile"]=="flange" and r["route"]=="prepare_candidate"
    # Simulate another process changing a synthetic source after snapshot.
    # The probe itself receives read-only access and never writes this file;
    # the test harness is the external actor, not a production action.
    import probe_profile as api
    from unittest.mock import patch
    import threading
    changed=wd/"externally-mutated.step";changed.write_bytes((wd/"new nominal.step").read_bytes())
    original=api.run_gate;guard=threading.Lock();done=False
    def mutate_external(*a,**kw):
        global done
        with guard:
            if not done:
                with changed.open("ab") as f:f.write(b"\n/* changed by independent test harness */\n")
                done=True
        return original(*a,**kw)
    with patch.object(api,"run_gate",side_effect=mutate_external):
        r=api.probe(changed,Path(LIB),CAD,25)
    assert r["status"]=="blocked_source_changed" and r["route"]=="manual" and not r["accepted_profiles"]
    assert all(g["reason_code"]=="source_changed" for g in r["tested_gates"])
    (OUT/"external-source-change.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    # Decision regressions (not CAD tests): ambiguity and incomplete audit.
    good=lambda p:{"profile":p,"status":"accepted","reason_code":"geometry_verified"}
    fail=lambda p:{"profile":p,"status":"unknown","reason_code":"timeout"}
    assert decide([good("flange"),good("pocket")],{"flange","pocket"})[:2]==("manual",None)
    assert decide([good("flange"),fail("pocket")],{"flange","pocket"})[:2]==("manual",None)
    assert decide([good("slot")],{"flange","pocket"})[:2]==("manual","slot")
    if "slot" not in READY_FOR_PREPARE: assert decide([good("slot")],{"slot"})[:2]==("manual","slot")
    assert decide([good("shaft")],{"shaft"})[:2]==("manual","shaft")
    (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
print("PASS: 8 registered fixtures + bushing, 5 synthetic geometry cases, timeout/dependency/damaged/misleading input, external source change, policy decisions.")
