"""Правильная длина общей нормали не гарантирует доступность измерения."""

from math import isclose,radians
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from gear_span import geometry,span

beta=radians(20)
data=(2,30,radians(20),beta)
g=geometry(*data)
assert isclose(g["diameter"],63.850666349,abs_tol=1e-8)
assert isclose(g["tip_diameter"],67.850666349,abs_tol=1e-8)
assert isclose(g["lead"],551.124145445,abs_tol=1e-8)
wide=span(*data,4,14)
narrow=span(*data,4,6)
three=span(*data,3,6)
assert wide["feasible"] and not narrow["feasible"] and three["feasible"]
assert not span(*data,4,wide["axial_span"])["feasible"]
assert wide["active_contact"] and narrow["active_contact"]
assert isclose(wide["nominal_w"],21.668139614,abs_tol=1e-8)
assert isclose(narrow["width_margin"],-.964005834,abs_tol=1e-8)
assert isclose(three["nominal_w"],15.763876746,abs_tol=1e-8)
assert isclose(three["width_margin"],.933587674,abs_tol=1e-8)
assert not span(*data,19,23)["active_contact"]
assert span(*data[:3],-beta,4,14)["nominal_w"]==wide["nominal_w"]
assert geometry(*data[:3],0)["lead"] is None
print("W: совпали аналитические значения; узкий венец не проходит W₄, касание и неактивный участок отклонены.")
