"""Два одинаковых показания: проверка общего вклада и граничных решений."""
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from measurement_interval import interval_status, repeat_same_budget

spec=("24.000","24.021")
for lo,hi,want in (
    ("23.998","24.014","inconclusive_interval"),
    ("23.998389481","24.013610519","inconclusive_interval"),
    ("24.000343146","24.011656854","conforms_by_interval"),
    ("24.002","24.008","conforms_by_interval"),
    ("24.000","24.012","conforms_by_interval"),
    ("23.988","24.000","inconclusive_interval"),
    ("23.987","23.999","does_not_conform_by_interval"),
    ("23.99996","24.01204","inconclusive_interval"),
    ("24.015","24.021","conforms_by_interval"),
):
    assert interval_status(spec,(lo,hi))==want

inputs={"rule":"closed_interval","standard_mm":".004","shared_mm":".0036",
        "k":2,"consistency_confirmed":True}
readings=["24.006","24.006"]
single=repeat_same_budget(spec,readings[:1],**inputs)
same=repeat_same_budget(spec,readings,**inputs)
independent=repeat_same_budget(spec,readings,**{**inputs,"shared_mm":"0"})
assert single["state"]==same["state"]=="inconclusive_interval"
assert independent["state"]=="conforms_by_interval"
for x,want in ((single,"23.998000"),(same,"23.998389"),(independent,"24.000343")):
    assert Decimal(x["interval_mm"][0]).quantize(Decimal(".000001"))==Decimal(want)
    assert x["release_allowed"] is False
for override in ({"rule":None},{"shared_mm":None},{"standard_mm":None},{"k":None},
                 {"consistency_confirmed":False}):
    assert repeat_same_budget(spec,readings,**{**inputs,**override})=={
        "state":"not_established","interval_mm":None,"release_allowed":False}
edge=repeat_same_budget(spec,["23.994"],**{**inputs,"standard_mm":".003","shared_mm":"0"})
assert edge["state"]=="inconclusive_interval"  # Касание снаружи.
print("PASS: девять интервалов, общий вклад повторов и отказ без подтверждённых входов.")
