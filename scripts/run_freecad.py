"""Запуск через системный Python с совместимыми локальными модулями FreeCAD."""
import argparse
import json
from pathlib import Path
import runpy
import sys

parser = argparse.ArgumentParser(description="СПУРВ: черновик из STEP одной детали")
parser.add_argument("step", type=Path)
parser.add_argument("destination", type=Path)
parser.add_argument("--freecad-lib", type=Path, required=True)
parser.add_argument("--section-y", type=float, help="явно заданная плоскость Y в мм")
profiles = parser.add_mutually_exclusive_group()
profiles.add_argument("--prismatic", action="store_true", help="координатные размеры корпуса с прямоугольным наружным контуром")
profiles.add_argument("--housing", action="store_true", help="корпус с ортогональными цилиндрическими каналами")
profiles.add_argument("--shaft", action="store_true", help="ступенчатый вал вдоль X с торцевыми фасками 45°")
profiles.add_argument("--bushing", action="store_true", help="привязанные размеры простой втулки")
parser.add_argument("--pmi-reference", type=Path, help="явно согласованный исходный STEP с PMI той же ревизии")
parser.add_argument("--requirements", type=Path, help="JSON с подтверждёнными полями")
parser.add_argument("--pair-manifest", type=Path, help="явно согласованный паспорт пары STEP/чертёж")
parser.add_argument("--reference-drawing", type=Path, help="контрольный чертёж, соответствующий паспорту пары")
args = parser.parse_args()
if bool(args.pair_manifest) != bool(args.reference_drawing):
    parser.error("--pair-manifest и --reference-drawing задаются вместе")
if args.pair_manifest:
    from export_state import read_pair
    try:
        read_pair(args.pair_manifest, args.step, args.reference_drawing)
    except (ValueError, OSError) as exc:
        parser.exit(3, f"Чертёж не создан: {exc}\n")
if args.pmi_reference:
    from step_pmi_intake import compare, read
    try:
        report = compare(read(args.step), read(args.pmi_reference))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"STEP/PMI не проверены: {exc}\n")
    if report["known_loss"]:
        parser.exit(3, f"Чертёж не создан: обнаружено расхождение PMI.\n{json.dumps(report,ensure_ascii=False,indent=2)}\n")
library = args.freecad_lib.resolve()
if not library.is_dir():
    parser.error("Папка модулей FreeCAD не найдена")
sys.path.insert(0, str(library))
try:
    import FreeCAD
    import FreeCADGui
except ImportError as exc:
    parser.exit(2, f"Нужен Python, совместимый с установленными модулями FreeCAD: {exc}\n")

for module_dir in (Path(FreeCAD.getResourceDir()) / "Mod").glob("*"):
    if module_dir.is_dir():
        sys.path.append(str(module_dir))
try:
    FreeCADGui.showMainWindow()
    declared = json.loads(args.requirements.read_text(encoding="utf-8")) if args.requirements else None
    make_draft = runpy.run_path(str(Path(__file__).with_name("step_draft.FCMacro")))["make_draft"]
    make_draft(args.step.resolve(), args.destination.absolute(), args.section_y, args.bushing, declared, args.prismatic, args.shaft, args.housing, args.housing)
except (OSError, RuntimeError, ValueError) as exc:
    parser.exit(2, f"Черновик не создан: {exc}\n")
print(f"Черновик создан: {args.destination}")
