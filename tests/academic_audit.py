"""Проверка конечного PDF на настоящих подменах, без данных генератора."""
from pathlib import Path
import json
import runpy
import tempfile
from copy import deepcopy
import fitz

root=Path(__file__).resolve().parents[1]
a=runpy.run_path(str(root/"scripts/academic_audit.py"))
base=root/"examples"
spec=json.loads((base/"gearbox-acceptance.json").read_text(encoding="utf-8"))
req=base/"gearbox-casting.json"
step=base/"gearbox-casting.step"
pdf=base/"gearbox-output/drawing.pdf"

def grade(path=pdf,as_of="2026-12-10",early=(),requirements=req):
    return a["check"](step,requirements,path,spec,as_of,early)
def status(r,key):
    return next(row["status"] for row in r["checks"] if row["id"]==key)
def rect(coords):
    return fitz.Rect(*[q*72/25.4 for q in coords])
def point(x,y):
    return fitz.Point(x*72/25.4,y*72/25.4)

r=grade()
assert r["verdict"]=="academic_subset_pass" and r["production_allowed"] is False
assert len(r["checks"])==9
print("PASS: независимая приёмка эталона (9 групп); выпуска в производство нет.")
with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    def mutant(name,f,expected):
        path=work/(name+".pdf")
        with fitz.open(pdf) as d:
            f(d)
            d.save(path)
        outcome=grade(path)
        assert outcome["verdict"]=="no_pass" and status(outcome,expected)=="fail",(name,outcome)
        print(f"PASS: {name} → {expected}.")
    mutant("лишний лист",lambda d:d.new_page(),"sheet")
    def fill(d):d[0].draw_rect(rect([429,232,435,238]),color=None,fill=(0,0,0))
    mutant("заливка в полости при сохранении текста",fill,"section_render")
    def missing_hatch(d):d[0].draw_rect(rect([371,232,377,238]),color=None,fill=(1,1,1))
    mutant("исчезла штриховка металла",missing_hatch,"section_render")
    def missing_scale_geometry(d):
        p=d[0]
        p.draw_rect(rect([99,53,241,59]),color=None,fill=(1,1,1))
        p.draw_line(point(109,56.9),point(231,56.9),color=(0,0,0),width=.9)
    mutant("штамп 1:2 сохранён, но размерная линия укорочена",missing_scale_geometry,"scale_geometry")
    def bad_dimensions(d):
        p=d[0]
        rects=p.search_for("280",clip=rect([151,46,192,58]))
        assert len(rects)==1
        b=rects[0]
        p.add_redact_annot(b+(-.3,-.3,.3,.3),fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        p.insert_text(fitz.Point(b.x0,b.y1-3),"208",fontsize=13.8)
        # Возвращаем число 280 в другое место: поиск строки не поймает подмену.
        p.insert_text(point(360,70),"280",fontsize=13.8)
    mutant("размер 280 перенесён в чужую зону",bad_dimensions,"dimensions")
    def erase_ref_star(d):
        p=d[0]
        area=rect([151,46,192,58])
        b=p.search_for("*",clip=area)[0]
        p.add_redact_annot(b+(-.08,-.08,.08,.08),fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        assert p.search_for("280",clip=area) and not p.search_for("*",clip=area)
    mutant("280 сохранено, знак справочного размера потерян",erase_ref_star,"dimensions")
    def erase_ref_note(d):
        p=d[0]
        area=rect([410,341,580,349])
        p.add_redact_annot(area,fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
    mutant("звёздочки сохранены, смысл звёздочки удалён из ТТ",erase_ref_note,"requirements")
    def erase_fit_deviation(d):
        p=d[0]
        area=rect([65,308,122,316])
        b=p.search_for("(+0,030)",clip=area)[0]
        p.add_redact_annot(b+(-.08,-.08,.08,.08),fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        assert p.search_for("H7",clip=area) and not p.search_for("+0,030",clip=area)
    mutant("H7 осталось, но обязательное число +0,030 исчезло",erase_fit_deviation,"requirements")
    def hide_tolerance_value(d):
        p=d[0]
        b=p.search_for("0,05")[0]
        p.add_redact_annot(b+(-.15,-.15,.15,.15),fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        p.insert_text(fitz.Point(b.x0,b.y1-3),"0,5",fontsize=12.8)
    mutant("0,05 в рамке подменён на 0,5",hide_tolerance_value,"gdt_labels")
    def bad_hole_depth(d):
        p=d[0]
        boxes=p.search_for("13:")
        assert len(boxes)==1
        b=boxes[0]
        p.add_redact_annot(b+(-.1,-.1,.1,.1),fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        p.insert_text(fitz.Point(b.x0,b.y1-2),"31:",fontsize=9)
    mutant("глубина крепёжного отверстия 13 подменена на 31",bad_hole_depth,"requirements")
    def bad_cavity_datum(d):
        p=d[0]
        boxes=p.search_for("23;")
        assert len(boxes)==1
        b=boxes[0]
        p.add_redact_annot(b+(-.1,-.1,.1,.1),fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        p.insert_text(fitz.Point(b.x0,b.y1-2),"25;",fontsize=9)
    mutant("отметка дна 23 подменена на 25",bad_cavity_datum,"dimensions")
    altered=json.loads(req.read_text(encoding="utf-8"))
    altered["seats"][0]["depth"]=13
    new=work/"same-model-different-requirements.json"
    new.write_text(json.dumps(altered),encoding="utf-8")
    assert status(grade(requirements=new),"revision")=="fail"
    print("PASS: тот же STEP с новой глубиной в требованиях не получает зачёт.")
for iso,early in (("2026-12-10",["dimensions"]),("2027-10-01",[])):
    r=grade(as_of=iso,early=early)
    assert r["verdict"]=="no_pass" and status(r,"editions")=="unverified"
print("PASS: досрочное применение и дата перехода не дают ложного «проверено по новой редакции».")

gate=runpy.run_path(str(root/"scripts/release_guard.py"))
work=gate["evaluate"](scope="machining_from_approved_blank")
cast=gate["evaluate"](scope="casting_and_machining")
assert not work["allowed"] and not cast["allowed"]
assert not any("уклоны" in s for s in work["design_review_required"])
assert any("заготовку" in s for s in work["design_review_required"])
assert any("уклоны" in s for s in cast["design_review_required"])
print("PASS: утверждённая заготовка и комплект с литьём не смешаны; оба образца остаются черновиками.")
assert gate["joint_feature"](None)["status"]=="unverified"
assert gate["joint_feature"]("in_assembly_without_pilot")["show_on_part_sheet"] is False
assert gate["joint_feature"]("joint_before_assembly")["square_brackets"] is True
print("PASS: одинаковая геометрия не подменяет сведения о стадии совместной обработки.")
