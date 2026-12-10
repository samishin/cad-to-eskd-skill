"""Два независимых контроля для учебной схемы местной цементации."""

from decimal import Decimal, InvalidOperation
import re

from academic_audit import PT_PER_MM as U


def stage_status(requirement, measurement):
    """Не пересчитывает твёрдость или глубину с одной стадии на другую."""
    if any(measurement.get(key)!=requirement[key] for key in ("surface","stage","depth_kind","depth_method","hardness_scale","hardness_method")):
        return "unconfirmed"
    for key in ("depth_mm","hardness"):
        value=measurement.get(key)
        if value is not None:
            try:
                v=Decimal(str(value))
            except InvalidOperation:
                return "unconfirmed"
            lo,hi=map(lambda x: Decimal(str(x)),requirement[key])
            if not v.is_finite() or not lo<=v<=hi:
                return "out_of_range"
    if (measurement.get("depth_mm") is None or measurement.get("hardness") is None or
            not measurement.get("depth_method") or not measurement.get("hardness_method")):
        return "unconfirmed"
    return "matched"


def graphic_zone(pdf, *, surface, axial_mm, y_surface_mm, scheme_mm):
    """Контроль одного горизонтального участка в заданной зоне отдельной схемы А2.

    axial_mm и y_surface_mm — координаты стенки на листе после масштабирования.
    Этот профиль резервирует штрихпунктирную линию обработки в зоне схемы.
    """
    import fitz
    x0,x1=axial_mm
    left,top,right,bottom=scheme_mm
    with fitz.open(pdf) as doc:
        if len(doc)!=1 or any(abs(float(observed)/U-expected)>.25 for observed,expected
                              in zip((doc[0].rect.width,doc[0].rect.height),(594,420))):
            raise ValueError("Для этого профиля ожидается один А2.")
        marks=[]
        for path in doc[0].get_drawings():
            pattern=re.match(r"^\[([^\]]*)\]\s+",path["dashes"] or "")
            dash=[] if pattern is None else [float(x)/U for x in pattern[1].split()]
            # Поддерживаем используемый здесь векторный штрихпунктир: длинный штрих,
            # пробел, короткий штрих, пробел. Остальные схемы не оцениваем этим профилем.
            if (len(dash)!=4 or dash[0]<2*dash[2] or min(dash)<=0
                    or (path["width"] or 0)/U<.35):
                continue
            for item in path["items"]:
                if item[0]!="l":
                    continue
                a,b=sorted((p.x/U,p.y/U) for p in item[1:])
                if (min(a[0],b[0])<right and max(a[0],b[0])>left and
                        min(a[1],b[1])<bottom and max(a[1],b[1])>top):
                    marks.append((a,b))

    def matches(mark):
        a,b=mark
        return (abs(a[0]-x0)<.035 and abs(b[0]-x1)<.035 and abs(a[1]-b[1])<.035
                and all(.799<=y-y_surface_mm<=1.001 for y in (a[1],b[1])))

    if len(marks)==1 and matches(marks[0]):
        return None
    return {"rule":"PDF_TREATMENT_ZONE","severity":"blocking","surface":surface,
            "view":"Схема местной обработки","zone_mm":scheme_mm,
            "expected_axial_mm":axial_mm,"observed_segments_mm":marks}
