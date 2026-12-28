#!/usr/bin/env python3
"""Read-only, bounded diagnostic geometry-profile probe (not a drawing generator)."""
import argparse,ast,concurrent.futures,hashlib,json,math,os,signal,subprocess,sys,tempfile,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=Path(__file__).resolve()
GATES=("flange","pocket","slot","shaft","eccentric_bush","conical_sleeve")
# Only gates whose actual prepare/draw workflow was verified with the
# same geometric implementation are eligible for a prepare recommendation.
# A slot key in PROFILES alone is not evidence that the CLI is operational.
READY_FOR_PREPARE={"flange","pocket","slot","eccentric_bush","conical_sleeve"}
PUBLIC_PROFILE={"slot":"slotted_plate"}
# The native bushing route proves dimensions only after building an actual
# TechDraw section. Do not impersonate that route using STEP metadata.
UNAVAILABLE={"bushing":"no geometry-only gate; native section/vertex checks required",
             "manifold":"experimental headless CAD route; no proof in this diagnostic",
             "other_profiles":"not tested: fixed reference sheets are not arbitrary model generators"}
LIMIT=128*1024*1024

def digest(path):
    h=hashlib.sha256();n=0
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            n+=len(chunk)
            if n>LIMIT:raise ValueError("STEP exceeds diagnostic size limit (128 MiB)")
            h.update(chunk)
    return h.hexdigest()
def snapshot(source,target):
    h=hashlib.sha256();n=0
    with source.open("rb") as f,target.open("xb") as out:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            n+=len(chunk)
            if n>LIMIT:raise ValueError("STEP exceeds diagnostic size limit (128 MiB)")
            h.update(chunk);out.write(chunk)
    target.chmod(0o400)
    if n==0:raise ValueError("Empty STEP")
    return h.hexdigest(),n
def row(profile,status,reason_code,detail,**kwargs):
    return {"profile":profile,"status":status,"reason_code":reason_code,"detail":str(detail)[:800],**kwargs}
def live_profiles():
    # Static discovery only: never import the upstream entrypoint, and never
    # claim slot live on a snapshot that does not contain its live command.
    try:
        tree=ast.parse((ROOT/"scripts/spurv.py").read_text())
        for node in tree.body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="PROFILES" for t in node.targets):
                if not isinstance(node.value,ast.Dict):return None
                listed={k.value for k in node.value.keys if isinstance(k,ast.Constant) and isinstance(k.value,str)}
                return listed|({"slot"} if "slotted_plate" in listed else set())
    except (OSError,SyntaxError):pass
    return None

class ProbeInputUnknown(ValueError):
    def __init__(self,code,detail):
        self.code=code;super().__init__(detail)

def worker(profile,step,lib,expected):
    """Run in the selected system CAD Python, one gate per process."""
    from probe_contract import ProfileMismatch,ProfileUnsupported,ProbeSourceChanged
    before=None;result=None
    try:
        before=digest(step)
        if before!=expected:raise ProbeSourceChanged("Snapshot SHA mismatch before probe")
        if not lib.is_dir():raise ImportError("FreeCAD library directory absent")
        sys.path.insert(0,str(lib))
        import FreeCAD as App
        import Part
        # Fail closed for a STEP with invalid solid roots, compound extras,
        # missing faces, or excessive complexity. No reduction to one solid.
        try:shape=Part.read(str(step))
        except Exception as e:raise ProbeInputUnknown("cad_import_error",type(e).__name__+": "+str(e)) from e
        if shape.isNull() or not shape.isValid():
            raise ProbeInputUnknown("invalid_input","CAD could not confirm a valid STEP body")
        single=shape
        while single.ShapeType in {"Compound","CompSolid"}:
            children=single.childShapes()
            if len(children)!=1:raise ProbeInputUnknown("unsupported_input","only a single solid without extra roots is supported")
            single=children[0]
        if single.ShapeType!="Solid" or len(shape.Solids)!=1 or len(shape.Faces)!=len(single.Faces):
            raise ProbeInputUnknown("unsupported_input","only a single solid without extra faces is supported")
        if len(single.Faces)>400:
            raise ProbeInputUnknown("unsupported_input","more than 400 faces")
        if profile=="flange":
            from flange_geometry import geometry_only
            g=geometry_only(step,lib)
            if g.get("release_allowed") is not False or max(g["reconstruction_gap_mm3"])>1e-4:
                raise RuntimeError("Flange geometry contract incomplete")
            proof="same live flange reconstruction and layout-window gate"
        elif profile=="pocket":
            from pocket_geometry import geometry_only
            g=geometry_only(step,lib)
            if g.get("release_allowed") is not False or max(g["boolean_gap_mm3"])>1e-4:
                raise RuntimeError("Pocket geometry contract incomplete")
            proof="same live pocket reconstruction and layout-window gate"
        elif profile=="slot":
            from slot_geometry import read,live_layout
            # This is the existing real geometry-only path; no requirement
            # dictionary. Slot agent can integrate a live generator separately.
            try:
                g=read(step,None,App,Part)
                g["live_layout"]=live_layout(g)
            except ValueError as e:
                # The existing slot/prismatic errors combine unsupported
                # representations and failed proof; do not misclassify by text.
                raise ProfileUnsupported(str(e)) from e
            if (g.get("status")!="verified_geometry" or
                g["symmetric_difference_mm3"]>g["verification_tolerance_mm3"]):
                raise RuntimeError("Slot reconstruction contract incomplete")
            proof="same slotted_plate live geometry reconstruction + conservative A3 layout gate"
        elif profile=="shaft":
            from shaft import analyze,UnresolvedShaft
            try:g=analyze(single)
            except UnresolvedShaft as e:raise ProfileUnsupported(str(e)) from e
            if (g.get("status")!="verified_geometry" or
                g["symmetric_difference_mm3"]>g["verification_tolerance_mm3"]):
                raise RuntimeError("Shaft reconstruction contract incomplete")
            proof="existing shaft analyze/full reconstruction; GUI projection/layout not proven"
        elif profile=="eccentric_bush":
            from eccentric_bush_geometry import read as eccentric_read
            try:g=eccentric_read(step,lib,live=True)
            except ValueError as e:raise ProfileUnsupported(str(e)) from e
            if (g.get("status")!="verified_geometry" or g.get("step_sha256")!=expected or
                    g.get("full_BRep_rebuild_max_diff_mm3",float("inf"))>1e-6 or not g.get("live_layout")):
                raise RuntimeError("Eccentric bushing reconstruction contract incomplete")
            proof="same live eccentric_bush complete BRep reconstruction and A3 layout gate"
        elif profile=="conical_sleeve":
            from conical_sleeve_live_geometry import read as conical_read
            try:g=conical_read(step,lib,plane=None)
            except ValueError as e:raise ProfileUnsupported(str(e)) from e
            if (g.get("status")!="verified_geometry" or g.get("step_sha256")!=expected or
                    g.get("BRep_max_difference_mm3",float("inf"))>1e-6 or not g.get("live_layout")):
                raise RuntimeError("Conical sleeve reconstruction contract incomplete")
            proof="same live conical_sleeve analytic BRep reconstruction and layout; control plane not chosen"
        else:raise ProfileUnsupported("Unimplemented gate")
        # No engineering requirements, tolerances or material synthesized.
        g.pop("requirements",None)
        result=row(profile,"accepted","geometry_verified",proof,geometry=g)
    except ProbeInputUnknown as e:result=row(profile,"unknown",e.code,e)
    except ProfileMismatch as e:result=row(profile,"rejected","geometry_mismatch",e)
    except ProfileUnsupported as e:result=row(profile,"unknown","unsupported",e)
    except ProbeSourceChanged as e:result=row(profile,"unknown","source_changed",e)
    except ImportError as e:result=row(profile,"unknown","dependency_unavailable",e)
    except Exception as e:result=row(profile,"unknown","cad_or_contract_error",type(e).__name__+": "+str(e))
    try:
        after=digest(step)
        if before!=expected or after!=expected:
            result=row(profile,"unknown","source_changed","Snapshot SHA changed during gate")
    except (ValueError,OSError) as e:
        after=None;result=row(profile,"unknown","source_changed",e)
    return {**result,"snapshot_sha256_before":before,"snapshot_sha256_after":after,
            "manufacturing_release_allowed":False}

def _run_gate(profile,snap,lib,cad_python,timeout,expected,work):
    start=time.monotonic()
    env={**os.environ,"QT_QPA_PLATFORM":"offscreen","PYTHONDONTWRITEBYTECODE":"1"}
    # Separate temporary FreeCAD configuration; nothing is written to the
    # user's settings, source directory, or package tree.
    isolated=work/profile;isolated.mkdir()
    for key in ("HOME","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME","XDG_RUNTIME_DIR"):
        p=isolated/key;p.mkdir(mode=0o700);env[key]=str(p)
    cmd=[cad_python,str(SCRIPT),"--worker",profile,str(snap),str(lib),expected]
    try:
        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                           cwd=isolated,env=env,start_new_session=True)
    except OSError as e:return row(profile,"unknown","dependency_unavailable",e,elapsed_seconds=round(time.monotonic()-start,3))
    try:out,err=p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        p.communicate()
        return row(profile,"unknown","timeout",f"CAD gate exceeded {timeout:g}s",elapsed_seconds=round(time.monotonic()-start,3))
    if p.returncode:
        return row(profile,"unknown","worker_failed",f"CAD exit {p.returncode}: {err[-600:]}",elapsed_seconds=round(time.monotonic()-start,3))
    try:
        # Worker emits exactly one sentinel record; FreeCAD may also print log
        # messages. Reject duplicate or malformed records rather than guessing.
        matches=[l[len("SPURV_PROBE_RESULT="):] for l in out.splitlines() if l.startswith("SPURV_PROBE_RESULT=")]
        if len(matches)!=1:raise ValueError("missing/duplicate worker record")
        r=json.loads(matches[0])
        if r.get("profile")!=profile or r.get("status") not in {"accepted","rejected","unknown"}:
            raise ValueError("wrong worker schema")
        if r.get("status")=="accepted" and (r.get("snapshot_sha256_before")!=expected or r.get("snapshot_sha256_after")!=expected or not r.get("geometry")):
            raise ValueError("positive proof lacks matching snapshot SHA or geometry")
    except (ValueError,TypeError,AttributeError) as e:
        return row(profile,"unknown","worker_contract_error",e,elapsed_seconds=round(time.monotonic()-start,3))
    r["elapsed_seconds"]=round(time.monotonic()-start,3)
    return r

def run_gate(profile,snap,lib,cad_python,timeout,expected,work):
    before=after=None
    try:
        before=digest(snap)
        if before!=expected:
            return {**row(profile,"unknown","source_changed","Snapshot SHA mismatch before CAD process"),"parent_snapshot_sha256_before":before,"parent_snapshot_sha256_after":before}
        r=_run_gate(profile,snap,lib,cad_python,timeout,expected,work)
        after=digest(snap)
        if after!=expected:r=row(profile,"unknown","source_changed","Snapshot SHA mismatch after CAD process")
    except (OSError,ValueError) as e:
        r=row(profile,"unknown","source_changed",e)
    return {**r,"parent_snapshot_sha256_before":before,"parent_snapshot_sha256_after":after,
            "manufacturing_release_allowed":False}

def decide(rows,live):
    accepted=[r["profile"] for r in rows if r["status"]=="accepted"]
    # Unsupported geometry and recognized type are distinct from a broken
    # audit execution. Never resolve ambiguity on an incomplete/failed gate.
    uncertain_execution={"timeout","dependency_unavailable","cad_or_contract_error","cad_import_error","worker_failed","worker_contract_error","source_changed","invalid_input","unsupported_input"}
    if any(r["reason_code"] in uncertain_execution for r in rows):
        return "manual",None,"incomplete_or_failed_gate"
    if len(accepted)!=1:return "manual",None,"no_unique_verified_geometry"
    only=accepted[0]
    if only=="shaft":return "manual",only,"shaft_projection_and_layout_not_proven"
    if only not in READY_FOR_PREPARE or live is None or only not in live:return "manual",only,"no_confirmed_live_generator"
    return "prepare_candidate",only,"unique_verified_geometry_in_tested_gates"

def probe(source,lib,cad_python,timeout):
    source=source.absolute()
    if source.suffix.lower() not in {".step",".stp"} or not source.is_file():
        raise ValueError("Existing STEP/STP file required")
    if not math.isfinite(timeout) or not .05<=timeout<=60:raise ValueError("Timeout must be 0.05..60 s per CAD gate")
    with tempfile.TemporaryDirectory(prefix="spurv-profile-probe-") as td:
        w=Path(td);snap=w/"source.step";pre,n=snapshot(source,snap)
        if digest(source)!=pre:raise ValueError("Source changed during snapshot")
        live=live_profiles()
        # Two CAD workers max; each has a hard wall-clock timeout.
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            fut=[pool.submit(run_gate,name,snap,lib,cad_python,timeout,pre,w) for name in GATES]
            results=[f.result() for f in fut]
        try:post=digest(source);same_snap=digest(snap)==pre
        except (ValueError,OSError):post=None;same_snap=False
    unchanged=post==pre and same_snap
    if not unchanged:
        # No verified geometry may escape if the source/snapshot bytes changed.
        results=[row(r["profile"],"unknown","source_changed","Source or snapshot SHA changed") for r in results]
    route,candidate,reason=decide(results,live)
    for r in results:r["live_generator_listed"]=None if live is None else r["profile"] in live
    return {"status":"diagnostic_complete" if unchanged else "blocked_source_changed",
            "source":str(source),"source_sha256_before":pre,"source_sha256_after":post,
            "source_unchanged":unchanged,"input_size_bytes":n,"tested_gates":results,
            "unavailable_gates":[row(k,"unknown","not_probed",v) for k,v in UNAVAILABLE.items()],
            "accepted_profiles":[r["profile"] for r in results if r["status"]=="accepted"],
            "route":route,"candidate_profile":candidate,"candidate_cli_profile":PUBLIC_PROFILE.get(candidate,candidate) if route=="prepare_candidate" else None,"route_reason":reason,
            "geometry_confirmation_scope":"only tested gates; no universal recognition, engineering requirements or production approval",
            "prepare_allowlist":sorted(READY_FOR_PREPARE),
            "next_action":"Run prepare for candidate; confirm engineering requirements before draw" if route=="prepare_candidate" else "Manual engineering review only; do not generate automatically",
            "timeout_per_gate_seconds":timeout,"max_concurrent_cad_workers":2,
            "requirements_assigned":False,"manufacturing_release_allowed":False}

def main(argv=None):
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        _,_,profile,src,lib,expected=sys.argv
        r=worker(profile,Path(src),Path(lib),expected)
        print("SPURV_PROBE_RESULT="+json.dumps(r,ensure_ascii=False,allow_nan=False),flush=True);return 0
    p=argparse.ArgumentParser(prog="probe-profile",description=__doc__)
    p.add_argument("step",type=Path);p.add_argument("--freecad-lib",type=Path,default=Path(os.environ.get("SPURV_FREECAD_LIB","/usr/lib/freecad/lib")))
    p.add_argument("--cad-python",default=os.environ.get("SPURV_CAD_PYTHON","/usr/bin/python3"))
    p.add_argument("--timeout",type=float,default=25,help="Seconds per gate, 0.05..60")
    a=p.parse_args(argv)
    try:r=probe(a.step,a.freecad_lib.resolve(),a.cad_python,a.timeout)
    except (OSError,ValueError) as e:
        r={"status":"blocked","route":"manual","candidate_profile":None,"reason":str(e),"requirements_assigned":False,"manufacturing_release_allowed":False}
    print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
    return 0 if r["status"]=="diagnostic_complete" else 2
if __name__=="__main__":raise SystemExit(main())
