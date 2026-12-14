"""Одна длина, два распределения съёма и невидимый центр в синтетическом скане."""

from copy import deepcopy
from math import hypot
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from center_hole_removal import ENDS,verify

REQ=dict(designation="СПУРВ.ТЕСТ",revision="01",requirement_ref="Учебный паспорт",
         finished_center_holes={e:"forbidden" for e in ENDS})

def process(a,b):
    return dict(designation=REQ["designation"],revision="01",stock_id="A",
                stage="before_final_facing",registration_ref="Учебная общая ось и две плоскости",
                model="full_planes_perpendicular_to_registered_axis",
                ends={e:dict(face_id=e,depth_origin_face=e,removal_origin_face=e,
                             depth_kind="full_cavity_axial_max",cut_kind="full_plane_local_removal",
                             depth_ref="Полная полость",cut_ref="Учебные границы съёма",
                             depth_um=[4180,4220],removal_um=[s-30,s+30])
                      for e,s in zip(ENDS,(a,b))})

def contracts():
    cases=[(4300,4300,[50,150],[50,150],"removal_proved_for_model"),
           (4000,4600,[-250,-150],[350,450],"remaining_in_this_setup"),
           (4200,4400,[-50,50],[150,250],"not_established")]
    for a,b,l,r,expected in cases:
        assert a+b==8600
        data=process(a,b)
        assert verify(REQ,data)=={"status":expected,"release_allowed":False,
            "ends":{e:{"margin_um":margin,"status": "remaining" if margin[1]<0
                       else "removed_with_positive_margin" if margin[0]>0
                       else "not_established"}
                    for e,margin in zip(ENDS,(l,r))}}
    good=process(4300,4300)
    for wrong in (dict(stage="finished"),dict(revision="02"),dict(registration_ref=" "),
                  dict(ends={}),dict(model="tilted_or_partial_plane")):
        assert verify(REQ,dict(good,**wrong))["status"]=="not_established"
    for wrong in (dict(depth_kind="gost_table_minimum"),dict(depth_kind="l1_pilot"),
                  dict(depth_origin_face="right_end"),dict(cut_kind="total_allowance")):
        bad=deepcopy(good);bad["ends"]["left_end"].update(wrong)
        assert verify(REQ,bad)["status"]=="not_established"
    assert verify(dict(REQ,finished_center_holes={}),good)["reason"]=="requirement"

def cad(lib,folder):
    sys.path.insert(0,lib)
    import FreeCAD
    from FreeCAD import Vector as V
    import Part
    length=168.6
    stock=Part.makeCylinder(20,length,V(),V(1,0,0))
    left=Part.makeCone(3.35,0,4.2,V(),V(1,0,0))
    right=Part.makeCone(3.35,0,4.2,V(length,0,0),V(-1,0,0))
    inp=folder/"stock.step"
    stock.cut(left).cut(right).exportStep(str(inp))
    stock=Part.read(str(inp))
    assert stock.isValid() and len(stock.Solids)==1
    outputs=[]
    for i,shift in enumerate((4.3,4.0)):
        crop=Part.makeBox(160,50,50,V(shift,-25,-25))
        p=folder/f"face-{i}.step"
        stock.common(crop).exportStep(str(p))
        out=Part.read(str(p))
        assert out.isValid() and len(out.Solids)==1
        assert abs(out.BoundBox.XLength-160)<1e-8
        outputs.append(out)
    good,bad=outputs
    # Две одинаковые длины и габариты, но только второй торец имеет центр в B-Rep.
    assert abs(good.BoundBox.YLength-bad.BoundBox.YLength)<1e-8
    for g,depth in ((good,0),(bad,.2)):
        cones=[f for f in g.Faces if isinstance(f.Surface,Part.Cone)]
        assert len(cones)==bool(depth)
        if cones:
            assert abs(cones[0].BoundBox.XMax-g.BoundBox.XMin-depth)<1e-8

    # Одинаковые видимые точки у обоих торцов при отсутствии наблюдений центра.
    def raw(g,ignore_center):
        x=g.BoundBox.XMin
        queries=[(y,z) for y in range(-19,20) for z in range(-19,20)
                 if (4 if ignore_center else 0)<=hypot(y,z)<=19]
        return {(y,z) for y,z in queries if g.isInside(V(x+.001,y,z),1e-9,True)}
    assert raw(good,True)==raw(bad,True) and raw(good,True)
    assert (0,0) in raw(good,False) and (0,0) not in raw(bad,False)

if __name__=="__main__":
    contracts()
    with tempfile.TemporaryDirectory() as work:
        cad(sys.argv[1],Path(work))
    print("PASS: границы двух торцов, повторный импорт STEP, невидимый центр.")
