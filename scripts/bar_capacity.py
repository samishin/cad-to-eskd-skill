"""Технологический размерный фильтр круглого прутка, не допуск наладки."""
from fractions import Fraction


def size_mm(value, unit):
    if type(value) not in (str,int):
        raise ValueError("USE_ORIGINAL_DECIMAL")
    size=Fraction(value)
    if size<=0 or unit not in {"mm","in"}:
        raise ValueError("UNSUPPORTED_SIZE_OR_UNIT")
    return size*(Fraction(127,5) if unit=="in" else 1)


def evaluate(low, high, *, machine_id, machine_claim=None, setup_id=None, setup_claim=None):
    """Каждый предел имеет свой вид характеристики, экземпляр и источник."""
    lo,hi=size_mm(low,"mm"),size_mm(high,"mm")
    if hi<lo:
        raise ValueError("REVERSED_STOCK_LIMITS")

    def lane(claim, identity, kind):
        if claim and claim.get("conflicted") is True:
            return {"state":"conflicting_source"}
        if (not identity or not claim or claim.get("identity")!=identity or claim.get("kind")!=kind
                or claim.get("verified") is not True or not claim.get("source")):
            return {"state":"unconfirmed_limit"}
        limit=size_mm(claim["value"],claim["unit"])
        low_margin,high_margin=limit-hi,limit-lo
        state=("all_above" if high_margin<0 else "crosses_limit" if low_margin<0
               else "touches_limit" if low_margin==0 else "positive_diameter_margin")
        return {"state":state,"limit_mm":limit,"min_margin_mm":low_margin,
                "identity":identity,"source":claim["source"],
                "original_value":claim["value"],"original_unit":claim["unit"],
                "max_margin_mm":high_margin}

    catalog=lane(machine_claim,machine_id,"bar_capacity")
    setup=lane(setup_claim,setup_id,"setup_opening")
    bounds=[catalog["state"],setup["state"]]
    state=("all_above_a_limit" if "all_above" in bounds else
           "whole_lot_not_guaranteed" if {"touches_limit","crosses_limit"}.intersection(bounds) else
           "positive_diameter_margins_only" if bounds==["positive_diameter_margin"]*2 else
           "additional_evidence_needed")
    return {"catalog":catalog,"setup":setup,"state":state,
            "feeding_verified":False,"manufacturing_release_allowed":False}
