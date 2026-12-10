"""Приёмка корпуса: несколько входных граней и пересечение каналов."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.path.insert(0,sys.argv[1])
import FreeCAD as App
import FreeCADGui as Gui
import Part
for p in (Path(App.getResourceDir())/"Mod").iterdir():
    if p.is_dir():
        sys.path.append(str(p))
Gui.showMainWindow()
base=Path(__file__).resolve().parents[1]
generate=runpy.run_path(str(base/"scripts/step_draft.FCMacro"))["make_draft"]
backend=runpy.run_path(str(base/"scripts/housing.py"))
V=App.Vector

def fixture(branch_depth=39):
    # Главный сквозной X-канал, вход в него спереди, две глухие
    # цилиндрические стенки спереди и сзади, верхняя двухступенчатая расточка.
    return Part.makeBox(120,90,54).cut([
        Part.makeCylinder(12,120,V(0,38,24),V(1,0,0)),
        Part.makeCylinder(3.5,branch_depth,V(65,0,24),V(0,1,0)),
        Part.makeCylinder(4.5,12,V(24,0,42),V(0,1,0)),
        Part.makeCylinder(4,8,V(92,90,42),V(0,-1,0)),
        Part.makeCylinder(5,21,V(35,67,54),V(0,0,-1)),
        Part.makeCylinder(8,5,V(35,67,54),V(0,0,-1)),
    ]).removeSplitter()

def test(root):
    body=fixture()
    step=root/"cross-drilled-housing.step"
    body.exportStep(str(step))
    d={"source":"Учебная КД rev A","designation":"СПУРВ.0004","title":"Корпус каналов","material":"Сталь 45 ГОСТ 1050-2013",
       "step_sha256":hashlib.sha256(step.read_bytes()).hexdigest(),
       "housing_roughness":[{"hole":2,"parameter":"Ra","value_um":1.6},{"hole":4,"parameter":"Rz","value_um":12.5}],
       "housing_notes":["Знаки шероховатости относятся к стенкам каналов 2 и 4.",
                        "Проверить свободный проход в месте пересечения каналов."]}
    (root/"cross-drilled-housing-requirements.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    out=root/"result"
    rep=generate(step,out,declared=d,housing=True)
    g=rep["housing"]
    assert g["status"]=="verified_geometry",g
    assert g["gabarit_mm"]==[120.0,90.0,54.0]
    assert g["intersection_depth_unavailable"]==[2]
    want=[(1,"Y−",24,42),(2,"Y−",65,24),(3,"Z+",35,67),(4,"X+",38,24),(5,"Y+",28,42)]
    assert [(h["id"],h["side"],h["u"],h["v"]) for h in g["holes"]]==want,g
    crossed=g["holes"][1]["stages"][0]
    assert crossed["target"]==4 and "end" not in crossed and crossed["termination"]=="intersection"
    assert g["holes"][2]["stages"]==[
        {"diameter":16,"start":0,"end":5,"termination":"shoulder"},
        {"diameter":10,"start":5,"end":21,"termination":"blind"}]
    assert g["holes"][3]["stages"][0]["termination"]=="through"
    assert g["holes"][4]["stages"][0]["end"]==8
    assert g["symmetric_difference_mm3"] < g["verification_tolerance_mm3"]
    assert rep["eskd_review"]["release_allowed"] is False
    assert g["pdf_checks"]["cells_bound_to_faces"] and g["pdf_checks"]["badges_bound_to_centers"]
    assert g["section"]["page"]==6 and g["section"]["z_step"]==24 and g["section"]["channels"]==[2,4]
    assert [s["parameter"] for s in g["section"]["surface_marks"]]==["Ra","Rz"]
    assert all(s["wall_checked"] for s in g["section"]["surface_marks"])
    pdf_text=subprocess.check_output(["pdftotext","-layout",str(out/"drawing.pdf"),"-"],encoding="utf8")
    page6=pdf_text.split("\f")[5]
    assert "Ra 1,6" in page6 and "Rz 12,5" in page6 and "ТЕХНИЧЕСКИЕ ТРЕБОВАНИЯ" in page6,page6
    print("PASS: корпус с каналами на 4 входных гранях и выхода в поперечный канал; PDF сверён по ячейкам и видам.")
    for name,value in (("face","Z+"),("cell","⌀99")):
        fault=deepcopy(g)
        if name=="face":
            fault["faces"][0]["heading"]="ВИД СВЕРХУ (Z+)"
            fault["faces"][0]["side"]=value
        else:
            c=next(c for c in fault["faces"][0]["cells"] if c["text"]=="⌀7")
            c["text"]=value
        try:
            backend["verify_pdf"](out/"drawing.pdf",fault)
        except RuntimeError:
            pass
        else:
            raise AssertionError(name)
    print("PASS: подмена грани и диаметра в ведомости не проходят.")
    wrong_tip=deepcopy(g)
    a,b=wrong_tip["section"]["surface_marks"]
    a["tip_page_mm"],b["tip_page_mm"]=b["tip_page_mm"],a["tip_page_mm"]
    try:
        backend["verify_pdf"](out/"drawing.pdf",wrong_tip)
    except RuntimeError as err:
        assert "Наконечник" in str(err), err
    else:
        raise AssertionError("Смещение наконечника не обнаружено.")
    print("PASS: смещение наконечника на соседнюю поверхность обнаруживается по PDF.")

    for name,decl in [("hash",{**d,"step_sha256":"0"*64}),
                      ("wrong-wall",{**d,"housing_roughness":[{"hole":1,"parameter":"Ra","value_um":1.6}]})]:
        try:
            generate(step,root/name,declared=decl,housing=True)
        except ValueError:
            assert not (root/name).exists()
        else:
            raise AssertionError(name)
    print("PASS: параметры из другой ревизии или для стенки вне разреза не наносятся.")

    plain=generate(step,root/"without-requirements",housing=True)
    assert plain["housing"]["section"]["surface_marks"]==[]
    assert "technical_requirements" not in plain["housing"]["section"]
    text2=subprocess.check_output(["pdftotext","-layout",str(root/"without-requirements/drawing.pdf"),"-"],encoding="utf-8")
    assert "Ra 1,6" not in text2 and "Rz 12,5" not in text2
    print("PASS: без источника не добавляются шероховатость и технические требования.")

    # Снаружи те же пять устьев, внутри между каналами 2 и 4 остаётся 4 мм.
    separated=root/"wall-retained.step"
    fixture(22).exportStep(str(separated))
    separate=generate(separated,root/"wall-retained",housing=True)["housing"]
    assert g["section"]["condition"]=="intersecting" and separate["section"]["condition"]=="separate"
    assert separate["section"]["channels"]==[2,4] and separate["section"]["page"]==6
    assert separate["holes"][1]["stages"] == [{"diameter":7,"start":0,"end":22,"termination":"blind"}]
    assert [(h["side"],h["u"],h["v"],h["stages"][0]["diameter"]) for h in g["holes"]]==[
            (h["side"],h["u"],h["v"],h["stages"][0]["diameter"]) for h in separate["holes"]]
    print("PASS: тот же рисунок устьев, но отдельные каналы; вместо выхода указан конец у плоского дна.")

    # Одинаковые отверстия на разных гранях не группируются одним количеством.
    grid=Part.makeBox(100,72,48).cut([
        *(Part.makeCylinder(4,8,V(x,y,48),V(0,0,-1)) for x,y in ((15,18),(42,34),(81,55))),
        *(Part.makeCylinder(4,8,V(x,0,z),V(0,1,0)) for x,z in ((25,15),(60,28))),
    ])
    grid_step=root/"same-diameter-different-faces.step"
    grid.exportStep(str(grid_step))
    pattern=generate(grid_step,root/"same-diameter-different-faces",housing=True)["housing"]
    assert [len(f["numbers"]) for f in pattern["faces"]]==[2,3]
    assert set(pattern["faces"][0]["numbers"]).isdisjoint(pattern["faces"][1]["numbers"])
    swapped=deepcopy(pattern)
    shifted=swapped["faces"][0]["badge_positions_mm"][0]
    shifted[0]=swapped["faces"][1]["numbers"][0]
    try:
        backend["verify_pdf"](root/"same-diameter-different-faces"/"drawing.pdf",swapped)
    except RuntimeError as err:
        assert "Поз." in str(err)
    else:
        raise AssertionError("Маркер другой грани не обнаружен.")
    print("PASS: два и три одинаковых отверстия не объединены; маркер другой грани не проходит.")

    for name,invalid in [
        ("hidden",body.cut(Part.makeCylinder(2,7,V(110,25,10)))),
        ("taper",body.cut(Part.makeCone(5,2,8,V(20,65,54),V(0,0,-1)))),
        ("incline",body.cut(Part.makeCylinder(3,10,V(100,65,54),V(-1,0,-2)))),
    ]:
        bad=root/(name+".step")
        invalid.exportStep(str(bad))
        check=generate(bad,root/name,housing=True)
        assert check["housing"]["status"]=="geometry_unresolved"
        assert check["sheet"]["fields"]["sheets"]=="1"
    print("PASS: закрытая полость, конусное дно и наклонное отверстие не получают ложный полный комплект.")

if len(sys.argv)>2:
    dest=Path(sys.argv[2]).resolve()
    dest.mkdir()
    test(dest)
else:
    with tempfile.TemporaryDirectory(prefix="spurv-housing-") as tmp:
        test(Path(tmp))
