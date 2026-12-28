"""Audit explicitly addressed unilateral deviations in a vector PDF.

The caller supplies independently reviewed nominal label, position, sign and
numeric spelling; no tolerance is inferred from a STEP or from PDF text.
Not a general OCR or arbitrary-PDF recognizer.
"""
from math import hypot

PT_PER_MM=72/25.4

def check_unilateral(page, nominal, near_mm, expected, direction, *, upper):
    """Check one nominal span, one small deviation span, and local baseline.

    near_mm is an approximate label origin in sheet coordinates (top-left).
    The expected string includes parentheses when the field code is present.
    Check printed zero, missing parentheses, wrong row, rotation, and value.
    """
    lines=[]
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines",[]):
            for span in line["spans"]:
                chars=[c for c in span["chars"] if not c["c"].isspace()]
                if not chars: continue
                text="".join(c["c"] for c in chars)
                origin=tuple(v/PT_PER_MM for v in chars[0]["origin"])
                lines.append((text, origin, line["dir"], span["size"],chars))
    def dist(a,b):return hypot(a[0]-b[0],a[1]-b[1])
    matches=[s for s in lines if s[0]==nominal and dist(s[1],near_mm)<3
             and dist(s[2],direction)<.01]
    assert len(matches)==1, f"{nominal}: ambiguous or missing addressed nominal"
    main=matches[0]
    dx,dy=main[2]
    # PDF coordinates Y down. Positive normal is down from text baseline.
    def local(q):
        x,y=q[0]-main[1][0],q[1]-main[1][1]
        return x*dx+y*dy,-x*dy+y*dx
    last=local(tuple(v/PT_PER_MM for v in main[4][-1]["origin"]))[0]
    candidates=[]
    for s in lines:
        if s is main or dist(s[2],direction)>.01:continue
        along,off=local(s[1])
        if last-.1<along<last+7 and -3.2<off<1.6:
            candidates.append((s,along,off))
    assert len(candidates)==1, f"{nominal}: expected one printed deviation, got {[s[0][0] for s in candidates]}"
    s,along,off=candidates[0]
    assert s[0]==expected, f"{nominal}: expected {expected}, found {s[0]}"
    assert .6 < s[3]/main[3] < .85, f"{nominal}: deviation font"
    assert abs(off-(-2.1 if upper else .65))<.12, f"{nominal}: wrong upper/lower baseline"
    return {"nominal":nominal,"deviation":expected,"origin_mm":[round(v,3) for v in s[1]],
            "baseline_offset_mm":round(off,3),"size_ratio":round(s[3]/main[3],3)}
