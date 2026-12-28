"""Приёмка закрытой формы и смещения зоны на собственном А2."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from bearing_cup_sheet import drawing,verify,verify_detail_labels
from bearing_cup_dimensions import verify_dimensions
from verify_corpus import checked,digest
from roughness_trace import MECHANICAL, OPTICAL, check_length, ra_base

manifest=json.loads((root/"examples/corpus-v1.json").read_text())
row,=[r for r in manifest["sheets"] if r["id"]=="СПУРВ.0018"]
single={**manifest,"sheets":[row]}
lib=Path(sys.argv[1])
assert checked(single,root,lib,"/usr/bin/python3")["verified_training_sheets"]==1
g=json.loads(subprocess.check_output(["/usr/bin/python3",str(root/"scripts/bearing_cup_geometry.py"),
             str(root/row["step"]),"--freecad-lib",str(lib)],text=True))
assert g["gap_mm3"]==[0,0]
def words(pdf):
    with fitz.open(pdf) as doc:
        return Counter(w[4] for w in doc[0].get_text("words"))

with tempfile.TemporaryDirectory() as td:
    out=Path(td)
    a,b=out/"correct.pdf",out/"wrong-zone.pdf"
    meta=drawing(a,g)
    result=verify(a,g,meta)
    assert digest(a)==row["pdf_sha256"] and result["labels_checked"]>=30
    groove,short,long=result["roughness_trace"]["findings"]
    assert groove["surface"]=="groove_bottom_d48"
    assert groove["length_status"]=="insufficient_length"
    assert groove["evaluation_mm"]==12.5 and groove["available_limits_mm"]==[4.0,4.1]
    assert [r["length_status"] for r in (short,long)]==["length_only_ok"]*2
    assert short["available_limits_mm"]==[9.92,10.08] and long["available_limits_mm"]==[19.57,20.33]
    assert not any(r["method_confirmed"] for r in (groove,short,long))
    for deleted in ("+0,025", "90°", "58", "сквозные"):
        with fitz.open(a) as doc:
            page=doc[0]
            text=next(w for w in page.get_text("words") if w[4]==deleted)
            page.add_redact_annot(fitz.Rect(text[:4]),fill=None)
            page.apply_redactions(images=0,graphics=0)
            try:
                verify_dimensions(page,g)
            except ValueError as exc:
                assert str(exc).startswith("PDF_DIM_COVERAGE:"), str(exc)
            else:
                raise AssertionError(f"PDF без {deleted!r} принят.")
    chains=result["dimension_coverage"]["derived_axial"]
    assert chains["long_seat"]["limits_mm"]==[19.57,20.33]
    assert chains["flange_before_groove"]["limits_mm"]==[5.72,6.18]
    assert "overall" not in chains["flange_before_groove"]["path"]
    assert len(result["dimension_coverage"]["nominals"])==13
    assert len(result["dimension_coverage"]["tolerances_mm"])==11
    drawing(b,g,shift=True)
    assert words(a)==words(b)
    try:verify(b,g,meta)
    except ValueError as exc:
        finding=json.loads(str(exc))
        assert finding["rule"]=="PDF_TREATMENT_ZONE" and finding["surface"]=="seat_inner_before_groove"
    else:raise AssertionError("Схема с цементацией соседней ступени принята.")
    wrong_form=out/"wrong-form.pdf"
    with patch("bearing_cup_sheet.form1",return_value=None):
        drawing(wrong_form,g)
    try:verify(wrong_form,g,meta)
    except ValueError as exc:
        assert "185×55" in str(exc)
    else:raise AssertionError("Лист без граф основной надписи принят.")
    assert [(r["view"],r["printed_scale"]) for r in result["drawing_scales"]]==[("Торец","2:1"),("А–А","2:1"),("Б","5:1")]
    for field,factor,view in (("front_factor",1.8,"Торец"),("detail_xfactor",4,"Б")):
        bad=out/(field+".pdf")
        drawing(bad,g,**{field:factor})
        assert words(a)==words(bad)
        try:
            verify(bad,g,meta)
        except ValueError as exc:
            assert str(exc).startswith(f"PDF_SCALE: {view}"), str(exc)
        else:
            raise AssertionError(f"Геометрическая подмена масштаба {view} принята.")
    hidden_scale=out/"hidden-scale.pdf"
    with fitz.open(a) as doc:
        page=doc[0]
        area,=page.search_for("5:1")
        page.draw_rect(area,color=None,fill=(1,1,1),overlay=True)
        doc.save(hidden_scale)
    assert words(a)==words(hidden_scale)
    try: verify(hidden_scale,g,meta)
    except ValueError as exc: assert "обозначение масштаба не видно" in str(exc), exc
    else: raise AssertionError("Скрытый масштаб Б принят.")
    for case in ("roman","mismatch","small","wrong_circle","missing_shelf","tt_header"):
        bad=out/("detail-"+case+".pdf")
        drawing(bad,g,detail_mutation=case)
        with fitz.open(bad) as doc:
            try:verify_detail_labels(doc[0],g)
            except ValueError as exc:assert str(exc).startswith("PDF_DETAIL:"),exc
            else:raise AssertionError("Принята неверная выноска: "+case)
    with fitz.open(a) as doc:
        page=doc[0];u=72/25.4
        w=next(w for w in page.get_text("words") if w[4]=="Б" and w[0]/u<450)
        page.draw_rect(fitz.Rect(w[:4]),color=None,fill=(1,1,1),overlay=True)
        try:verify_detail_labels(page,g)
        except ValueError as exc:assert str(exc).startswith("PDF_DETAIL:"),exc
        else:raise AssertionError("Принята скрытая буква выноски.")
    print("PASS: семь подмен обозначения/геометрии/заголовка/видимости выносного элемента отклонены.")
    wrong_trace=out/"wrong-trace.pdf"
    drawing(wrong_trace,g,section_shift=18)
    assert words(a)==words(wrong_trace)
    try: verify(wrong_trace,g,meta)
    except ValueError as exc: assert "след не проходит" in str(exc), exc
    else: raise AssertionError("Смещённый след А–А принят.")

    bridge=out/"filled-hole.pdf"
    with fitz.open(a) as doc:
        page=doc[0];u=72/25.4
        page.draw_rect(fitz.Rect(*(v*u for v in (355,65,363,69))),color=None,fill=(0,0,0))
        doc.save(bridge)
    assert words(a)==words(bridge)
    try: verify(bridge,g,meta)
    except ValueError as exc: assert "полость сквозного отверстия перекрыта" in str(exc), exc
    else: raise AssertionError("Перекрытое отверстие А–А принято.")
    for flag,rule in (("wrong_face","PDF_GDT_TARGET"),("wrong_datum","PDF_DATUM_TARGET")):
        mutant=out/(flag+".pdf")
        drawing(mutant,g,**{flag:True})
        assert words(a)==words(mutant)
        try:
            verify(mutant,g,meta)
        except ValueError as exc:
            assert str(exc).startswith(rule+":"), str(exc)
        else:
            raise AssertionError(f"Векторная подмена {flag} принята.")

    # §6.6: actual rear Ø60 dimension continuation, orientation, physical occlusion.
    assert result["derived_axis_datum"]["role"]=="derived_axis" and result["derived_axis_datum"]["diameter_mm"]==60
    for case in ("legacy_detached","detached","inverted"):
        bad=out/("datum-"+case+".pdf")
        drawing(bad,g,datum_mutation=case)
        assert words(a)==words(bad)
        try:verify(bad,g,meta)
        except ValueError as exc:assert str(exc).startswith("PDF_DATUM_TARGET:"),exc
        else:raise AssertionError(case+" принят.")
    for case,bb in (("masked_bridge",(253.7,201.3,254.3,202.7)),("masked_triangle",(252.2,203.2,255.8,205.7)),("masked_stem",(253.7,207.5,254.3,213.5))):
        bad=out/(case+".pdf")
        with fitz.open(a) as doc:
            page=doc[0];page.draw_rect(fitz.Rect(*[v*72/25.4 for v in bb]),color=None,fill=(1,1,1),overlay=True);doc.save(bad)
        assert words(a)==words(bad)
        try:verify(bad,g,meta)
        except ValueError as exc:assert str(exc).startswith("PDF_DATUM_TARGET:"),exc
        else:raise AssertionError(case+" принят.")
    print("PASS: шесть отрицательных проверок производной базы §6.6.")

# Две идеальные параллельные оси: диаметр отверстия и ориентация
# переднего торца одинаковы. Только отдельное требование к оси их различает.
limit=Decimal("0.08")  # Только учебная цилиндрическая зона, не ТТ листа.
assert 2*Decimal("0.00") <= limit < 2*Decimal("0.06")
print("PASS: А2 совпал; подмена зоны цементации, торца допуска и базы отклонена.")

for source in (MECHANICAL,OPTICAL):
    tests={"3.2":"0.8","3.20001":"2.5","6.3":"2.5","12.5":"2.5","12.50001":"8","16":"8"}
    assert all(ra_base(ra,source)==Decimal(base) for ra,base in tests.items())
assert check_length("0.8",MECHANICAL,5,("4","4.1"),"0.08")["length_status"]=="depends_on_actual_length"
assert check_length("0.8",MECHANICAL,5,("4","4.1"),"0.11")["length_status"]=="insufficient_length"
try:
    ra_base("6.3","ГОСТ Р 71448-2024 без поправки")
except ValueError:
    pass
else:
    raise AssertionError("Принята неверифицированная редакция таблицы.")
print("PASS: границы Ra и осевая трасса проверены; метод измерения не назначен.")
