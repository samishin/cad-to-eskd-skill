"""Адресная приёмка пружины, схемы и видимых элементов диаграммы."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import leaf_spring_sheet as drawing
P=ROOT/"examples/leaf-spring"
R=json.loads((P/"requirements.json").read_text())
LIB="/usr/lib/freecad/lib"


def reject(fn,key):
    try:fn()
    except ValueError as ex:assert key in str(ex),ex
    else:raise AssertionError(key)


def main():
    g=json.loads(subprocess.check_output([
        "/usr/bin/python3",str(ROOT/"scripts/leaf_spring_geometry.py"),str(P/"spring.step"),
        str(P/"requirements.json"),"--freecad-lib",LIB]))
    pdf=P/"drawing.pdf"
    assert drawing.audit(pdf,g,R)["manufacturing_release_allowed"] is False
    reject(lambda:drawing.audit(pdf,g,R|{"manufacturing_release_allowed":True}),"SPRING_REQUIREMENTS")
    reject(lambda:drawing.audit(pdf,g,R|{"cad_axes_of_test":["+X","+Y","+Z"]}),"SPRING_REQUIREMENTS")
    with fitz.open(pdf) as doc:words=Counter(doc[0].get_text().split())
    with tempfile.TemporaryDirectory() as work:
        for mode,key in (("swap_bands","SPRING_PLOT_BAND"),("force_unit","SPRING_PLOT_UNITS"),
                         ("missing_marker","SPRING_PLOT_MARKER"),("load_shift","SPRING_FIXTURE")):
            p=Path(work)/f"{mode}.pdf"
            drawing.draw(p,g,R,mode)
            if mode!="force_unit":
                with fitz.open(p) as doc:assert Counter(doc[0].get_text().split())==words
            reject(lambda:drawing.audit(p,g,R),key)
        src="""
import sys
sys.path[:0]=[sys.argv[1],sys.argv[2]]
from pathlib import Path
from leaf_spring_geometry import import_cad,model,verify
import_cad()
p=Path(sys.argv[3])
model([(9,6),(19,-6)]).exportStep(str(p))
try:verify(p)
except ValueError as e:assert str(e)=="SPRING_HOLE_ADDRESS"
else:raise AssertionError("mirror")
"""
        subprocess.run(["/usr/bin/python3","-c",src,LIB,str(ROOT/"scripts"),
                        str(Path(work)/"mirror.step")],check=True)
    print("PASS: подмена полосы, единицы, маркера, точки нагрузки и зеркальные отверстия отклонены.")


if __name__=="__main__":
    main()
