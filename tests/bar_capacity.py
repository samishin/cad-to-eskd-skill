"""Размеры партии и два независимых предела, без плавающего округления."""
from fractions import Fraction as F
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from bar_capacity import evaluate

def claim(machine,value,unit="mm",kind="bar_capacity"):
    return {"identity":machine,"value":value,"unit":unit,"kind":kind,
            "source":"Строка паспорта учебного примера","verified":True}

dz=claim("dz-specific","50")
for lo,hi,state,margin in (
    ("49","50.4","crosses_limit",F("-0.4")),
    ("49","49.94","positive_diameter_margin",F(".06")),
    ("50.05","50.25","all_above",F("-.25")),
    ("49.95","50","touches_limit",0),
    ("50","50.4","crosses_limit",F("-.4")),
):
    r=evaluate(lo,hi,machine_id="dz-specific",machine_claim=dz)
    assert r["catalog"]["state"]==state and r["catalog"]["min_margin_mm"]==margin,r
    assert r["setup"]["state"]=="unconfirmed_limit"
    assert r["manufacturing_release_allowed"] is r["feeding_verified"] is False
for x in (dict(dz,kind="spindle_bore",value="52"),dict(dz,identity="other"),
          dict(dz,verified=False),dict(dz,source="")):
    assert evaluate("49","49.94",machine_id="dz-specific",machine_claim=x)["catalog"]["state"]=="unconfirmed_limit"
assert evaluate("49","50.4",machine_id="dz-specific",machine_claim=dict(dz,conflicted=True))["catalog"]["state"]=="conflicting_source"

for version,limit,state,margin in (("old","2.0","all_above",F("-9.3")),
                                    ("new","2.5","positive_diameter_margin",F("3.4"))):
    assert (lambda v:(v["state"],v["min_margin_mm"]))(evaluate(
        "59.8","60.1",machine_id=version,machine_claim=claim(version,limit,"in"))["catalog"])==(state,margin)
new=claim("new","2.5","in")
assert evaluate("63.55","63.65",machine_id="new",machine_claim=new)["catalog"]["state"]=="all_above"
r=evaluate("59.8","60.1",machine_id="new",machine_claim=new,setup_id="fixture-04",
           setup_claim=claim("fixture-04","59.9",kind="setup_opening"))
assert r["catalog"]["state"]=="positive_diameter_margin"
assert r["setup"]["state"]=="crosses_limit" and r["state"]=="whole_lot_not_guaranteed"
r=evaluate("59.8","60.1",machine_id="new",machine_claim=new,setup_id="fixture-04",
           setup_claim=claim("fixture-04","61",kind="setup_opening"))
assert r["state"]=="positive_diameter_margins_only" and r["feeding_verified"] is False
print("PASS: диапазон партии, посадка на границу, несводимые паспорт и оснастка, исходные дюймы.")
