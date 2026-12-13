"""Проверка двух STEP учебного СБ: не восстанавливает историю по телу."""

import argparse
import contextlib
import json
from pathlib import Path
import sys

from reworked_assembly import check, STATIONS, Z_CENTER


def model(pilots):
    from FreeCAD import Vector as V
    import Part

    body = Part.makeBox(150, 80, 12, V(0, -40, 0))
    for start, end in STATIONS:
        body = body.fuse(Part.makeBox(end - start, 48, 59, V(start, -24, 11)))
    body = body.removeSplitter()
    for (start, end), (y, rad) in zip(STATIONS, pilots):
        tool = Part.makeCylinder(rad, end - start + 2, V(start - 1, y, Z_CENTER), V(1, 0, 0))
        body = body.cut(tool)
    return body


def nominal(p, early):
    """Проверить также форму, из которой построены проекции и штриховка."""
    import Part
    want = model(((-.36, 14.4), (.36, 14.4)) if early else ((0, 15), (0, 15)))
    got = Part.read(str(p))
    if want.cut(got).Volume + got.cut(want).Volume > 1e-6:
        raise ValueError("STEP отличается от паспортной учебной формы.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    parser.add_argument("requirements", type=Path)
    parser.add_argument("--freecad-lib", required=True)
    parser.add_argument("--create-training", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, args.freecad_lib)
    req = json.loads(args.requirements.read_text())
    before = args.step.with_name("blank.step")
    if args.create_training:
        if before.exists() or args.step.exists():
            parser.error("Нужны новые пути STEP.")
        model(((-.36, 14.4), (.36, 14.4))).exportStep(str(before))
        model(((0, 15), (0, 15))).exportStep(str(args.step))
        return
    sub = req["assembly"]
    contract = dict(sub, stages=tuple(sub["stages"]),
                    step_sha256=(req["blank_sha256"], req["step_sha256"]))
    docs = dict(drawing=(sub["drawing_designation"], "СБ", sub["revision"]),
                assembly_rows=((sub["blank_designation"], 1),),
                surfaces=(("left_bore", "основная", "Ø30 H7", 1.6),
                          ("right_bore", "основная", "Ø30 H7", 1.6)),
                unchanged_outline="тонкая", shared_axis_yz_mm=(0, 42),
                pilot_is_repeated_operation=False)
    with contextlib.redirect_stdout(sys.stderr):
        report = check(before, args.step, contract, docs)
        if report["status"] != "passed":
            parser.error(report["reason"])
        nominal(before, True)
        nominal(args.step, False)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
