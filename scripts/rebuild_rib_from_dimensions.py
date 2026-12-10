"""Восстанавливает номинальное тело только по числам, считанным с проверенного PDF."""
import argparse
import json
from pathlib import Path
import tempfile
from rib_sections_cad import elements, init, sha, EPS

def rebuild(proof,reference,lib,out):
    r=json.loads(proof.read_text(encoding="utf-8"))
    if (r.get("profile")!="reference_rib_dimension_basis" or r.get("independent_nominals")!=10
        or r.get("release_allowed") is not False):
        raise ValueError("Нужен подтверждённый базис размеров учебного профиля.")
    V,P=init(lib)
    # Эталонный STEP не читается до завершения восстановления из сведений чертежа.
    a,b=elements(P,V,r["dimensions_mm"])
    rebuilt=a.fuse(b).removeSplitter()
    if not rebuilt.isValid() or len(rebuilt.Solids)!=1:
        raise ValueError("Из размеров не получено одно корректное тело.")
    original=P.read(str(reference))
    if not original.isValid() or len(original.Solids)!=1:
        raise ValueError("Исходный эталонный STEP недействителен.")
    left,right=rebuilt.cut(original).Volume,original.cut(rebuilt).Volume
    if left+right>EPS:
        raise ValueError(f"Восстановленная форма не совпала с исходной: {left+right:.7g} мм³.")
    if out.exists() or out.is_symlink() or not out.parent.is_dir():
        raise ValueError("Нужна новая папка для проверенных файлов.")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp=Path(tmp);step=tmp/"rebuilt.step";report=tmp/"comparison.json"
        rebuilt.exportStep(str(step))
        report.write_text(json.dumps({"profile":r["profile"],"reference_sha256":sha(reference),
            "rebuilt_sha256":sha(step),"pdf_sha256":r["pdf_sha256"],"different_volume_mm3":round(left+right,8),
            "validated_nominals":10,"release_allowed":False},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        out.mkdir()
        for f in (step,report):f.replace(out/f.name)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("proof",type=Path);cli.add_argument("reference",type=Path);cli.add_argument("out",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    p=cli.parse_args()
    try:rebuild(p.proof,p.reference,p.freecad_lib,p.out)
    except (ValueError,OSError,RuntimeError,ImportError,TypeError,KeyError) as exc:
        cli.exit(3,"Сверка тела не пройдена: "+str(exc)+"\n")
    print("Тело по размерам PDF совпало с эталонным STEP; производственный выпуск не разрешён.")
