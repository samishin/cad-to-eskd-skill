"""Два независимых учебных расчёта торцового уплотнения 040-045-30."""

from fractions import Fraction as F

from stock_two_faces import integers, ref

# Двусторонняя граница π для сравнения до округления.
PI = F(3141592653589793, 10**15), F(3141592653589794, 10**15)
ID = ("designation", "revision", "position", "groove_ref", "mating_face_ref")
RING_INNER = (38300,39000)  # 39,0 −0,7; табл. 5 ГОСТ 9833-73.
RING_SECTION = (2900,3200)  # 3,0 +0,20/−0,10; группа 2, табл. 1.


def _range(value, *, positive=False):
    return integers(value,2) and (1 if positive else 0)<=value[0]<=value[1]


def evaluate(requirement, assembly):
    """Мкм и ppm; только учебная прямоугольная осесимметричная полость."""
    out={"fill":{"status":"not_established"}, "squeeze":{"status":"not_established"},
         "leak_tightness_verified":False, "release_allowed":False}
    if not all(ref(requirement.get(k)) and assembly.get(k)==requirement[k] for k in ID):
        return dict(out,reason="assembly_binding")
    if (requirement.get("scope")!="synthetic_static_axial"
            or requirement.get("ring_standard")!="ГОСТ 9833-73"
            or requirement.get("ring_code")!="040-045-30"
            or type(requirement.get("accuracy_group")) is not int or requirement["accuracy_group"]!=2
            or type(requirement.get("quantity")) is not int or requirement["quantity"]!=1):
        return dict(out,reason="ring_selection_or_scope")
    if (assembly.get("linear_unit")!="um"
            or assembly.get("state")!="assembled"
            or not ref(assembly.get("closure_evidence_ref"))):
        return dict(out,reason="assembly_state")
    depth,gap=(assembly.get(k) for k in ("groove_depth_um","closure_gap_um"))
    if not _range(depth,positive=True) or not _range(gap):
        return dict(out,reason="closed_height_not_established")
    hmin,hmax=depth[0]+gap[0],depth[1]+gap[1]
    out["working_height_um"]=[hmin,hmax]
    limit=requirement.get("minimum_squeeze_ppm")
    if type(limit) is int and 0<=limit<1_000_000:
        dry_lo=1-F(hmax,RING_SECTION[0]);dry_hi=1-F(hmin,RING_SECTION[1])
        out["squeeze"]={"status":"model_meets_minimum" if dry_lo>=F(limit,10**6) else
                        "model_minimum_not_guaranteed",
                        "percent":[round(float(v*100),6) for v in (dry_lo,dry_hi)]}
    else:
        out["squeeze"]["reason"]="missing_explicit_threshold"

    w,dm=(assembly.get(k) for k in ("groove_width_um","mean_diameter_um"))
    growth=requirement.get("volume_growth_ppm")
    limit=requirement.get("maximum_fill_ppm")
    if (assembly.get("void_model")!="closed_rectangular_annulus"
            or not ref(assembly.get("void_evidence_ref"))
            or not all(_range(v,positive=True) for v in (w,dm))
            or dm[0]<=w[1] or not _range(growth)
            or not ref(requirement.get("growth_basis_ref"))
            or type(limit) is not int or not 0<limit<=1_000_000):
        out["fill"]["reason"]="void_growth_or_threshold_not_established"
        return out
    # Формула Паппа, одна π сокращается. Независимые интервалы ограничивают все сочетания.
    def ratio(i,j):
        d1,d2=RING_INNER[i],RING_SECTION[i]
        h=(hmin,hmax)[j]
        return PI[i]*F((d1+d2)*d2*d2*(10**6+growth[i]),4*dm[j]*w[j]*h*10**6)
    best,worst=ratio(0,1),ratio(1,0)
    # Отдельная нижняя граница для самой неблагоприятной угловой комбинации.
    worst_lo=worst/PI[1]*PI[0]
    target=F(limit,10**6)
    status=("model_below_maximum" if worst<=target else
            "model_maximum_not_guaranteed" if worst_lo>target else "inconclusive")
    out["fill"]={"status":status,"percent":[round(float(v*100),6) for v in (best,worst)]}
    return out
