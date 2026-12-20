"""Проверки на заново прочитанных PDF и STEP: учебные номинал и H7 заданы извне."""
from decimal import Decimal
from pathlib import Path
import sys
import subprocess
import json
from tempfile import TemporaryDirectory

scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
from nominal_fit_audit import audit
from academic_audit import Gray, local_words, pdf_words, to_words
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TColStd import TColStd_SequenceOfAsciiString
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

with TemporaryDirectory() as work:
    root = Path(work)
    preset = {"nominal_mm": "4.7625", "fit": "H7", "edition": "ГОСТ 2.307-2011"}
    pdf = root / "probe.pdf"
    box = (9, 15, 70, 27)

    def verify(text, *, mask=None, before=False, gray=0, **changes):
        c = Canvas(str(pdf), pagesize=(100*mm, 50*mm))
        c.setFont("Helvetica", 10)
        def cover():
            if mask:
                c.saveState()
                c.setFillGray(1)
                c.rect(*(v * mm for v in mask), stroke=0, fill=1)
                c.restoreState()
        if before:
            cover()
        c.setFillGray(gray)
        c.drawString(10*mm, 28*mm, text)
        c.setFillGray(0)
        if not before:
            cover()
        c.drawString(10*mm, 9*mm, "Ø4,7625 H7 (+0,012)")  # Исправная надпись вне зоны не маскирует дефект.
        c.save()
        return audit(pdf, box, **(preset | changes))

    for callout in ("Ø4,7625 H7 (+0,012)", "Ø4,76250 H7 (+0,0120)"):
        assert verify(callout)["result"] == "pass"
    moved = verify("Ø4,76 H7 (+0,012)")
    assert moved["reason"] == "FIT_LIMITS_SHIFTED"
    accurate, rounded = [[Decimal(v) for v in moved[k]]
                         for k in ("approved_limits_mm", "field_limits_mm")]
    assert accurate == [Decimal("4.7625"), Decimal("4.7745")]
    assert rounded == [Decimal("4.7600"), Decimal("4.7720")]
    for value, expected in (("4.7615", (False, True)), ("4.7735", (True, False))):
        assert tuple(a <= Decimal(value) <= b for a,b in (accurate, rounded)) == expected
    assert verify("Ø4,7625 H7")["reason"] == "FIT_NUMERIC_REQUIRED_6_4_A"
    assert verify("Ø4,7625 H7 (+0,0025/+0,0145)")["reason"] == "FIT_NUMERIC_CONTRADICTS_FIELD"
    assert verify("Ø4,7625 H7 (+0,012)", nominal_mm=None)["reason"] == "FIT_NOT_APPROVED"
    assert verify("Ø4,7625 H7 (+0,012)", edition="ГОСТ Р 2.307-2026")["reason"] == "FIT_PROFILE_UNSUPPORTED"
    assert verify("Ø4,76 H7 (+0,012)", nominal_mm="4.76")["result"] == "pass"
    cli = subprocess.run([sys.executable, str(scripts / "nominal_fit_audit.py"), str(pdf),
                          "--box", "9", "15", "70", "27", "--nominal", "4.7625",
                          "--fit", "H7", "--edition", "ГОСТ 2.307-2011"],
                         capture_output=True, text=True, timeout=15)
    assert cli.returncode == 3 and json.loads(cli.stdout) == moved, cli

    # При выходе за интервал проверенной строки не переносить +0,012 в отчёт.
    for value in ("6,001", "0", "3,000", "10,001"):
        for explicit in ("", " (+0,012)", " (+0,015)"):
            crossed = verify(f"Ø{value} H7{explicit}", nominal_mm="4.7600")
            assert crossed == {
                "result": "fail",
                "reason": "FIT_LIMITS_SHIFTED",
                "approved_limits_mm": ["4.7600", "4.7720"],
                "field_limits_mm": None,
                "printed_nominal_mm": value.replace(",", "."),
                "field_limits_reason": "FIT_PRINTED_NOMINAL_OUTSIDE_VERIFIED_INTERVAL",
            }, crossed
    assert verify("Ø6,001 H7 (+0,015)", nominal_mm="6.001")["reason"] == "FIT_PROFILE_UNSUPPORTED"
    for value, limits in (("3,001", ["3.001", "3.013"]), ("6,000", ["6.000", "6.012"])):
        edge = verify(f"Ø{value} H7 (+0,012)", nominal_mm="4.7600")
        assert edge["reason"] == "FIT_LIMITS_SHIFTED" and edge["field_limits_mm"] == limits, edge

    crossed = verify("Ø6,001 H7 (+0,015)", nominal_mm="4.7600")
    cli = subprocess.run([sys.executable, str(scripts / "nominal_fit_audit.py"), str(pdf),
                          "--box", "9", "15", "70", "27", "--nominal", "4.7600",
                          "--fit", "H7", "--edition", "ГОСТ 2.307-2011"],
                         capture_output=True, text=True, timeout=15)
    assert cli.returncode == 3 and json.loads(cli.stdout) == crossed, cli

    label = "Ø4,7625 H7 (+0,012)"
    entire = (9, 23, 61, 12)
    start = 10 + stringWidth("Ø4,7625 H7 (", "Helvetica", 10) / mm
    last_digit = 10 + stringWidth("Ø4,7625 H7 (+0,01", "Helvetica", 10) / mm
    number = (start, 23, 20, 12)
    digit = (last_digit, 23, stringWidth("2", "Helvetica", 10) / mm, 12)
    png = root / "zone.png"
    for mask in (entire, number, digit):
        result = verify(label, mask=mask, preview=png if mask == entire else None)
        assert result["result"] == "unconfirmed" and result["reason"] == "FIT_VISUAL_LATE_PAINT", result
        assert local_words(to_words(pdf_words(pdf)[0]), box) == label
        assert (Gray(pdf).ratio(box) == 0) == (mask == entire)
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert verify(label, mask=entire, before=True)["result"] == "pass"
    assert verify(label, mask=(9, 6, 61, 8))["result"] == "pass"
    assert verify(label, gray=1)["reason"] == "FIT_VISUAL_INK_MISSING"
    assert Gray(pdf).ratio(box) == 0

    hole_axis = gp_Ax2(gp_Pnt(5, 5, 0), gp_Dir(0, 0, 1))
    hole = BRepPrimAPI_MakeCylinder(hole_axis, 4.7625/2, 8).Shape()
    part = BRepAlgoAPI_Cut(BRepPrimAPI_MakeBox(10, 10, 8).Shape(), hole).Shape()
    # Для этого режима писатель сохраняет числа B-rep; готовим числа в единицах файла.
    writer = STEPControl_Writer()
    old = Interface_Static.CVal_s("write.step.unit")
    try:
        for unit, name in (("MM", "millimetre"), ("INCH", "inch")):
            writer = STEPControl_Writer()
            assert Interface_Static.SetCVal_s("write.step.unit", unit)
            p = str(root / (unit + ".step"))
            export_shape = part
            if unit == "INCH":
                transform = gp_Trsf()
                transform.SetScale(gp_Pnt(0, 0, 0), 1 / 25.4)
                export_shape = BRepBuilderAPI_Transform(part, transform, True).Shape()
            assert writer.Transfer(export_shape, STEPControl_AsIs) == IFSelect_RetDone
            assert writer.Write(p) == IFSelect_RetDone
            reader = STEPControl_Reader()
            assert reader.ReadFile(p) == IFSelect_RetDone
            length, angle, solid_angle = (TColStd_SequenceOfAsciiString() for _ in range(3))
            reader.FileUnits(length, angle, solid_angle)
            assert length.Length() == 1 and length.Value(1).ToCString().lower() == name
            reader.SetSystemLengthUnit(1.0)
            assert reader.TransferRoots() == 1
            it = TopExp_Explorer(reader.OneShape(), TopAbs_FACE)
            sizes = []
            while it.More():
                surf = BRepAdaptor_Surface(TopoDS.Face_s(it.Current()))
                if surf.GetType() == GeomAbs_Cylinder:
                    sizes.append(2*surf.Cylinder().Radius())
                it.Next()
            assert len(sizes) == 1 and abs(sizes[0]-4.7625) < 1e-8, (unit, sizes)
    finally:
        Interface_Static.SetCVal_s("write.step.unit", old)

print("PASS: H7, эквивалентная запись, три разных отказа, два решения приёмки, маски до/после текста, STEP MM/INCH.")
