"""Ограниченная проверка диаметра идеального цилиндра с добавочным покрытием."""

from hashlib import file_digest
from math import isfinite


def interval(before, layer_a, layer_b, *, surface):
    """Интервалы в целых мкм; форма, деформация и доводка не моделируются."""
    if surface not in ("external", "internal"):
        raise ValueError("COATING_SURFACE: нужна подтверждённая цилиндрическая поверхность.")
    for bounds in (before, layer_a, layer_b):
        if (len(bounds) != 2 or any(type(v) is not int for v in bounds)
            or not 0 <= bounds[0] <= bounds[1]):
            raise ValueError("COATING_RANGE: ожидается упорядоченная пара целых мкм.")
    if surface == "external":
        low, high = (before[i] + layer_a[i] + layer_b[i] for i in (0, 1))
    else:
        low = before[0] - layer_a[1] - layer_b[1]
        high = before[1] - layer_a[0] - layer_b[0]
    if before[0] <= 0 or low <= 0:
        raise ValueError("COATING_RANGE: неположительный диаметр вне профиля.")
    return low, high


def check_step_stage(step, model, requirements, *, measured_um):
    """Сверяет явно утверждённые атрибуты; не распознаёт стадию по диаметру."""
    if (model.get("stage") not in ("before", "after")
        or not isinstance(model.get("stage_ref"), str) or not model["stage_ref"].strip()):
        raise ValueError("COATING_STAGE: нужна подтверждённая стадия модели.")
    for k in ("designation", "revision", "surface_id"):
        if not requirements.get(k) or model.get(k) != requirements[k]:
            raise ValueError("COATING_BINDING: STEP и требования относятся к разным объектам.")
    with open(step,"rb") as f:
        if model.get("sha256") != file_digest(f,"sha256").hexdigest():
            raise ValueError("COATING_BINDING: неподтверждённая версия STEP.")
    if (requirements.get("diameter_stage"), requirements.get("ra_stage")) != ("after","after"):
        raise ValueError("COATING_STAGE: эта проба рассчитана на требования только после покрытия.")
    expected = requirements.get(f"{model['stage']}_nominal_um")
    if type(expected) is not int or expected <= 0:
        raise ValueError("COATING_STAGE: не задан номинал на стадии предъявленной модели.")
    if not isfinite(measured_um) or abs(measured_um - expected) > 0.1:
        raise ValueError("COATING_NOMINAL: геометрия не совпадает с номиналом утверждённой стадии.")
    return {"model_stage":model["stage"], "requirements_stage":"after",
            "direct_nominal_comparison":model["stage"]=="after", "release_allowed":False}
