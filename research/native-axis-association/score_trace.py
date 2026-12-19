"""Classify observed value and graphic-address trace; does not open CDW."""
import math
EXPECTED_STAGES=("s0_initial","s1_move_A","s2_move_B","s3_restore")
EXPECTED={
 "intended":[30,33,33,30],"other_hole":[30,30,27,30],
 "fixed_coordinates":[30,30,30,30],
}
def assess(rows):
    if tuple(x.get("stage") for x in rows)!=EXPECTED_STAGES:
        return "unconfirmed: stage order or count"
    for r in rows:
        if r.get("same_drawing") is not True or r.get("reopened_after_rebuild") is not True:
            return "unconfirmed: same rebuilt document not verified"
        if r.get("model_revision_verified") is not True or r.get("stock_x")!=80:
            return "unconfirmed: reference model or stock mismatch"
    vals=[r.get("value") for r in rows]
    if not all(type(x) in (float,int) and math.isfinite(x) for x in vals):
        return "unconfirmed: invalid value"
    for k,target in EXPECTED.items():
        if all(abs(x-y)<=1e-6 for x,y in zip(vals,target)):
            if k=="intended" and not all((r.get("base_ref"),r.get("feature_ref"))==("X0","A") for r in rows):
                return "unconfirmed: value matches but graphic address not verified"
            return k
    return "unconfirmed: unknown trace"

if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    print(assess(json.loads(p.parse_args().input.read_text())))
