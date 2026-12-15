"""Одна геометрия, две размерные цепи в зависимости от схемы установов."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from linear_chain import LinearChain


def edge(ident, a, b, mm, spread):
    out = dict(id=ident, a=a, b=b, mm=mm)
    if spread is not None:
        out["deviations_mm"] = ["-" + spread, spread]
    return out


def evaluate(common, second_bound="0.08"):
    second = "setup1" if common else "setup2"
    dimensions = [
        edge("shift1", "part", "setup1", "10", "0.08"),
        edge("near", "setup1", "face1", "10", "0.02"),
        edge("far", second, "face2", "50", "0.02"),
    ]
    if not common:
        dimensions.append(edge("shift2", "part", second, "10", second_bound))
    chain = LinearChain(dimensions, ("part",), ("face1", "face2"))
    return chain.span("face1", "face2"), chain.span("face2", "face1")


def endpoints(shared):
    """Независимый перебор углов области исходных погрешностей."""
    s, e = Fraction("0.08"), Fraction("0.02")
    pairs = [(m, m) for m in (-s, s)] if shared else list(product((-s, s), repeat=2))
    values = [60 + v + b - (20 + u + a)
              for u, v in pairs for a, b in product((-e, e), repeat=2)]
    return [float(min(values)), float(max(values))]


one, one_reverse = evaluate(True)
two, two_reverse = evaluate(False)
assert one["nominal_mm"] == two["nominal_mm"] == 40
assert one["limits_mm"] == endpoints(True) == [39.96, 40.04]
assert two["limits_mm"] == endpoints(False) == [39.8, 40.2]
assert one_reverse["limits_mm"] == [-40.04, -39.96]
assert two_reverse["limits_mm"] == [-40.2, -39.8]
lo, hi = 39.95, 40.05
assert lo <= one["limits_mm"][0] <= one["limits_mm"][1] <= hi
assert two["limits_mm"][0] < lo and two["limits_mm"][1] > hi
unknown, _ = evaluate(False, None)
assert unknown["limits_mm"] is None and unknown["missing_deviations"] == ["shift2"]
print("PASS: общий и раздельный установа: 39,96–40,04 и 39,80–40,20 мм; без данных оценка не подтверждена.")
