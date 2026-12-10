from pathlib import Path
import runpy

fit=runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts/gearbox_fit.py"))["seat_fit"]
assert fit(68,"H7")=={"label":"⌀68 H7 (+0,030)","lower_um":0,"upper_um":30,"numeric_required_6_4_a":True}
assert fit(80,"H7")=={"label":"⌀80 H7","lower_um":0,"upper_um":30,"numeric_required_6_4_a":False}
for diameter,field in ((68,"h7"),(80.0001,"H7"),(70,"H7")):
    try: fit(diameter,field)
    except ValueError: pass
    else: raise AssertionError((diameter,field))
print("PASS: числовое отклонение у ⌀68 H7, нормальный ⌀80 H7 без обязательного дубля, непроверенные случаи отклонены.")
