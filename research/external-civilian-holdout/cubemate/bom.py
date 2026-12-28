"""Small independent check of selected quantities and alternatives in one frozen Guide."""
import fitz, hashlib, json
from pathlib import Path
assert hashlib.sha256(Path("Guide.pdf").read_bytes()).hexdigest()=="8f0b1904efa5c10a94ce5464cb3bebb5bc2194a11c0e2f91d4b55ae8c089dec9"
with fitz.open("Guide.pdf") as d:
    assert len(d)==16
    def cell(page, y0, y1, key, quantity):
        p=d[page-1]
        assert tuple(p.rect)[2:]==(612,792)
        name=" ".join(p.get_text(clip=fitz.Rect(129,y0,275,y1)).split())
        qty=" ".join(p.get_text(clip=fitz.Rect(277,y0,326,y1)).split())
        assert key in name and qty==quantity,(key,name,qty)
        return qty
    structure=[int(cell(3,a,b,k,n)) for a,b,k,n in [
        (138,164,"RA drive","1"),(170,206,"DEC drive","1"),
        (213,244,"counterweight","1"),(246,277,"Left side","1"),
        (279,310,"Right side","1"),(312,342,"Top plate","1"),(345,377,"Motor mounting","2")]]
    assert sum(structure)==8
    nominal_count=int(cell(3,529,559,"80-tooth","2"))
    substitute=cell(3,563,599,"48-tooth","Optional substitute")
    # Same row has both alternatives; the quantity is a non-numeric condition, not zero or extra units.
    assert "60-tooth" in d[2].get_text(clip=fitz.Rect(129,563,275,599))
    countersunk=int(cell(4,376,405,"M3 × 8 mm countersunk","4"))
    button=int(cell(4,409,438,"M3 × 8 mm button-head","4"))
    wedge_qty=int(cell(4,645,678,"OR Losmandy","1"))
    unquantified=cell(4,579,608,"Removable wiring","As required")
    report={"structural_instances":sum(structure),"structural_rows":len(structure),
      "selected_pulley_qty":nominal_count,"pulley_alternatives_quantity_text":substitute,
      "fastener_m3x8":{"countersunk":countersunk,"button_head":button},
      "interface_choice_qty":wedge_qty,"unquantified":unquantified,
      "full_assembly_step_compared":False,"eskd_specification_verified":False}
    print(json.dumps(report,indent=2))
