"""Индивидуальный нативный экспорт FCStd: новый Qt-процесс, не PDF-подмена."""
import sys,json,time,os
from pathlib import Path
src,pdf,profile,lib=map(Path,sys.argv[1:])
sys.path.insert(0,str(lib))
import FreeCAD as App
import FreeCADGui as Gui
for p in (Path(App.getResourceDir())/'Mod').iterdir():
    if p.is_dir():sys.path.append(str(p))
Gui.showMainWindow()
import TechDrawGui
try:
    from PySide import QtCore
except ImportError:
    try:from PySide6 import QtCore
    except ImportError:from PySide2 import QtCore
locale=QtCore.QLocale(QtCore.QLocale.Russian,QtCore.QLocale.Russia)
locale.setNumberOptions(QtCore.QLocale.OmitGroupSeparator)
QtCore.QLocale.setDefault(locale)
os.write(1,b"SPURV_SHAFT_OPEN\n")
doc=App.openDocument(str(src));doc.recompute();p=doc.DraftPage;p.ViewObject.show()
deadline=time.monotonic()+8
while not doc.ShaftFront.getVisibleEdges():
    Gui.updateGui()
    if time.monotonic()>deadline:raise RuntimeError('Не восстановлен нативный вид.')
    time.sleep(.025)
for _ in range(20):Gui.updateGui();time.sleep(.025)
doc.recompute()
for dim in json.loads(profile.read_text(encoding="utf-8"))["native_dimensions"]:
    if abs(doc.getObject(dim["name"]).getRawValue()-dim["nominal"])>1e-5:
        raise RuntimeError("Нативная размерная привязка изменена после открытия FCStd.")
os.write(1,b"SPURV_SHAFT_EXPORT\n")
TechDrawGui.exportPageAsPdf(p,str(pdf))
os.write(1,b"SPURV_SHAFT_EXPORTED\n")
if not pdf.is_file() or pdf.stat().st_size<500:raise RuntimeError("Не получен PDF.")

# Qt teardown can hang after synchronous PDF generation. The short-lived
# worker has no unsaved user document: explicitly sync the file and exit.
with pdf.open("rb") as f:
    if f.read(5)!=b"%PDF-":raise RuntimeError("Не PDF.")
    os.fsync(f.fileno())
os.write(1,b"SPURV_SHAFT_PDF_DONE\n")
os._exit(0)
