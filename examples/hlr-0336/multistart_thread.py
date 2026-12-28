"""Ограниченный профиль многозаходной Tr: обозначение и идеальная кинематика."""

from dataclasses import dataclass
from fractions import Fraction
import re

# Только подтверждённые в этой пробе строки табл. 1 ГОСТ 24739-81, не весь стандарт.
COMBINATIONS={(20,8,4),(20,8,2),(24,6,3),(24,9,3)}


@dataclass(frozen=True)
class Thread:
    diameter: int
    lead: int
    pitch: int
    starts: int
    hand: str
    field: str
    role: str

    def advance(self, turns):
        """Относительное смещение, условные знаки RH(+), LH(-); не настройка станка."""
        return self.lead*Fraction(str(turns))*(-1 if self.hand=="LH" else 1)


def parse(text, *, role):
    match=re.fullmatch(r"Tr\s*([1-9]\d*)\s*×\s*([1-9]\d*)\s*\(P([1-9]\d*)\)"
                       r"(?:\s+(LH))?\s*[-–]\s*(8[eH])",text)
    if not match:
        raise ValueError("TR_LABEL: ожидаются ход(Pшаг), направление и поле допуска профиля.")
    d,lead,pitch=map(int,match.group(1,2,3))
    hand=match[4] or "RH"
    field=match[5]
    if lead%pitch or lead//pitch<2:
        raise ValueError("TR_STARTS: ход/шаг не даёт целого числа заходов не меньше двух.")
    if (d,lead,pitch) not in COMBINATIONS:
        raise ValueError("TR_TABLE: сочетание вне проверенных строк таблицы 1.")
    if (role,field) not in (("external","8e"),("internal","8H")):
        raise ValueError("TR_FIELD: поле допуска не подходит заданной роли этого профиля.")
    return Thread(d,lead,pitch,lead//pitch,hand,field,role)


def check_pair(screw, nut):
    """Совпадение номинальных признаков, не доказательство свинчивания."""
    if (screw.role,nut.role)!=("external","internal"):
        raise ValueError("TR_PAIR: нужны наружная и внутренняя резьбы.")
    for key in ("diameter","lead","pitch","starts","hand"):
        if getattr(screw,key)!=getattr(nut,key):
            raise ValueError(f"TR_PAIR: не совпадает признак {key}.")
    return {"nominal_pair_matches":True,"physical_fit_verified":False,"release_allowed":False}
