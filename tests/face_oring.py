"""Заполнение и обжатие: предельные размеры, упор и независимый STEP-оракул."""
from itertools import product
from math import pi
from pathlib import Path
import tempfile
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from face_oring import evaluate

ID={"designation":"учебная торцовая крышка","revision":"01","position":"поз. 3",
    "groove_ref":"торцовая канавка","mating_face_ref":"торец крышки"}
R={**ID,"scope":"synthetic_static_axial","ring_standard":"ГОСТ 9833-73",
   "ring_code":"040-045-30","accuracy_group":2,"quantity":1,"minimum_squeeze_ppm":150000,
   "maximum_fill_ppm":900000,"volume_growth_ppm":[0,40000],"growth_basis_ref":"условный учебный сценарий"}
A={**ID,"linear_unit":"um","state":"assembled","closure_evidence_ref":"учебный упор",
   "groove_depth_um":[2270,2430],"closure_gap_um":[0,0],"void_model":"closed_rectangular_annulus",
   "void_evidence_ref":"синтетический разрез","groove_width_um":[3950,4250],"mean_diameter_um":[42000,42000]}


def run(fc_lib):
    # Перебор всех предельных сочетаний, объемы в мм³.
    ratios=[(pi**2*(d+t)*t*t/4)*(1+g)/(pi*42*w*h)
            for d,t,w,h,g in product((38.3,39),(2.9,3.2),(3.95,4.25),(2.27,2.43),(0,.04))]
    r=evaluate(R,A)
    assert r["fill"]["percent"]==[round(min(ratios)*100,6),round(max(ratios)*100,6)]
    assert r["fill"]["status"]=="model_maximum_not_guaranteed"
    assert round(r["fill"]["percent"][1],3)==93.727
    dry=evaluate(R|{"volume_growth_ppm":[0,0]},A)
    assert round(dry["fill"]["percent"][1],3)==90.122
    assert round(r["squeeze"]["percent"][0],3)==16.207
    assert evaluate(R,A|{"groove_width_um":[4250,4250]})["fill"]["status"]=="model_below_maximum"
    assert round(pi**2*42*9/4/(pi*42*4.1*2.35)*100,3)==73.364
    assert round(pi**2*42.1*3.1**2/4*1.04/(pi*42*3.95*2.27)*100,3)==87.752
    open_gap=evaluate(R,A|{"closure_gap_um":[100,100],"void_model":"unconfirmed_open_gap"})
    assert round(open_gap["squeeze"]["percent"][0],3)==12.759
    assert open_gap["squeeze"]["status"]=="model_minimum_not_guaranteed"
    assert open_gap["fill"]["status"]=="not_established"
    for patch in ({"accuracy_group":1},{"ring_code":"040-045"},{"quantity":2},{"revision":"03"}):
        assert evaluate(R|patch,A)["fill"]["status"]=="not_established"
    for patch in ({"state":"machined_only"},{"mating_face_ref":"другой торец"},{"closure_gap_um":None},
                  {"void_evidence_ref":""},{"void_model":"unconfirmed_rounded_groove"}):
        assert evaluate(R,A|patch)["fill"]["status"]=="not_established"
    assert not r["leak_tightness_verified"] and not r["release_allowed"]

    sys.path.insert(0,fc_lib)
    import FreeCAD
    import Part
    # STEP монолитных измерительных эталонов: свободное кольцо и предельная полость,
    # не STEP готовой крышки, и не сжатое кольцо в сборке.
    torus=Part.makeTorus((39+3.2)/2,3.2/2)
    outer,inner=(42+3.95)/2,(42-3.95)/2
    void=Part.makeCylinder(outer,2.27).cut(Part.makeCylinder(inner,2.27))
    with tempfile.TemporaryDirectory() as tmp:
        volumes=[]
        for i,s in enumerate((torus,void)):
            f=str(Path(tmp)/f"{i}.step")
            s.exportStep(f)
            g=Part.read(f)
            assert g.isValid() and len(g.Solids)==1
            volumes.append(g.Volume)
        assert abs(100*1.04*volumes[0]/volumes[1]-r["fill"]["percent"][1])<1e-6
    print("PASS: пределы кольца, замкнутая полость и геометрическое обжатие; повторно открыты два STEP.")


if __name__=="__main__":
    run(sys.argv[1])
