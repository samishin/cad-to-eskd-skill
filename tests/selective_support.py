"""Спецификация альтернатив, фактический состав, размерный подбор и подмены PDF."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from selective_fit import assess,installed
from selective_support_geometry import selection
from selective_support_sheet import audit,draw,spec,U

P=ROOT/"examples/selective-support"
R=json.loads((P/"requirements.json").read_text())
S=selection(R)
ROWS=R["rows"]

def reject(action, expected):
    try:
        action()
    except ValueError as ex:
        assert str(ex)==expected,ex
    else:
        raise AssertionError("Не обнаружена подмена: "+expected)

def run(lib):
    result=installed(S,ROWS,{1:1,2:1,3:1,4:1,6:1},100)
    assert sum(r["qty"] for r in ROWS[4:])==3
    assert result["installed_ring_total_if_units_accepted"]==100
    assert result["purchase_distribution"] is None
    reject(lambda:installed(S,ROWS,{p:1 for p in range(1,8)}),"SELECT_OCCURRENCE")
    reject(lambda:installed(S,ROWS,{p:1 for p in range(1,5)}),"SELECT_OCCURRENCE")
    reject(lambda:installed(S,ROWS,{1:1,2:1,3:1,4:2,6:1}),"SELECT_FIXED")
    reject(lambda:installed(S,ROWS[:-1]+[dict(ROWS[-1],note="")],
                           {1:1,2:1,3:1,4:1,6:1}),"SELECT_ROWS")

    rings={p:dict(specimen_id=f"example-{p}",designation=S["positions"][p],
                  thickness_um=[t-2,t+2]) for p,t in ((5,3900),(6,4000),(7,4100))}
    report={**S,"rule":"closed_interval","method_ref":"Учебные интервалы",
            "assembly_id":"example-A","actual_measurements":True,"rings":rings}
    for h,pos in ((4100,5),(4200,6),(4300,7)):
        v=assess(S,ROWS,dict(report,before_ring_um=[h-3,h+3]))
        assert v["confirmed_positions"]==[pos] and not v["release_allowed"]
        assert v["by_position"][pos]["gap_um"]==[195,205]
    h=dict(report,before_ring_um=[4217,4223])
    v=assess(S,ROWS,h)
    assert v["state"]=="not_established" and v["by_position"][6]["gap_um"]==[215,225]
    v=assess(S,ROWS,dict(h,before_ring_um=[4247,4253]))
    assert v["state"]=="no_measured_candidate"
    assert assess(S,ROWS,dict(h,before_ring_um=[4247,4253],rings={6:rings[6]}))["state"]=="not_established"
    for patch in (dict(revision="02"),dict(gap_id="housing"),dict(actual_measurements=False)):
        assert assess(S,ROWS,dict(h,**patch))["state"]=="not_established"
    reject(lambda:assess(S,ROWS,dict(h,rings={6:rings[5]})),"SELECT_MEASUREMENT_BINDING")

    geom=["/usr/bin/python3",str(ROOT/"scripts/selective_support_geometry.py")]
    cmd=[*geom,str(P/"support.step"),str(P/"requirements.json"),"--freecad-lib",lib]
    g=json.loads(subprocess.check_output(cmd,text=True))
    assert audit(P/"drawing.pdf",P/"specification.pdf",g,R)["specification_sha256"]==R["specification_sha256"]
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        for tag,code in (("callout","SELECTIVE_PDF_CALLOUT"),("gap","SELECTIVE_PDF_GAP"),
                         ("two","SELECTIVE_PDF_REQUIREMENTS")):
            d=w/(tag+".pdf");draw(d,g,R,tag)
            reject(lambda:audit(d,P/"specification.pdf",g,R),code)
        for tag in ("qty","swap","unmark"):
            d=w/(tag+".pdf");spec(d,R,tag)
            reject(lambda:audit(P/"drawing.pdf",d,g,R),"SELECTIVE_PDF_SPEC_ROW")
        d=w/"masked.pdf"
        with fitz.open(P/"specification.pdf") as doc:
            page=doc[0];before=page.get_text()
            page.draw_rect(fitz.Rect(*(x*U for x in (186,110,202,115))),color=None,fill=(1,1,1),overlay=True)
            assert page.get_text()==before
            doc.save(d)
        reject(lambda:audit(P/"drawing.pdf",d,g,R),"SELECTIVE_PDF_SPEC_ROW")
        # Чистый скан не принимается как уже распознанные строки.
        d=w/"raster-only.pdf"
        with fitz.open(P/"specification.pdf") as doc,fitz.open() as raster:
            px=doc[0].get_pixmap(dpi=200,colorspace=fitz.csGRAY)
            page=raster.new_page(width=doc[0].rect.width,height=doc[0].rect.height)
            page.insert_image(page.rect,pixmap=px)
            assert not page.get_text().strip()
            raster.save(d)
        reject(lambda:audit(P/"drawing.pdf",d,g,R),"SELECTIVE_PDF_SPEC_LINK")

        alt=w/"changed.step"; req=w/"requirements.json"
        script=(
            "import sys;sys.path[:0]=sys.argv[1:3];"
            "from selective_support_geometry import bodies;"
            "import FreeCAD,Part;"
            "V=FreeCAD.Vector;"
            "p=bodies();b=p[6].copy();b.translate(V(55,0,0));"
            "Part.Compound([*p.values(),b]).exportStep(sys.argv[3])"
        )
        subprocess.run(["/usr/bin/python3","-c",script,lib,str(ROOT/"scripts"),str(alt)],
                       check=True,capture_output=True)
        req.write_text(json.dumps(dict(R,step_sha256=sha256(alt.read_bytes()).hexdigest())))
        p=subprocess.run([*geom,str(alt),str(req),"--freecad-lib",lib],
                         capture_output=True,text=True)
        assert p.returncode and "SELECTIVE_STEP_OCCURRENCE" in p.stderr,p
    print("PASS: состав и подбор, 7 подмен PDF, отказ чистого скана, 1 подмена STEP.")

if __name__=="__main__":
    run(sys.argv[1])
