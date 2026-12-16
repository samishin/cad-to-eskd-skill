"""Регрессия положений двух вхождений общего подузла после AP214."""
from math import isclose, pi
from pathlib import Path
from tempfile import TemporaryDirectory
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

def document():
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    return doc, XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

def pose(angle, x):
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(), gp_Dir(0, 0, 1)), angle)
    tr.SetTranslationPart(gp_Vec(x, 0, 0))
    return TopLoc_Location(tr)

def children(tool, parent):
    labels = TDF_LabelSequence()
    assert tool.GetComponents_s(parent, labels)
    return [labels.Value(i) for i in range(1, labels.Length() + 1)]

def definition(tool, instance):
    out = TDF_Label()
    assert tool.GetReferredShape_s(instance, out)
    return out

def write(path, flipped):
    doc, tool = document()
    root, sub = tool.NewShape(), tool.NewShape()
    box = BRepPrimAPI_MakeBox(gp_Pnt(-6, -6, 0), 12, 12, 8).Shape()
    tool_cut = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(3, 0, 5), gp_Dir(0, 0, 1)), 1, 4).Shape()
    cut = BRepAlgoAPI_Cut(box, tool_cut)
    assert cut.IsDone()
    part = tool.AddShape(cut.Shape(), False)
    tool.AddComponent(sub, part, pose(pi if flipped else 0, 4))
    tool.AddComponent(root, sub, pose(pi / 2, -40))
    tool.AddComponent(root, sub, pose(-pi / 2, 40))
    tool.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    assert Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    assert writer.Transfer(doc, STEPControl_AsIs)
    assert writer.Write(str(path)) == IFSelect_RetDone

def explore(shape, kind):
    it = TopExp_Explorer(shape, kind)
    while it.More():
        yield it.Current()
        it.Next()

def bore(solid):
    assert BRepCheck_Analyzer(solid).IsValid()
    assert len(list(explore(solid, TopAbs_SOLID))) == 1
    walls = []
    for face in explore(solid, TopAbs_FACE):
        surf = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if surf.GetType() == GeomAbs_Cylinder:
            cylinder = surf.Cylinder()
            assert isclose(cylinder.Radius(), 1, abs_tol=1e-8)
            assert isclose(abs(cylinder.Axis().Direction().Z()), 1, abs_tol=1e-8)
            z0 = surf.Value(surf.FirstUParameter(), surf.FirstVParameter()).Z()
            z1 = surf.Value(surf.FirstUParameter(), surf.LastVParameter()).Z()
            assert all(isclose(a, b, abs_tol=1e-8) for a,b in zip(sorted((z0,z1)), (5,8)))
            p = cylinder.Location()
            walls.append(tuple(round(v, 8) for v in (p.X(), p.Y(), max(z0,z1))))
    assert len(walls) == 1
    return walls[0]

def read(path):
    doc, tool = document()
    reader = STEPCAFControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.Transfer(doc)
    labels = TDF_LabelSequence()
    tool.GetFreeShapes(labels)
    assert labels.Length() == 1
    root = labels.Value(1)
    root_shape = tool.GetShape_s(root)
    assert root_shape.Location().IsIdentity()
    outer = children(tool, root)
    assert len(outer) == 2
    assert definition(tool, outer[0]).IsEqual(definition(tool, outer[1]))
    correct, via_def, wrong_order, double, compound = {}, {}, {}, {}, {}
    for parent in outer:
        sub_location = tool.GetLocation_s(parent)
        role = {-40: "A", 40: "B"}[round(sub_location.Transformation().TranslationPart().X())]
        assert role not in correct
        leaves = children(tool, definition(tool, parent))
        assert len(leaves) == 1
        leaf = leaves[0]
        part_location = tool.GetLocation_s(leaf)
        part_local = tool.GetShape_s(leaf)
        part_definition = tool.GetShape_s(definition(tool, leaf))
        correct[role] = bore(part_local.Moved(sub_location))
        via_def[role] = bore(part_definition.Moved(sub_location.Multiplied(part_location)))
        wrong_order[role] = bore(part_definition.Moved(part_location.Multiplied(sub_location)))
        double[role] = bore(part_local.Moved(sub_location.Multiplied(part_location)))
    for solid in explore(root_shape, TopAbs_SOLID):
        p = bore(solid)
        role = "A" if p[0] < 0 else "B"
        assert role not in compound
        compound[role] = p
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(root_shape, box, False, False)
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(root_shape, props)
    return correct, via_def, wrong_order, double, compound, box.Get(), props.Mass(), props.CentreOfMass().Coord()

with TemporaryDirectory() as tmp:
    real = Path(tmp) / "expected.step"
    bad = Path(tmp) / "flipped.step"
    write(real, False)
    write(bad, True)
    a, b = read(real), read(bad)
    gold = {"A": (-40, 7, 8), "B": (40, -7, 8)}
    flipped = {"A": (-40, 1, 8), "B": (40, -1, 8)}
    for measured, expected in ((a, gold), (b, flipped)):
        assert measured[0] == measured[1] == measured[4] == expected
        assert all(isclose(v, w, abs_tol=1e-8) for v, w in
                   zip(measured[5], (-46, -10, 0, 46, 10, 8)))
        assert isclose(measured[6], 2 * (12 * 12 * 8 - 3 * pi), abs_tol=1e-8)
        z_center = (12 * 12 * 8 * 4 - 3 * pi * 6.5) / (12 * 12 * 8 - 3 * pi)
        assert all(isclose(v, w, abs_tol=1e-8) for v, w in
                   zip(measured[7], (0, 0, z_center)))
    assert a[2] == {"A": (-36, 3, 8), "B": (44, -3, 8)}
    assert a[3] == {"A": (-40, 11, 8), "B": (40, -11, 8)}
    assert all(probe != gold for probe in (a[2], a[3], b[0]))
print("PASS: AP214 сохраняет два пути; проверки признака ловят три подмены положения.")
