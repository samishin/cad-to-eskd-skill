"""Независимая сверка размерной спецификации PDF профиля СПУРВ.0018-03."""
from collections import Counter
import re

from linear_chain import LinearChain

U = 72/25.4

# Ожидаемые отклонения учебной детали и отдельные области листа.
# Не генерируются функцией drawing; для детали другого типа эта карта неприменима.
DIMENSIONS = {
    "overall": ((310,30,344,36), "", "±0,15"),
    "flange": ((350,39,381,44), "", "±0,10"),
    "back_step": ((277,236,308,241), "", "±0,10"),
    "short_land": ((361,246,389,251), "", "±0,08"),
    "groove_width": ((498,144,514,150), "", "+0,10"),
    "rear_od": ((247,129,254,153), "⌀", "−0,12"),
    "small_id": ((289,129,296,153), "⌀", "+0,12"),
    "both_seats_id": ((395,129,402,154), "⌀", "+0,025"),
    "flange_od": ((412,129,419,155), "⌀", "±0,20"),
    "groove_id": ((539,88,569,93), "⌀", "±0,12"),
    "hole": ((63,32,82,38), "⌀", "+0,15"),
    "bolt_circle": ((43,242,58,248), "⌀", None),
    "pitch": ((84,253,96,260), "", None),
}


def verify_dimensions(page, measured):
    words = [((w[0]+w[2])/2/U,(w[1]+w[3])/2/U,w[4]) for w in page.get_text("words")]

    def read(bounds):
        x1,y1,x2,y2 = bounds
        return [w for x,y,w in words if x1<x<x2 and y1<y<y2]

    nominal = {}
    tolerances = {}
    for key,(bounds,prefix,dev) in DIMENSIONS.items():
        group = read(bounds)
        hits = [w for w in group if re.fullmatch(re.escape(prefix)+r"\d+(,\d+)?"+("°" if key=="pitch" else ""),w)]
        if len(hits)!=1 or Counter(group)!=Counter(hits+([dev] if dev else [])):
            raise ValueError(f"PDF_DIM_COVERAGE: {key}: отсутствует размер или ожидаемое отклонение; {group!r}.")
        nominal[key] = float(hits[0].removeprefix(prefix).removesuffix("°").replace(",","."))
        if dev:
            value=float(dev[1:].replace(",","."))
            tolerances[key]=[-value, value] if dev.startswith("±") else (
                [-value,0.0] if dev.startswith("−") else [0.0,value])

    hole_callout=read((43,25,103,30))
    if hole_callout!=["4","отв.","сквозные"] or nominal["pitch"]*int(hole_callout[0])!=360:
        raise ValueError("PDF_DIM_COVERAGE: число, шаг или тип отверстий не подтверждены.")
    if read((406,323,587,327))!=["4.","⌀44","+0,025","мм","относится","к","обоим","посадочным","пояскам."]:
        raise ValueError("PDF_DIM_COVERAGE: размер ⌀44 не подтверждён для обоих поясков.")

    # Восстанавливаем независимые параметры тела из PDF, без чтения его контура.
    # Геометрический модуль отдельно доказывает, что эти же параметры
    # реконструируют импортированный STEP двусторонней булевой разностью.
    axial_edges = {"overall":("rear_end","end"), "back_step":("rear_end","st"),
                   "flange":("fl","end"), "short_land":("g1","end"),"groove_width":("g0","g1")}
    chain=LinearChain([dict(id=k,a=a,b=b,mm=nominal[k],deviations_mm=tolerances[k])
                       for k,(a,b) in axial_edges.items()],("rear_end",),("st","fl","g0","g1","end"))
    reconstructed={k:float(chain.coordinates[k]) for k in ("st","fl","g0","g1","end")}
    reconstructed.update(rear=nominal["rear_od"]/2, small=nominal["small_id"]/2,
                         seat=nominal["both_seats_id"]/2, front=nominal["flange_od"]/2,
                         groove=nominal["groove_id"]/2, h=nominal["hole"]/2,p=nominal["bolt_circle"]/2)
    if any(abs(v-measured[k])>1e-6 for k,v in reconstructed.items()):
        raise ValueError("PDF_DIM_COVERAGE: параметры, восстановленные из PDF, расходятся со STEP.")
    return dict(nominals=nominal, tolerances_mm=tolerances, reconstructed_geometry=reconstructed,
                derived_axial={"long_seat":chain.span("st","g0"), "flange_before_groove":chain.span("fl","g0")},
                holes={"count":4,"termination":"through","equally_spaced":True})
