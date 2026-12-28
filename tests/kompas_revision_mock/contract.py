"""Conservative exchange contract prototype. NO native KOMPAS calls."""
import csv, io, hashlib, json, re
from decimal import Decimal

def sha(b): return hashlib.sha256(b).hexdigest()
def digest(x): return sha(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode())
HEX = re.compile(r"[0-9a-f]{64}")
NUM = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
KEY = re.compile(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)+")
ID = re.compile(r"[A-Za-z0-9_-]+")
class Reject(ValueError): pass
def need(test, reason):
    if not test: raise Reject(reason)
def exact(o, names):
    need(type(o) is dict and set(o)==set(names.split()), "schema")
def h(x): need(type(x) is str and HEX.fullmatch(x), "sha")
def n(x):
    need(type(x) is str and NUM.fullmatch(x), "decimal")
    return Decimal(x)
def sid(x): need(type(x) is str and ID.fullmatch(x), "id")
def addr(x): need(type(x) is str and KEY.fullmatch(x), "address")
def txt(x): need(type(x) is str and x.strip()==x and bool(x), "text")
def witness(o):
    exact(o, "frame unit center axis diameter span")
    need(o["unit"]=="mm" and o["frame"]=="assembly-global-v1","frame/unit")
    for field in ("center","axis","span"):
        need(type(o[field]) is list and len(o[field])==(2 if field=="span" else 3),"vector")
        v=list(map(n,o[field]))
        if field=="axis": need(v in [[Decimal(1),0,0],[0,Decimal(1),0],[0,0,Decimal(1)]],"axis unsupported")
        if field=="span": need(v[0]<v[1],"span")
    need(n(o["diameter"])>0,"diameter")
    return digest(o)

def read_csv(raw):
    rows=list(csv.reader(io.StringIO(raw.decode("utf-8"),newline="")))
    fields="annotation address view nominal upper lower authority_ref".split()
    need(bool(rows) and rows[0]==fields,"CSV header")
    out={}
    for r in rows[1:]:
        need(len(r)==len(fields),"CSV width")
        q=dict(zip(fields,r)); sid(q["annotation"]); addr(q["address"]); sid(q["view"]); txt(q["authority_ref"])
        need(n(q["nominal"])>0 and n(q["upper"])>=n(q["lower"]),"deviation order")
        need(q["annotation"] not in out,"duplicate annotation")
        out[q["annotation"]]=q
    need(bool(out),"empty CSV")
    need(len({(q["address"],q["view"]) for q in out.values()})==len(out),"duplicate feature-view")
    return out

def plan(step_bytes, csv_bytes, geometry, approval):
    """Approval is external input, not generated from STEP. Exact revision only."""
    exact(approval,"step_sha csv_sha geometry_sha authority_ref approved")
    for field in ("step_sha","csv_sha","geometry_sha"): h(approval[field])
    need(approval["approved"] is True,"approval absent")
    need(approval["step_sha"]==sha(step_bytes) and approval["csv_sha"]==sha(csv_bytes),"input revision mismatch")
    need(type(geometry) is dict and bool(geometry),"geometry missing")
    for k,v in geometry.items(): addr(k); witness(v)
    need(approval["geometry_sha"]==digest(geometry),"geometry revision mismatch")
    rows=read_csv(csv_bytes)
    for row in rows.values():
        a=row["address"]
        need(row["authority_ref"]==approval["authority_ref"],"authority mismatch")
        need(a in geometry,"address missing")
        need(n(row["nominal"])==n(geometry[a]["diameter"]),"nominal mismatch")
    return dict(schema="spurv-mock-diameter-v1",step_sha=sha(step_bytes),csv_sha=sha(csv_bytes),geometry_sha=digest(geometry),approval_sha=digest(approval),rows=rows,geometry=geometry)

def verify(p, step_bytes, csv_bytes, geometry, approval, session, saved, reopened):
    """Check mock observations after create/rebuild and reopen. Never exports."""
    fresh=plan(step_bytes,csv_bytes,geometry,approval)
    need(digest(p)==digest(fresh),"plan stale; review new revision")
    exact(session,"session_id model_sha document_sha source_step_sha geometry_sha rebuilt unsaved native_proven")
    sid(session["session_id"]); h(session["model_sha"]); h(session["document_sha"])
    need(session["source_step_sha"]==p["step_sha"] and session["geometry_sha"]==p["geometry_sha"],"import receipt mismatch")
    need(session["rebuilt"] is True and session["unsaved"] is False,"rebuild/save failed")
    need(session["native_proven"] is False,"mock cannot claim native proof")
    def check(obs):
        exact(obs,"session_id model_sha document_sha rows")
        for field in ("session_id","model_sha","document_sha"):
            need(obs[field]==session[field],"stale observation")
        need(type(obs["rows"]) is list,"observation rows")
        found={}; native=set(); base=set()
        for o in obs["rows"]:
            exact(o,"annotation address view candidate_count visible geometry_witness native_id native_base_id associative auto_nominal nominal upper lower")
            k=o["annotation"]; need(k in p["rows"] and k not in found,"unknown or duplicate observation")
            row=p["rows"][k]
            for field in ("address","view","nominal","upper","lower"):
                need(o[field]==row[field],"observed "+field+" mismatch")
            need(o["candidate_count"]==1 and type(o["candidate_count"]) is int and o["visible"] is True,"ambiguous/invisible projection")
            need(o["associative"] is True and o["auto_nominal"] is True,"nonassociative/manual nominal")
            need(o["geometry_witness"]==witness(geometry[row["address"]]),"wrong geometry witness")
            sid(o["native_id"]); sid(o["native_base_id"])
            need(o["native_id"] not in native,"duplicate native annotation")
            native.add(o["native_id"])
            base_key=(o["view"],o["native_base_id"])
            need(base_key not in base,"duplicate native base")
            base.add(base_key); found[k]=o
        need(set(found)==set(p["rows"]),"missing observation")
        return found
    first=check(saved); second=check(reopened)
    for k in first:
        # IDs allowed to change across reopen; require all semantic and independent observations identical.
        omit={"native_id","native_base_id"}
        need({a:v for a,v in first[k].items() if a not in omit}=={a:v for a,v in second[k].items() if a not in omit},"reopen semantic mismatch")
    return {"status":"MOCK_READY","native_proven":False,"production_release":False,"export_performed":False,"annotation_count":len(first),"plan_sha":digest(p)}
