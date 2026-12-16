"""Проверка точного окна и отсутствующих исходных данных; все числа учебные."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import subprocess
import sys
import random

script=Path(__file__).resolve().parents[1]/"scripts/flat_bottom_window.py"
sys.path.insert(0,str(script.parent))
from flat_bottom_window import audit

base={"scope":"axial_two_zone_bottom","ring_depth_um":[11900,12100],
      "center_depth_um":[11900,12100],"center_offset_um":[0,0],
      "axial_error_um":0,"plate_min_um":19800,"required_web_um":6000,
      "radial_partition_ref":"synthetic-partition", "common_depth_datum_ref":"synthetic-Z",
      "profile_evidence_ref":"synthetic-envelope"}

def evaluate(status,l,h,**values):
    r=audit(base|values)
    assert (r["result"],r["lower_um"],r["upper_um"])==(status,l,h),r
    assert r["manufacturing_release_allowed"] is False
    return r

for offset,window,status in (
    (0,[11900,12100],"geometry_window"),(180,[11900,11920],"geometry_window"),
    (200,[11900,11900],"geometry_window"),(250,[11900,11850],"no_geometry_window"),
):
    evaluate(status,*window,center_offset_um=[offset,offset])
evaluate("geometry_window",11911,11919,center_offset_um=[180,180],axial_error_um=1,
         center_depth_um=[12090,12100],required_web_um=7500,ring_depth_um=[11910,12100])
r=evaluate("no_geometry_window",11900,11870,center_offset_um=[40,50],required_web_um=7880)
assert r["upper_constraints"]==["web"]
for key in ("profile_evidence_ref","radial_partition_ref","common_depth_datum_ref","center_depth_um"):
    r=audit(base|{key:None})
    assert r["result"]=="not_verified" and r["missing"]==[key]
for value in ([4,3],[True,10],[-1,0]):
    try: audit(base|{"center_offset_um":value})
    except ValueError: pass
    else: raise AssertionError(value)

# Независимый оракул: прямой перебор команд оси, предельных состояний и требований.
rng=random.Random(137)
for _ in range(1000):
    r0,r1=sorted(rng.sample(range(1,28),2))
    c0,c1=sorted(rng.sample(range(1,28),2))
    p0,p1=sorted(rng.sample(range(9),2))
    e,w=rng.randrange(4),rng.randrange(1,20)
    found=audit(base|{"ring_depth_um":[r0,r1],"center_depth_um":[c0,c1],
                      "center_offset_um":[p0,p1],"axial_error_um":e,
                      "plate_min_um":30,"required_web_um":w})
    actual=[d for d in range(40) if all(r0<=d+u<=r1 and c0<=d+u+p<=c1
              and 30-(d+u+p)>=w for u in (-e,e) for p in (p0,p1))]
    reported=list(range(found["lower_um"],found["upper_um"]+1))
    assert actual==reported,(actual,found)

with TemporaryDirectory() as work:
    p=Path(work)/"input.json"
    for extra,code in (({},0),({"center_offset_um":[250,250]},1),({"center_depth_um":None},2)):
        p.write_text(json.dumps(base|extra))
        r=subprocess.run([sys.executable,str(script),str(p)],capture_output=True,timeout=10)
        assert r.returncode==code and json.loads(r.stdout)["manufacturing_release_allowed"] is False
print("PASS: граница окна, остаток, разная база, неполные данные; 1000 независимых сверок.")
