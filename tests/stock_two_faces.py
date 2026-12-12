"""Одинаковая локальная толщина, разная возможность разместить плоскую деталь."""

import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from stock_two_faces import evaluate

CONTEXT={"source":"synthetic_map","stock_id":"Условная заготовка",
         "common_datum_ref":"Общие оси STEP",
         "orientation_ref":"Фиксированные нормаль +Z и прямоугольник XY",
         "state_ref":"Синтетическое неизменяемое тело",
         "coverage_ref":"Аналитические плоскости между линиями X=0,100,200",
         "allowance_ref":"Условие учебной пробы: 0,300 мм на сторону",
         "coverage":"bounded_grid_surfaces","roi_um":[0,0,200000,60000],
         "minimum_removal_um":[300,300],"target_thickness_um":10000,
         "surface_bound_um":[0,0]}


def build_contract(nodes, **kwargs):
    return {**CONTEXT,"nodes_um":nodes,**kwargs}


def run(folder, fc_lib):
    sys.path.insert(0,fc_lib)
    import FreeCAD as App
    import Part

    def stock(thickness, bump):
        t,r=thickness/1000,bump/1000
        section=[(0,0),(100,r),(200,0),(200,t),(100,r+t),(0,t)]
        vertices=[App.Vector(x,0,z) for x,z in section]
        solid=Part.Face(Part.makePolygon(vertices+vertices[:1])).extrude(App.Vector(0,60,0))
        file=folder/f"stock-{thickness}-{bump}.step"
        solid.exportStep(str(file))
        shape=Part.read(str(file))
        assert shape.isValid() and len(shape.Solids)==1
        nodes=[]
        for x in (0,100,200):
            for y in (0,60):
                a=Part.makeLine(App.Vector(x,y,-4),App.Vector(x,y,30))
                zs=sorted(v.Point.z for v in shape.common(a).Vertexes)
                assert len(zs)==2
                assert abs((zs[1]-zs[0])*1000-thickness)<.001
                nodes.append((x*1000,y*1000,*map(lambda z:round(z*1000),zs)))
        return shape,nodes

    cases=(
        (12000,0,0,1400,"verified_for_setup"),
        (12000,3000,0,-1600,"insufficient_for_setup"),
        (12000,1400,0,0,"verified_for_setup"),
        (12000,1401,0,-1,"insufficient_for_setup"),
        (11200,600,0,0,"verified_for_setup"),
        (12000,1400,50,-100,"unconfirmed"),
        (12000,1250,50,50,"verified_for_setup"),
    )
    shapes={}
    for t,bump,error,expected,status in cases:
        solid,nodes=stock(t,bump)
        shapes[(t,bump)]=solid
        report=evaluate(build_contract(nodes,surface_bound_um=[error,error]))
        assert (report["guaranteed_margin_um"],report["status"])==(expected,status)
        assert not report["release_allowed"]
        assert report["local_thickness_range_um"]==[t,t]
        assert report["nominal_envelope_um"]==t-bump
        if status=="verified_for_setup" and error==0:
            z0,z1=report["guaranteed_lower_plane_interval_um"]
            z=(z0+z1)/2000-.3
            process_slab=Part.makeBox(200,60,10.6,App.Vector(0,0,z))
            assert process_slab.cut(solid).Volume <.00001
        if bump==3000:
            assert report["nominal_lower_plane_interval_um"]==[3300,1700]
            part=Part.makeBox(200,60,10,App.Vector(0,0,2.5))
            assert part.cut(solid).Volume>0
    assert abs(shapes[12000,0].Volume-shapes[12000,3000].Volume)<.00001

    _,nodes=stock(12000,3000)
    # Карточка, несогласованная ориентация и отдельно измеренные точки не дают приёмку.
    candidates=[{"source":"supplier_catalog","stock_id":"ЯРТД0267087"},
                build_contract(nodes,orientation_ref=" "),
                build_contract(nodes,common_datum_ref=" "),
                build_contract(nodes[:-1]),
                build_contract([p for p in nodes if p[0]!=100000],coverage="isolated_samples"),
                build_contract(nodes,roi_um=[0,0,210000,60000])]
    for data in candidates:
        assert evaluate(data)["status"]=="unconfirmed"

    contract=folder/"stock-map.json"
    contract.write_text(json.dumps(build_contract(nodes),ensure_ascii=False),encoding="utf-8")
    result=json.loads(check_output([sys.executable,str(ROOT/"scripts/stock_two_faces.py"),str(contract)]))
    assert result["status"]=="insufficient_for_setup" and result["cannot_exceed_margin_um"]==-1600
    print("PASS: 6 уникальных STEP, 7 предельных сценариев и 6 случаев без подтверждения.")


if __name__=="__main__":
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
        out.mkdir(parents=True,exist_ok=True)
        run(out,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),sys.argv[1])
