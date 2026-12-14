"""Регрессия: один жёсткий шаблон и подтверждённая привязка двух знаков Ⓜ."""
from fractions import Fraction as F
import json
from pathlib import Path
from subprocess import check_output
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from slot_datum_group import frame_roles, shared_setup

cells=("позиция","⌀0,10 Ⓜ","А","Б","В Ⓜ")
def check(offsets=(160,150),width=10200,diameters=(8040,8040),frame=cells):
    fm,dm=frame_roles(association_verified=True,cells=frame)
    return shared_setup(feature_m=fm,datum_m=dm,slot_limits_um=(10000,10200),
                        slot_actual_um=width,hole_limits_um=(8000,8200),diameter_tol_um=100,
                        actual_diameters_um=diameters,offsets_y_um=offsets)

good=check()
assert good["shared_window_um"]==(90,100) and good["virtual_pin_diameter_um"]==7900
assert good["manufacturing_release_allowed"] is False
bad=check((160,-160))
assert bad["individual_windows_um"]==((90,100),(-100,-90))
assert bad["state"]=="no_shared_setup" and bad["separation_um"]==180
assert check(frame=cells[:-1]+("В",))["state"]=="no_shared_setup"
assert check(frame=(cells[0],"⌀0,10",*cells[2:]))["state"]=="no_shared_setup"
assert check((170,160))["state"]=="ideal_single_setup"
assert check((171,160))["separation_um"]==1
assert check(width=10170)["state"]=="no_shared_setup"
assert check(width=10001,offsets=(70,70))["shared_window_um"]==(0,F(1,2))
assert check(diameters=(8040,8001),offsets=(160,150))["shared_window_um"]==(F(199,2),100)
assert check(diameters=(8040,7999))["state"]=="size_out_of_limits"
assert check(width=10201)["state"]=="size_out_of_limits"
for frame,verified,reason in (
    (cells,False,"FRAME_ASSOCIATION_UNVERIFIED"),
    ((cells[0],"⌀0,10","А","Б Ⓜ","В Ⓜ"),True,"FRAME_UNSUPPORTED"),
    ((cells[0],cells[1],"Б","А",cells[-1]),True,"FRAME_UNSUPPORTED"),
    ((cells[0],cells[1],"А","Б","В Ⓜ Ⓜ"),True,"FRAME_UNSUPPORTED"),
):
    try:
        frame_roles(association_verified=verified,cells=frame)
    except ValueError as exc:
        assert str(exc)==reason
    else:
        raise AssertionError(reason)

# Независимый перебор допустимых положений для участков с целыми и половинными мкм.
for width in (10000,10001,10003,10170,10200):
    for y1 in (-171,-160,-70,0,70,160,171):
        for y2 in (-160,-70,0,70,150):
            for d2 in (8001,8040,8199):
                positions=[F(u,2) for u in range(10000-width,width-10000+1)
                           if abs(2*y1-u)<=140 and abs(2*y2-u)<=d2-7900]
                expected=(positions[0],positions[-1]) if positions else None
                assert check((y1,y2),width,(8040,d2))["shared_window_um"]==expected

if len(sys.argv)>1:
    # Независимая объёмная проверка: STEP после повторного импорта,
    # физические коллизии трёх элементов одного шаблона.
    volumes=json.loads(check_output(["/usr/bin/python3","-c","""
import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
def trial(y1,y2,shifts):
    plate=Part.makeBox(100,50,12)
    plate=plate.cut(Part.makeBox(20,10.2,12,V(40,19.9,0)))
    for x,y in ((20,y1),(80,y2)):
        plate=plate.cut(Part.makeCylinder(4.02,12,V(x,25+y,0)))
    with tempfile.TemporaryDirectory() as work:
        p=Path(work)/'measured.step'
        plate.exportStep(str(p));plate=Part.read(str(p))
        assert plate.isValid() and len(plate.Solids)==1
    return [[plate.common(g).Volume for g in
             (Part.makeBox(18,10,12,V(41,20+u,0)),
              Part.makeCylinder(3.95,12,V(20,25+u,0)),
              Part.makeCylinder(3.95,12,V(80,25+u,0)))] for u in shifts]
print(json.dumps([trial(.160,.150,(.095,.110)),trial(.160,-.160,(.095,-.095,0))]))
""",sys.argv[1]]))
    clear,slot_over=volumes[0]
    left,right,center=volumes[1]
    eps=1e-8
    assert max(map(abs,clear))<eps and slot_over[0]>eps,volumes
    assert max(abs(left[0]),abs(left[1]),abs(right[0]),abs(right[2]))<eps,volumes
    assert min(left[2],right[1],center[1],center[2])>eps,volumes
    print("B-Rep: объёмы коллизий [симулятор паза, палец 1, палец 2], мм³:",volumes)

print("PASS: совместная установка, два ложных раздельных прохода, ячейки Ⓜ и 525 точных сверок.")
