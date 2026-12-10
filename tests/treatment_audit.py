"""Синтетический тест, не чертёж детали и не модель цементации."""
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from assembly_sheet import Sheet, U
from treatment_audit import graphic_zone, stage_status

def specimen(file, *, axial=(126,171), y=281.9, dash=(8,2,1,2)):
    s=Sheet(file,594,420)
    s.text(146,267,"Схема местной обработки")
    s.line((126,281),(171,281),.6)
    s.line((171,281),(171,290),.6)
    s.line((171,290),(214,290),.6)
    s.c.setDash([v*U for v in dash])
    s.line((axial[0],y),(axial[1],y),.5)
    s.c.setDash()
    s.text(146,312,"Цементировать. После шлифования h 0,70…0,90 мм; 58…62 HRC.")
    s.finish()

def words(pdf):
    with fitz.open(pdf) as doc:
        return Counter(w[4] for w in doc[0].get_text("words"))

with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    check=dict(surface="seat_inner",axial_mm=(126,171),y_surface_mm=281,scheme_mm=(110,270,220,305))
    good=work/"correct.pdf"
    specimen(good)
    assert graphic_zone(good,**check) is None
    for i,changes in enumerate((
        dict(axial=(171,214),y=290.9),  # другая ступень
        dict(axial=(126,182)),          # вышла за осевую границу
        dict(y=281.5),                 # неверный отступ
        dict(dash=()),                 # сплошная линия
    )):
        bad=work/f"bad-{i}.pdf"
        specimen(bad,**changes)
        assert words(bad)==words(good)
        issue=graphic_zone(bad,**check)
        assert issue["rule"]=="PDF_TREATMENT_ZONE" and issue["surface"]=="seat_inner"
        assert issue["zone_mm"]==check["scheme_mm"]

req=dict(surface="seat_inner",stage="after_grinding",depth_kind="specified_effective",
         depth_mm=(.7,.9),hardness=(58,62),hardness_scale="HRC",
         depth_method="synthetic_protocol",hardness_method="synthetic_protocol")
base=dict(surface=req["surface"],stage=req["stage"],depth_kind=req["depth_kind"],depth_mm=.8,
          depth_method="synthetic_protocol",hardness=60,hardness_method="synthetic_protocol",hardness_scale="HRC")
assert stage_status(req,base)=="matched"
assert stage_status(req,dict(base,stage="before_grinding"))=="unconfirmed"
assert stage_status(req,dict(base,depth_mm=None))=="unconfirmed"
assert stage_status(req,dict(base,hardness_scale="HV"))=="unconfirmed"
assert stage_status(req,dict(base,depth_kind="total"))=="unconfirmed"
assert stage_status(req,dict(base,surface="neighbor"))=="unconfirmed"
# Только контрольный численный пример с неизменным условным профилем.
residual=D("0.80")-D("0.30")/2
assert residual==D("0.65") and stage_status(req,dict(base,depth_mm=residual))=="out_of_range"
print("PASS: сдвиг зоны, выход за границу, отступ и вид линии проверены по PDF.")
print("PASS: неверная стадия или вид глубины не заменяют измерение после шлифования.")
