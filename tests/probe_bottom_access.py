"""Проверка идеализированного контакта шара с кольцом, не прогон КИМ."""
from decimal import Decimal
from math import sqrt
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from probe_bottom_access import evaluate

base={"scope":"vertical_ball_round_recess","ball_diameter_um":2000,
      "recess_diameter_um":600,"axis_offset_max_um":0,
      "target_depth_below_ring_um":250}

def run(**kwargs):
    r=evaluate(base|kwargs)
    assert r["measurement_performed"] is False and r["manufacturing_release_allowed"] is False
    return r

for d in (50,250):
    r=run(target_depth_below_ring_um=d)
    assert r["result"]=="target_zone_not_proven" and r["rim_limited_penetration_um"]=="46.060799"
    assert Decimal("12000")+min(Decimal(d),Decimal(r["rim_limited_penetration_um"]))==Decimal("12046.060799")
for d in (50,250):
    assert run(ball_diameter_um=500,target_depth_below_ring_um=d)["result"]=="ideal_tip_clearance"
for s,y in ((60,"180.000000"),(100,"100.000000")):
    r=run(ball_diameter_um=500,axis_offset_max_um=s)
    assert r["rim_limited_penetration_um"]==y and r["result"]=="target_zone_not_proven"
assert run(ball_diameter_um=500,axis_offset_max_um=50)["result"]=="target_zone_not_proven"
assert run(ball_diameter_um=500,axis_offset_max_um=49)["result"]=="ideal_tip_clearance"
assert run(ball_diameter_um=500,axis_offset_max_um=100,target_depth_below_ring_um=100)["result"]=="target_zone_not_proven"
assert run(axis_offset_max_um=None)["result"]=="not_verified"

# Независимый оракул по расстоянию от центра шара до ближайшей точки кольца
# в момент достижения заданной глубины или в момент перехода экватора.
n=0
for ball in range(500,2001,50):
    for offset in range(0,301,10):
        for depth in (25,50,100,250):
            R=ball/2
            a=max(0,300-offset)
            hit=sqrt(a*a+max(0,R-depth)**2)<=R
            r=run(ball_diameter_um=ball,axis_offset_max_um=offset,target_depth_below_ring_um=depth)
            assert (r["result"]=="target_zone_not_proven")==hit,(ball,offset,depth,r)
            n+=1
print(f"PASS: одинаковые промеры Ø2, смещение и касание; {n} сверок геометрии, КИМ не запускалась.")
