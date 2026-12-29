"""Проверенный маршрут STEP → геометрия → один PDF А3 и протокол."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from flange_sheet import drawing,check

def generate(step,req,output,lib,cad_python,*,live_terminal=False):
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Нужна новая папка результата в существующей папке.")
    cmd=[cad_python,str(Path(__file__).with_name("flange_geometry.py")),str(step),str(req),"--freecad-lib",str(lib)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    if p.returncode:raise ValueError(p.stderr.strip() or "CAD не подтвердил геометрию.")
    g=json.loads(p.stdout)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"checked";stage.mkdir()
        pdf=stage/"drawing.pdf"
        out=check(pdf,g,drawing(pdf,g,live_terminal=live_terminal),live_terminal=live_terminal)
        for filename,res in (("geometry.json",g),("acceptance.json",out)):
            (stage/filename).write_text(json.dumps(res,ensure_ascii=False,indent=2)+"\n")
        stage.rename(output)
    return out

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True);cli.add_argument("--cad-python",default="/usr/bin/python3")
    cli.add_argument("--live-terminal",action="store_true");p=cli.parse_args()
    try:out=generate(p.step,p.requirements,p.output,p.freecad_lib,p.cad_python,live_terminal=p.live_terminal)
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:cli.exit(2,f"Чертёж не выдан: {exc}\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
