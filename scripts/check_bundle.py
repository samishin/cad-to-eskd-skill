"""Приёмка переданного учебного комплекта без CAD, GUI и доступа к сети."""
from datetime import date
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
import zipfile

from academic_audit import check
from rib_sheet_audit import audit as grade_rib
from assembly_audit import audit as grade_assembly
from dimension_closure import verify as close_dimensions
from manufacturing_readiness import review as grade_manufacturing
from fit_band_audit import audit as grade_fit
from blind_thread_audit import audit as grade_blind

ROOT=Path(__file__).resolve().parents[1]
FILES={
    "step":"examples/gearbox-casting.step",
    "requirements":"examples/gearbox-casting.json",
    "criteria":"examples/gearbox-acceptance.json",
    "cad":"examples/gearbox-output/drawing.FCStd",
    "pdf":"examples/gearbox-output/drawing.pdf",
    "generation":"examples/gearbox-output/report.json",
    "acceptance":"examples/gearbox-output/acceptance.json",
    "rib_step":"examples/rib-bracket.step",
    "rib_requirements":"examples/rib-bracket.json",
    "rib_geometry":"examples/rib-output/geometry.json",
    "rib_pdf":"examples/rib-output/drawing.pdf",
    "rib_acceptance":"examples/rib-output/acceptance.json",
    "assembly_step":"examples/roller-assembly.step",
    "assembly_requirements":"examples/roller-assembly.json",
    "assembly_geometry":"examples/assembly-output/geometry.json",
    "assembly_pdf":"examples/assembly-output/assembly.pdf",
    "specification_pdf":"examples/assembly-output/specification.pdf",
    "specification_csv":"examples/assembly-output/specification.csv",
    "assembly_acceptance":"examples/assembly-output/acceptance.json",
    "rib_dimensions":"examples/rib-output/dimension-basis.json",
    "rib_rebuild_step":"examples/rib-output/rebuilt.step",
    "rib_rebuild":"examples/rib-output/rebuild-comparison.json",
    "rib_evidence":"examples/rib-manufacturing-evidence.json",
    "rib_production_review":"examples/rib-output/manufacturing-review.json",
    "fit_step":"examples/fit-shaft.step",
    "fit_requirements":"examples/fit-shaft.json",
    "fit_geometry":"examples/fit-bands-output/geometry.json",
    "fit_drawing":"examples/fit-bands-output/drawing.pdf",
    "fit_audit":"examples/fit-bands-output/acceptance.json",
    "blind_step":"examples/blind-thread-twins.step",
    "blind_requirements":"examples/blind-thread-twins.json",
    "blind_geometry":"examples/blind-thread-output/geometry.json",
    "blind_drawing":"examples/blind-thread-output/drawing.pdf",
    "blind_audit":"examples/blind-thread-output/acceptance.json",
}
RECORD="examples/gearbox-bundle.json"

def file_at(root,relative):
    p=root/relative
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Нет обычного файла комплекта: {relative}.")
    return p

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def close_data(root,as_of,extended=False):
    for tool in ("pdftotext","pdftoppm","pdftocairo"):
        if shutil.which(tool) is None:
            raise OSError(f"Не найден {tool}; для проверки нужен Poppler.")
    record=read(file_at(root,RECORD))
    if (record.get("schema")!=1 or record.get("kind")!="training_housing" or
        record.get("profile")!="gearbox-stepped-cut-a2" or set(record.get("sha256",{}))!=set(FILES)):
        raise ValueError("Неизвестный состав учебного комплекта.")
    paths={k:file_at(root,p) for k,p in FILES.items()}
    for key,p in paths.items():
        if digest(p)!=record["sha256"][key]:
            raise ValueError(f"Файл изменён или подменён: {FILES[key]}.")
    generator=read(paths["generation"])
    archived=read(paths["acceptance"])
    if (generator["source_sha256"]!=digest(paths["step"]) or
        generator["output_sha256"]!={"drawing.FCStd":digest(paths["cad"]),"drawing.pdf":digest(paths["pdf"])}
        or generator["status"]!="draft_not_for_manufacturing" or generator["release"]["allowed"] is not False):
        raise ValueError("Протокол генерации не соответствует данному комплекту черновика.")
    with zipfile.ZipFile(paths["cad"]) as container:
        if container.testzip():
            raise ValueError("Повреждён контейнер FCStd.")
        native=ET.fromstring(container.read("Document.xml"))
    types=[obj.get("type") for obj in native.findall("./Objects/Object")]
    if types.count("TechDraw::DrawPage")!=1 or types.count("TechDraw::DrawComplexSection")!=1:
        raise ValueError("FCStd не содержит одного листа с нативным ступенчатым разрезом.")
    grading=check(paths["step"],paths["requirements"],paths["pdf"],read(paths["criteria"]),as_of)
    if grading.get("verdict")!="academic_subset_pass" or grading.get("production_allowed") is not False:
        issues=[f"{c['id']}={c['status']}" for c in grading["checks"] if c["status"]!="pass"]
        raise ValueError("Независимая приёмка не пройдена: "+", ".join(issues))
    if (archived.get("as_of")!=record["fixture_as_of"] or
        archived.get("pdf_sha256")!=grading["pdf_sha256"] or
        archived.get("verdict")!=grading["verdict"] or
        archived.get("production_allowed") is not False):
        raise ValueError("Архивная приёмка не соответствует переданному PDF.")
    with tempfile.TemporaryDirectory(prefix="spurv-proof-") as work:
        for scope in ("finished_part","machining_from_approved_blank","casting_and_machining"):
            output=Path(work)/scope
            p=subprocess.run([sys.executable,str(root/"scripts/run_gearbox.py"),str(paths["step"]),
                str(paths["requirements"]),str(output),"--freecad-lib",work,
                "--for-production","--production-scope",scope],capture_output=True,encoding="utf-8",timeout=10)
            if p.returncode!=3 or "Выпуск заблокирован" not in p.stderr or output.exists():
                raise RuntimeError(f"Не сработал отказ в производственной выдаче: {scope}.")
    rib=grade_rib(paths["rib_pdf"])
    if (rib.get("verdict")!="reference_pass" or rib.get("release_allowed") is not False
        or rib!=read(paths["rib_acceptance"])
        or read(paths["rib_geometry"])["source_sha256"]!=digest(paths["rib_step"])
        or read(paths["rib_requirements"])["sha256"]!=digest(paths["rib_step"])):
        raise ValueError("Разрез ребра: STEP, эталон PDF и результат проверки не согласованы.")
    assembly_geometry=read(paths["assembly_geometry"])
    assembly=grade_assembly(paths["assembly_pdf"],paths["specification_pdf"],
                           paths["specification_csv"],assembly_geometry)
    if (assembly.get("verdict")!="reference_pass" or assembly.get("release_allowed") is not False
        or assembly!=read(paths["assembly_acceptance"])
        or assembly_geometry["source_sha256"]!=digest(paths["assembly_step"])
        or assembly_geometry["requirements_sha256"]!=digest(paths["assembly_requirements"])):
        raise ValueError("Сборка: STEP, чертёж и спецификация не согласованы.")
    dimensions=close_dimensions(paths["rib_pdf"])
    rebuild=read(paths["rib_rebuild"])
    production=grade_manufacturing(dimensions,read(paths["rib_evidence"]))
    if (dimensions!=read(paths["rib_dimensions"]) or
        rebuild["pdf_sha256"]!=dimensions["pdf_sha256"] or rebuild["reference_sha256"]!=digest(paths["rib_step"]) or
        rebuild["rebuilt_sha256"]!=digest(paths["rib_rebuild_step"]) or rebuild["different_volume_mm3"]!=0 or
        rebuild["release_allowed"] is not False or production!=read(paths["rib_production_review"]) or
        production["release_allowed"] is not False):
        raise ValueError("Размерный базис, реконструкция и протокол полноты расходятся.")
    fit_geometry=read(paths["fit_geometry"])
    fit=grade_fit(paths["fit_drawing"],fit_geometry)
    if (fit["verdict"]!="reference_pass" or fit["release_allowed"] is not False or
        fit!=read(paths["fit_audit"]) or fit_geometry["source_sha256"]!=digest(paths["fit_step"]) or
        fit_geometry["requirements_sha256"]!=digest(paths["fit_requirements"])):
        raise ValueError("Разные посадки на одном цилиндре не подтверждены.")
    blind_geometry=read(paths["blind_geometry"])
    blind=grade_blind(paths["blind_drawing"],blind_geometry)
    if (blind["verdict"]!="reference_pass" or blind["release_allowed"] is not False or
        blind!=read(paths["blind_audit"]) or blind_geometry["step_sha256"]!=digest(paths["blind_step"]) or
        blind_geometry["requirements_sha256"]!=digest(paths["blind_requirements"])):
        raise ValueError("Разрез и длины глухих отверстий не подтверждены.")
    if extended:
        for path in ("academic_audit.py","rib_sheet_mutations.py","assembly_pdf.py","dimension_closure.py","fit_bands.py","blind_thread_pdf.py"):
            run=subprocess.run([sys.executable,str(root/"tests"/path)],
                               capture_output=True,encoding="utf-8",timeout=90)
            if run.returncode:
                raise RuntimeError("Негативные тесты не пройдены: "+run.stderr.strip())
    return {"package_integrity":"pass","files_checked":len(paths),
            "native_container":"one_sheet_and_one_complex_section",
            "pdf_groups_passed":len(grading["checks"]),"rib_pdf_checks_passed":len(rib["checks"]),
            "assembly_checks_passed":len(assembly["checks"]),"independent_rib_nominals":dimensions["independent_nominals"],
            "fit_band_checks_passed":len(fit["checks"]),"blind_thread_checks_passed":len(blind["checks"]),"negative_tests_ran":extended,
            "release_guard_scopes":3,"production_allowed":False,"as_of":as_of,
            "not_verified":["Подлинность издателя: контрольные суммы не электронная подпись.",
                            "Кросс-платформенное перестроение FCStd; проверена структура сохранённого файла.",
                            "Полнота рабочей конструкторской документации."]}

def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--as-of",help="дата проверки; по умолчанию из учебного комплекта")
    cli.add_argument("--negative",action="store_true",help="дополнительно испортить копии PDF и проверить отказ (PyMuPDF)")
    args=cli.parse_args(argv)
    try:
        frozen=read(file_at(ROOT,RECORD))["fixture_as_of"]
        when=date.fromisoformat(args.as_of or frozen).isoformat()
        result=close_data(ROOT,when,args.negative)
    except (ValueError,TypeError,KeyError,RuntimeError,OSError,ET.ParseError,zipfile.BadZipFile,subprocess.SubprocessError) as e:
        cli.exit(2,f"Проверка комплекта не пройдена: {e}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0
if __name__=="__main__":
    raise SystemExit(main())
