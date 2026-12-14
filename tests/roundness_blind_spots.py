"""Проверка слепых схем независимо от расчётных коэффициентов призмы."""
from math import cos, hypot, pi, sin, tau
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from roundness_blind_spots import evaluate, synthetic

C={"designation":"учебная шейка","revision":"01","surface_ref":"Ø40 рабочий",
   "section_ref":"сечение 2","max_zone_um":40,"characteristic":"roundness"}
P={**{k:C[k] for k in ("designation","revision","surface_ref","section_ref")},
   "method":"synthetic_full_support_profile","association":"minimum_zone","coverage_deg":360,
   "filter":"synthetic_unfiltered_exact_model","radial_contact":"synthetic_exact",
   "linear_unit":"um","profile_frame":"common_plane","harmonic":7,"amplitude_um":35,
   "zone_error_bound_um":0}


def span(a):
    return max(a)-min(a)


def scan(n,a):
    h=lambda t: 20000+a*cos(n*t)
    hp=lambda t: -a*n*sin(n*t)
    scale=5040
    angles=[i*tau/scale for i in range(scale)]
    # Координаты граничной точки: h·u+h′·u⊥; полярный угол не равен нормали везде.
    r=[hypot(h(t)*cos(t)-hp(t)*sin(t),h(t)*sin(t)+hp(t)*cos(t)) for t in angles]
    assert abs(span(r)-2*a)<1e-8
    assert span([h(t)+h(t+pi) for t in angles])<1e-8
    for v,expect in synthetic(n,a)["v_block_ranges_um"].items():
        beta=(90+v/2)*pi/180
        level=[h(t)+(h(t+beta)+h(t-beta))/(2*sin(v*pi/360)) for t in angles]
        assert abs(span(level)-expect)<1e-8
    # В этих специальных точках границы h′=0: нормаль и радиус сонаправлены.
    assert span(r[::scale//n])<1e-8
    assert abs(span(r[::scale//(2*n)])-2*a)<1e-8


def run():
    assert synthetic(7,35)["v_block_ranges_um"]=={60:0,90:0,120:140}
    assert synthetic(3,35)["v_block_ranges_um"][60]==210
    assert synthetic(5,35)["v_block_ranges_um"][90]==140
    for n,a in ((7,35),(7,15),(3,35),(5,35),(7,0)):
        scan(n,a)
    assert evaluate(C,P)["status"]=="outside"
    assert evaluate(C,P|{"amplitude_um":15})["status"]=="within"
    assert evaluate(C,P|{"amplitude_um":20,"zone_error_bound_um":2})["status"]=="inconclusive"
    for patch in ({"method":"flat_micrometer"},{"method":"v_block_60"},
                  {"filter":"bandpass_15_150_upr"},{"association":"least_squares"},
                  {"coverage_deg":350},{"radial_contact":""},{"section_ref":"сечение 3"},
                  {"surface_ref":"соседняя шейка"},{"revision":"02"},{"zone_error_bound_um":-1}):
        assert evaluate(C,P|patch)["status"]=="not_established"
    for patch in ({"characteristic":"radial_runout"},{"datum":"А"}):
        assert evaluate(C|patch,P)["status"]=="not_established"
    print("PASS: пять профилей, слепые призмы, алиасинг, граница зоны и подмены протокола.")


if __name__=="__main__":
    run()
