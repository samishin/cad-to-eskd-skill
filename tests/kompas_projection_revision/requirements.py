from pathlib import Path
import json, hashlib
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make():
    step=sha(P/"plate.step")
    for rev in ("A","B"):
        b=rev=="B"
        q={"schema":"synthetic-approved-1","revision":rev,"step_sha256":step,"authority":"authorial-educational-task-confirmed-for-fixture-only","dimensions":{"hole:left":{"nominal":"20","class":"H7" if b else None,"upper":"+0.021","lower":"0","display_policy":"class_and_deviation" if b else "numeric_only"},"hole:right":{"nominal":"20","class":"H8","upper":"+0.033","lower":"0","display_policy":"class_and_deviation"}},"datums":{"face:left":"A" if b else "B","face:bottom":"B" if b else "A"},"frame":{"target":"face:top","kind":"parallelism","value":"0.1","base":"face:bottom"},"manufacturing_release":False}
        (P/f"requirements-{rev}.json").write_text(json.dumps(q,indent=2)+"\n")
if __name__=="__main__":make()
