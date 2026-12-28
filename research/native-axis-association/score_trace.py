"""Classify observed value and graphic-address trace; does not open CDW."""
import math
EXPECTED_STAGES=("s0_initial","s1_move_A","s2_move_B","s3_restore")
EXPECTED={
 "intended":[30,33,33,30],"other_hole":[30,30,27,30],
 "fixed_coordinates":[30,30,30,30],
}
def finite_number(x):
    if type(x) not in (int,float):
        return False
    try:
        return math.isfinite(x)
    except (OverflowError,ValueError):
        return False

def assess(rows):
    if not isinstance(rows,list) or any(not isinstance(r,dict) for r in rows):
        return "unconfirmed: malformed trace"
    if tuple(x.get("stage") for x in rows)!=EXPECTED_STAGES:
        return "unconfirmed: stage order or count"
    for r in rows:
        if r.get("same_drawing") is not True or r.get("reopened_after_rebuild") is not True:
            return "unconfirmed: same rebuilt document not verified"
        if r.get("model_revision_verified") is not True or not finite_number(r.get("stock_x")) or r["stock_x"]!=80:
            return "unconfirmed: reference model or stock mismatch"
    vals=[r.get("value") for r in rows]
    if not all(finite_number(x) for x in vals):
        return "unconfirmed: invalid value"
    for k,target in EXPECTED.items():
        if all(abs(x-y)<=1e-6 for x,y in zip(vals,target)):
            expected_ref={"intended":("X0","A"),"other_hole":("X0","B"),"fixed_coordinates":("X0","fixed")}
            if not all((r.get("base_ref"),r.get("feature_ref"))==expected_ref[k] for r in rows):
                return "unconfirmed: value matches but graphic address not verified"
            return "declared_trace_"+k
    return "unconfirmed: unknown trace"

if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    print(assess(json.loads(p.parse_args().input.read_text())))
