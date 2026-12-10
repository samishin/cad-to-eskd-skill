"""Живой эталон FTC-06 Rev. D: одинаковое тело не доказывает перенос PMI."""
import argparse, json, re, sys, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from step_pmi_intake import inventory
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("ftc_ap242",type=Path);p.add_argument("ftc_ap203",type=Path);p.add_argument("stc_ap242",type=Path)
p.add_argument("--freecad-lib",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.freecad_lib))
import FreeCAD,Part
def shape(path):
    t=Part.read(str(path))
    assert t.isValid() and len(t.Solids)==1
    return t.Solids[0]
def dims(t):
    b=t.optimalBoundingBox(False,False)
    return [round(getattr(b,q+"Length"),6) for q in "XYZ"]
def inv(p):return inventory(p.read_bytes())
def diffvol(s,t):
    b=s.cut(t)
    assert b.isValid()
    return abs(b.Volume)
orig=inv(a.ftc_ap242); empty=inv(a.ftc_ap203);simple=inv(a.stc_ap242)
ref,ap,stc=shape(a.ftc_ap242),shape(a.ftc_ap203),shape(a.stc_ap242)
assert orig["found_records"]["maximum_material"]==4 and simple["found_records"]["datum_target"]==0 and orig["found_records"]["datum_target"]==6
assert empty["content"]=="no_supported_pmi_detected" and simple["content"]=="semantic_records_found"
assert "Position.1" in orig["ambiguous_labels"]
same_name=orig["named_geometric_tolerances"]["Position.1"]
assert len(same_name)==2 and sum(x["max_material"] for x in same_name)==1
with tempfile.TemporaryDirectory() as work:
    f=Path(work)/"solid-only.step"
    ref.exportStep(str(f))
    out=inv(f); dst=shape(f)
    d=[diffvol(ref,dst),diffvol(dst,ref)]
    assert max(d)<=1e-6 and dims(ref)==dims(dst) and out["content"]=="no_supported_pmi_detected"
    # Меняем ровно одно условие максимума, сохраняя количество записей
    # допусков, все идентификаторы, остальные связи и геометрию в файле.
    raw=a.ftc_ap242.read_bytes()
    changed,n=re.subn(rb"(#111=\([^;]*?)\.MAXIMUM_MATERIAL_REQUIREMENT\.",rb"\g<1>.LEAST_MATERIAL_REQUIREMENT.",raw,count=1)
    assert n==1
    mut=inventory(changed)
    assert mut["found_records"]["geometric_tolerance"]==orig["found_records"]["geometric_tolerance"]
    assert mut["found_records"]["maximum_material"]==3
    assert orig["named_geometric_tolerances"]["Position.21"][0]["max_material"] and not mut["named_geometric_tolerances"]["Position.21"][0]["max_material"]
    # Слова в кавычках и комментариях не считаются записями PMI.
    injection=b"/* #111=POSITION_TOLERANCE('fake'); */\n"
    assert inventory(raw.replace(b"DATA;",b"DATA;\n"+injection,1))["found_records"]==orig["found_records"]
    result={"cad":".".join(FreeCAD.Version()[:3]),"source_sha256":orig["sha256"],
       "reference_ftc_ap242":orig["found_records"],"official_ftc_ap203":empty["found_records"],
       "official_stc_ap242":simple["found_records"],"geometry_only_export":out["found_records"],
       "shape_bboxes_mm":{"source":dims(ref),"native_export":dims(dst),"ap203":dims(ap),"stc":dims(stc)},
       "source_and_export_face_counts":[len(ref.Faces),len(dst.Faces)],
       "boolean_difference_each_way_mm3":d,
       "removed_maximum_material_keeps_geometric_tolerance_total":True,
       "same_name_with_different_modifiers":same_name,
       "numerical_zero_is_not_pmi_equivalence":True,"release_allowed":False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
