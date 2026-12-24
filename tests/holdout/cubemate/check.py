"""Frozen external PDF/STEP pair screen, not an ESKD or production pass."""
import copy, hashlib, json, math, subprocess, re
from pathlib import Path
import fitz
EXPECTED={
 "RA.pdf":"96ff1dce64d53e9bd7ef695bf2a2543184934cbc329de339e98839ffcc9fe113",
 "RA.step":"4ac80e4ff9fd6dc147f32f445e1e1a0d672af932d4e2f93e86d77166cb01a030",
 "DEC.pdf":"717038aa138037a552310899f80db9db15f6144bf6eaae40332cf0cffe35c15d",
 "DEC.step":"ba4c00ec03fd954c75950716e52c44f3ec4b246b6144c0e1449311c8a7708613",
}
for fn,sha in EXPECTED.items():
    if hashlib.sha256(Path(fn).read_bytes()).hexdigest()!=sha:
        raise ValueError("SOURCE_HASH:"+fn)

SCALE=72/25.4
# Visually inspected main outline, centers and four/three side view regions.
REGIONS={
 "RA":{"main":(396,193,727,527),"center":(561.276,367.074),
       "top":(396,122,727,153),"bottom":(396,567,727,598),
       "left":(325,193,356,527),"right":(767,193,798,527)},
 "DEC":{"main":(430,244,761,598),"center":(595.270,412.457),
       "top":(430,173,761,204),"left":(359,244,390,598),"right":(801,244,832,598)}
}
THREAD=re.compile(r"M(\d+) x ([\d.]+) - (\d+H) ↧ ([\d.]+) - Ø([\d.]+)")
def distance(a,b):
    return math.hypot(a.x-b.x,a.y-b.y)
def circles(paths,box):
    results=[]
    for p in paths:
        r=p["rect"]
        if p["type"]=="s" and len(p["items"])==4 and all(k[0]=="c" for k in p["items"]) and fitz.Rect(*box).contains(r) and abs(r.width-r.height)<.03:
            results.append((fitz.Point((r.x0+r.x1)/2,(r.y0+r.y1)/2),r.width/SCALE))
    return results

def parse(part):
    reg=REGIONS[part]
    origin=fitz.Point(*reg["center"])
    with fitz.open(part+".pdf") as doc:
        assert len(doc)==1 and doc[0].rotation==0 and tuple(doc[0].rect)[2:]==(1191,842)
        p=doc[0]
        paths=p.get_drawings()
        ls=[("".join(s["text"] for s in l["spans"]).strip(),fitz.Rect(l["bbox"]))
             for b in p.get_text("dict")["blocks"] for l in b.get("lines",[])]
        labels=[(THREAD.fullmatch(t),r) for t,r in ls if THREAD.fullmatch(t)]
        allcir=[]
        for view,box in reg.items():
            if view in ("main","center"):continue
            for c,diam in circles(paths,box):
                if abs(diam-3.3)<.03:
                    offset=(c.x-origin.x if view in ("top","bottom") else c.y-origin.y)/SCALE
                    assert abs(offset-round(offset))<.05
                    mid=(box[1]+box[3])/2 if view in ("top","bottom") else (box[0]+box[2])/2
                    observed_z=5+((c.y if view in ("top","bottom") else c.x)-mid)/SCALE
                    assert abs(observed_z-5)<.3
                    allcir.append((c,f"{view}:{round(offset)}",diam))
        threads={}
        for m,r in labels:
            # Text must be inside the actual capsule. Its preceding triangle and two-segment
            # leader must connect the capsule to one distinct cylinder circle.
            caps=[i for i,v in enumerate(paths) if v["type"]=="fs" and len(v["items"])==6 and v["rect"].contains(r)]
            assert len(caps)==1,(part,r,caps)
            i=caps[0]
            line,tri,cap=paths[i-2:i+1]
            assert line["type"]=="s" and len(line["items"])==2 and all(v[0]=="l" for v in line["items"])
            assert tri["type"]=="fs" and len(tri["items"])==3 and all(v[0]=="l" for v in tri["items"])
            start,tip=line["items"][0][1],line["items"][-1][2]
            assert distance(start,fitz.Point(max(cap["rect"].x0,min(start.x,cap["rect"].x1)),max(cap["rect"].y0,min(start.y,cap["rect"].y1))))<.1
            assert any(distance(tip,v[j])<.1 for v in tri["items"] for j in (1,2))
            targets=[(k,d) for c,k,d in allcir if distance(c,tip)<7.0]
            assert len(targets)==1,targets
            key,drawn_d=targets[0]
            assert key not in threads
            thread_d,pitch,fit,depth,drill=m.groups()
            threads[key]={"designation_diameter_mm":float(thread_d),"pitch_mm":float(pitch),"fit":fit,
                          "thread_depth_mm":float(depth),"drill_diameter_mm":float(drill),"drawn_diameter_mm":drawn_d}
        assert set(threads)=={k for c,k,d in allcir}
        # Main view's five nonuniform small circles establish the chosen orientation.
        # Ring diameters from projected circles are GRAPHIC checks, not dimension labels.
        asym=[]; ring=[]
        for c,d in circles(paths,reg["main"]):
            x=(c.x-origin.x)/SCALE;y=-(c.y-origin.y)/SCALE
            if abs(d-3)<.03:asym.append([x,y])
            if abs(math.hypot(x,y)-32.5)<.03:ring.append([x,y,d])
        assert len(asym)==5 and len(ring)==6,(asym,ring)
        boxes={"RA":((440,40,472,70),(814,305,838,334),(329,126,349,151)),
               "DEC":((550,105,579,131),(850,521,877,575),(363,168,383,193))}
        dims=[]
        for box in boxes[part]:
            nums=[float(t) for t,r in ls if fitz.Rect(*box).contains(r) and re.fullmatch(r"\d+(?:\.\d+)?",t)]
            assert len(nums)==1
            dims.append(nums[0])
        return {"dims_mm":dims,"threads":threads,"asym":asym,"ring":ring}

def points_match(a,b,tol=.03):
    return len(a)==len(b) and all(sum(math.hypot(x[0]-y[0],x[1]-y[1])<tol for y in b)==1 for x in a)
def compare(pdf,model,modelname):
    issues=[]
    # Dimensional consistency screen, NOT acceptance tolerances.
    if any(abs(a-b)>.03 for a,b in zip(pdf["dims_mm"],model["bbox_mm"])):
        issues.append("printed_envelope")
    sign=1 if modelname=="RA" else -1
    if not points_match(pdf["asym"],[[sign*x,sign*y] for x,y in model["asymmetric_centers"]]):
        issues.append("asymmetric_pattern")
    if set(pdf["threads"])!=set(model["side"]):
        issues.append("side_address_set")
    for key,r in pdf["threads"].items():
        if key not in model["side"]:continue
        g=model["side"][key]
        if abs(r["drill_diameter_mm"]-g["diameter_mm"])>.001:
            issues.append("drill_diameter:"+key)
        if r["thread_depth_mm"]>g["wall_span_mm"]+.001:
            # The input may be incompatible or the span may be trimmed; do not infer full thread.
            issues.append("thread_depth_exceeds_wall_span:"+key)
    g_ring=[[sign*r["xy"][0],sign*r["xy"][1],r["diameter_mm"]] for r in model["ring"]]
    if not points_match(pdf["ring"],g_ring):
        issues.append("ring_centers")
    elif any(not any(math.hypot(a[0]-b[0],a[1]-b[1])<.03 and abs(a[2]-b[2])<.03 for b in g_ring) for a in pdf["ring"]):
        issues.append("ring_graphic_diameter")
    return {"issues":issues,"status":"manual_review" if issues else "selected_features_consistent"}

geometry=json.loads(subprocess.check_output(["/usr/bin/python3",str(Path(__file__).with_name("geometry.py").resolve())]))
pdfs={k:parse(k) for k in ("RA","DEC")}
pairs=[]
for a in pdfs:
    for b in geometry:
        result=compare(pdfs[a],geometry[b],b)
        pairs.append({"pdf":a,"step":b,**result})
        if a==b:
            assert not result["issues"],result
            assert len(pdfs[a]["threads"])=={"RA":12,"DEC":9}[a]
            for k,t in pdfs[a]["threads"].items():
                assert (t["designation_diameter_mm"],t["pitch_mm"],t["fit"],t["thread_depth_mm"],t["drill_diameter_mm"])==(4,.7,"6H",12,3.3)
                assert 14.98 < geometry[a]["side"][k]["wall_span_mm"] < 15.01
        else:
            assert {"printed_envelope","side_address_set","ring_graphic_diameter"}<=set(result["issues"]),result
            assert "ring_centers" not in result["issues"],result
# In-memory logic challenges; no changed original files or claim of PDF mutation tests.
challenge=copy.deepcopy(pdfs["RA"])
first=next(iter(challenge["threads"]))
challenge["threads"][first]["thread_depth_mm"]=16
bad=compare(challenge,geometry["RA"],"RA")
assert "thread_depth_exceeds_wall_span:"+first in bad["issues"]
challenge=copy.deepcopy(pdfs["RA"])
challenge["threads"][first]["drill_diameter_mm"]=4
bad2=compare(challenge,geometry["RA"],"RA")
assert "drill_diameter:"+first in bad2["issues"]
report={"pairs":pairs,"geometry":geometry,"pdfs":pdfs,"logic_challenges":[bad,bad2],
        "training_sheets_added":0,"manufacturing_release_allowed":False}
print(json.dumps(report,indent=2))
