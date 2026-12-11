"""Идеальная модель двух отверстий, один общий перенос и поворот в плоскости."""
from fractions import Fraction


def free_pair(positional_diameter, basic_pitch, size_limits, actual_diameters, actual_pitch):
    """Только прямые параллельные цилиндры и свободная группа на плоской базе."""
    def f(x):
        return Fraction(str(x))

    lo,hi=map(f,size_limits)
    d1,d2=map(f,actual_diameters)
    t,p,q=map(f,(positional_diameter,basic_pitch,actual_pitch))
    if not (0<lo<=hi and 0<=t<lo and min(d1,d2,p,q)>0):
        raise ValueError("Неподдерживаемые размеры для идеальной пары.")
    boundary=lo-t
    c1,c2=(d1-boundary)/2,(d2-boundary)/2
    delta=abs(q-p)
    # Неравенство треугольника даёт необходимое условие.
    # При совпадении направлений осей пары достижимо распределение delta.
    margin=min(c1,c2,(c1+c2-delta)/2)
    sizes_ok=lo<=d1<=hi and lo<=d2<=hi
    state=("size_out_of_limits" if not sizes_ok else
           "interference" if margin<0 else "ideal_contact" if margin==0 else "ideal_clearance")
    return {"virtual_diameter_mm":boundary,"minimum_radial_margin_mm":margin,
            "state":state,"accepted_for_production":False}


def section_witness(positional_diameter, basic_pitch, size_limits, sections):
    """Срез с коллизией доказывает конфликт; срезы без него не доказывают проход."""
    for z,diameters,pitch in sections:
        result=free_pair(positional_diameter,basic_pitch,size_limits,diameters,pitch)
        if result["state"] in {"size_out_of_limits","interference"}:
            return {"state":result["state"],"z_mm":z,"accepted_for_production":False}
    return {"state":"not_established","z_mm":None,"accepted_for_production":False}
