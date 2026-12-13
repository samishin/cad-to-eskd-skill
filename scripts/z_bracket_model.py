"""Контракт ограниченного учебного профиля: порядок полок от кромки E."""
from math import cos, pi, radians, sin

LENGTHS=(32,26,22)
TURNS=(60,-90)
S,W,R=3,38,4
HOLES=((12,8,5),(9,25,6),(12,13,7))  # расстояние от начала своей полки, Y, диаметр

def shift(p,a,d):
    return p[0]+d*cos(a),p[1]+d*sin(a)

def geometry(second=-90):
    """Точки средней поверхности в XZ, угол касательной, центры дуг."""
    result=[]
    p=(0.,0.);a=0.
    for i,l in enumerate(LENGTHS):
        end=shift(p,a,l)
        result.append((p,end,a))
        if i==2:break
        rot=radians((60,second)[i])
        sign=1 if rot>0 else -1
        radius=(R+S/2)*sign
        center=shift(end,a+pi/2,radius)
        p=shift(center,a+rot+pi/2,-radius)
        result.append(center)
        a+=rot
    return result

def validate(r):
    if (r["designation"],r["name"],r["revision"],r["material"],r["angles_deg"],
        r["radii_mm"],r["straight_mm"],r["width_mm"],r["thickness_mm"],
        r["holes_mm"],r["k_factors"],r["manufacturing_release_allowed"])!=(
        "СПУРВ.0031","Кронштейн","01","Лист 08пс ГОСТ 16523-97",[60,-90],
        [4,4],[32,26,22],38,3,[list(x) for x in HOLES],[.3,.5],False):
        raise ValueError("Z_CONTRACT: неподтверждённое изменение учебного профиля.")
