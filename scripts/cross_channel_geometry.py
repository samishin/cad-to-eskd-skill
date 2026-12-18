"""Учебный гидроблок: связность закрытых пустот внутри металла."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

PORTS = ("Г1", "Г2", "В1", "В2")
PLAN_Y = (8, 24)
PAIRS = [("Г1", "В1")]


def stock(Part):
    return Part.makeBox(40, 32, 20)


def model(Part, V, depths, bore_d=4):
    body = stock(Part)
    for y, depth in zip(PLAN_Y, depths):
        horizontal = Part.makeCylinder(bore_d / 2, 31, V(-1, y, 10), V(1, 0, 0))
        vertical = Part.makeCylinder(bore_d / 2, depth + 1, V(20, y, 21), V(0, 0, -1))
        body = body.cut(horizontal).cut(vertical)
    return body.removeSplitter()


def connectivity(Part, V, shape):
    # Не добавляем воздух вокруг устьев: иначе все каналы «соединит» окружение.
    void = stock(Part).cut(shape).removeSplitter()
    pockets = void.Solids
    if not pockets or any(not p.isValid() or p.Volume <= 0 for p in pockets):
        raise ValueError("HYDRO_VOID: не подтверждены пустоты внутри заготовки.")
    probes = [V(.5, y, 10) for y in PLAN_Y] + [V(20, y, 19.5) for y in PLAN_Y]
    owners = []
    for name, point in zip(PORTS, probes):
        matches = [i for i, p in enumerate(pockets) if p.isInside(point, 1e-7, False)]
        if len(matches) != 1:
            raise ValueError(f"HYDRO_MOUTH: {name} не принадлежит одной пустоте.")
        owners.append(matches[0])
    if len(set(owners)) != len(pockets):
        raise ValueError("HYDRO_VOID: обнаружена неадресованная пустота.")
    return [(x, y) for i, x in enumerate(PORTS) for j, y in enumerate(PORTS)
            if i < j and owners[i] == owners[j]], len(pockets)


def verify(Part, V, step, req):
    digest = sha256(step.read_bytes()).hexdigest()
    if digest != req.get("step_sha256") or req.get("designation") != "СПУРВ.0044":
        raise ValueError("HYDRO_PAIR: STEP и паспорт не связаны.")
    s = Part.read(str(step))
    if not s.isValid() or len(s.Solids) != 1:
        raise ValueError("HYDRO_SOLID: ожидалось одно валидное тело.")
    pairs, count = connectivity(Part, V, s)
    if pairs != PAIRS:
        raise ValueError(f"HYDRO_TOPOLOGY: наблюдалось {pairs}, ожидалось {PAIRS}.")
    expected = model(Part, V, (8.2, 7.8))
    # Проверка всей формы отдельно от разрешённых соединений.
    errors = [abs(s.cut(expected).Volume), abs(expected.cut(s).Volume)]
    if max(errors) > 1e-6 or abs(s.Volume - expected.Volume) > 1e-6:
        raise ValueError(f"HYDRO_BREP: геометрия не совпала: {errors}.")
    return {"step_sha256": digest, "body_volume_mm3": s.Volume, "pairs": pairs,
            "void_solid_count": count, "brep_delta_mm3": errors}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", type=Path)
    p.add_argument("requirements", type=Path)
    p.add_argument("--freecad-lib", default="/usr/lib/freecad/lib")
    p.add_argument("--make", choices=("correct", "swapped", "tangent", "gap", "wrong-diameter"))
    args = p.parse_args()
    sys.path.insert(0, args.freecad_lib)
    import FreeCAD
    import Part
    v = FreeCAD.Vector
    if args.make:
        depths = {"correct": (8.2, 7.8), "swapped": (7.8, 8.2),
                  "tangent": (8.0, 7.8), "gap": (7.9, 7.8), "wrong-diameter": (8.2, 7.8)}
        model(Part, v, depths[args.make], 4.06 if args.make == "wrong-diameter" else 4).exportStep(str(args.step))
        print(json.dumps({"pairs": connectivity(Part, v, Part.read(str(args.step)))[0],
                          "volume": Part.read(str(args.step)).Volume}, ensure_ascii=False))
    else:
        print(json.dumps(verify(Part, v, args.step, json.loads(args.requirements.read_text())), ensure_ascii=False))


if __name__ == "__main__":
    main()
