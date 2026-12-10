"""Локальный запуск проверяемого однолистового чертежа корпуса редуктора."""
import argparse
import json
from pathlib import Path
import runpy
import sys

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",type=Path)
    parser.add_argument("requirements",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--freecad-lib",type=Path,required=True)
    parser.add_argument("--for-production",action="store_true",help="запрос на выдачу производственного комплекта")
    parser.add_argument("--production-scope",choices=("finished_part","machining_from_approved_blank","casting_and_machining"),
                        default="finished_part",help="состав запрашиваемой производственной выдачи")
    arg=parser.parse_args()
    if arg.for_production:
        review=runpy.run_path(str(Path(__file__).with_name("release_guard.py")))["evaluate"](scope=arg.production_scope)
        parser.exit(3,"Выпуск заблокирован. Файлы для производства не созданы.\n"+
                    json.dumps(review,ensure_ascii=False,indent=2)+"\n")
    sys.path.insert(0,str(arg.freecad_lib.resolve()))
    try:
        import FreeCAD
        import FreeCADGui
        for mod in (Path(FreeCAD.getResourceDir())/"Mod").iterdir():
            if mod.is_dir():sys.path.append(str(mod))
        FreeCADGui.showMainWindow()
        module=Path(__file__).with_name("gearbox.py")
        m=json.loads(arg.requirements.read_text(encoding="utf-8"))
        runpy.run_path(str(module))["build"](arg.step.resolve(),m,arg.out.absolute())
    except (ImportError,OSError,RuntimeError,ValueError,TypeError,KeyError) as err:
        parser.exit(2,f"Чертёж не выдан: {err}\n")
    print(f"Проверенный учебный черновик: {arg.out}")

if __name__=="__main__":
    main()
