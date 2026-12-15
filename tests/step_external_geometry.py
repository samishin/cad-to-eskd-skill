"""Подлинный многофайловый AP214: XCAF-дерево и перенесённые тела отдельно."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys
from OCP.STEPCAFControl import STEPCAFControl_Writer,STEPCAFControl_Reader
from OCP.STEPControl import STEPControl_AsIs
from OCP.Interface import Interface_Static
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ShapeTool
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_LabelSequence
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf,gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from step_bom_gate import compare,external_markers,semantics

def document():
    d=TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    return d,XCAFDoc_DocumentTool.ShapeTool_s(d.Main())

def write(path):
    d,s=document()
    root=s.NewShape()
    base=s.AddShape(BRepPrimAPI_MakeBox(60,40,4).Shape(),False)
    bush=s.AddShape(BRepPrimAPI_MakeCylinder(4,8).Shape(),False)
    for label,name in [(root,"ASSEMBLY"),(base,"BASE"),(bush,"BUSH-02")]:
        TDataStd_Name.Set_s(label,TCollection_ExtendedString(name))
    for label,offset in ((base,0),(bush,15),(bush,45)):
        tr=gp_Trsf();tr.SetTranslation(gp_Vec(offset,10 if offset else 0,4 if offset else 0))
        s.AddComponent(root,label,TopLoc_Location(tr))
    s.UpdateAssemblies()
    writer=STEPCAFControl_Writer()
    assert Interface_Static.SetCVal_s("write.step.schema","AP214IS")
    assert writer.Transfer(d,STEPControl_AsIs,"external-")
    assert writer.Write(str(path))==IFSelect_RetDone

def read(path):
    reader=STEPCAFControl_Reader()
    root_read=reader.ReadFile(str(path))
    d,s=document()
    trans=reader.Transfer(d)
    top=TDF_LabelSequence();s.GetFreeShapes(top)
    assert root_read==IFSelect_RetDone and trans and top.Length()==1
    placed={}
    for n in range(1,top.Length()+1):
        parent=top.Value(n)
        children=TDF_LabelSequence();s.GetComponents_s(parent,children)
        for i in range(1,children.Length()+1):
            c=children.Value(i)
            shape=s.GetShape_s(c)
            x=round(s.GetLocation_s(c).Transformation().TranslationPart().X())
            assert x not in placed
            placed[x]=not shape.IsNull() and TopExp_Explorer(shape,TopAbs_SOLID).More()
    return placed

assert external_markers("/* #20=DOCUMENT_FILE( */ #30=PRODUCT('fake #6=EXTERNAL_SOURCE(');")==[]
with TemporaryDirectory() as work:
    place=Path(work)
    full=place/"full";full.mkdir()
    original=full/"head.step"
    write(original)
    logical_bom={"BASE":1,"BUSH-02":2}
    assert sorted(p.name for p in full.iterdir())==["external-BASE.stp","external-BUSH-02.stp","head.step"]
    missing=place/"missing";shutil.copytree(full,missing)
    (missing/"external-BUSH-02.stp").unlink()
    second=missing/"head.step"
    assert original.read_bytes()==second.read_bytes()
    for path in (original,second):
        txt=path.read_text(encoding="latin-1")
        assert semantics(txt,"ASSEMBLY")==logical_bom
        assert all(r["status"]=="match" for r in compare(semantics(txt,"ASSEMBLY"),logical_bom))
        assert external_markers(txt)==[
            "APPLIED_EXTERNAL_IDENTIFICATION_ASSIGNMENT","DOCUMENT_FILE","EXTERNAL_SOURCE"]
    assert read(original)=={0:True,15:True,45:True}
    assert read(second)=={0:True,15:False,45:False}

    from openpyxl import Workbook
    wb=Workbook()
    ws=wb.active;ws.title="BOM"
    ws.append(["#","Product","Model No.","Material","Manufacturing","Quantitity"])
    ws.append([1,"Основание","BASE",None,None,1])
    ws.append([2,"Втулка","BUSH-02",None,None,2])
    bom=place/"bom.xlsx";wb.save(bom);wb.close()
    out=[json.loads(subprocess.check_output([sys.executable,
         str(Path(__file__).resolve().parents[1]/"scripts/step_bom_gate.py"),
         str(path),str(bom),"--root","ASSEMBLY","--sheet","BOM"])) for path in (original,second)]
    assert out[0]==out[1]
    result=out[0]
    assert result["reconciled"] is True and result["release_allowed"] is False
    assert result["geometry_completeness"]=="not_verified"
    assert result["comparison_scope"]=="logical_occurrences_only"
    assert len(result["possible_external_resource_markers"])==3
print("PASS: тот же AP214 и состав 3/3; геометрия XCAF 3/3 против 1/3.")
