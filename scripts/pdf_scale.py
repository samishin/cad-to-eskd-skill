"""Сверка масштаба по независимым от надписей векторным размерам листа."""
import re
from fractions import Fraction
from math import isfinite

import fitz
from scale_series import classify as scale_class

PT_PER_MM=72/25.4
# Погрешность сравнения координат в этом профиле PDF, не допуск детали.
EPS_MM=.06


def scale_at(page, bounds):
    clip=fitz.Rect(*(v*PT_PER_MM for v in bounds))
    text=page.get_text(clip=clip)
    hits=list(re.finditer(r"(?<![\d:.,])([1-9][0-9]*(?:[.,][0-9]+)?)[ \t]*:[ \t]*([1-9][0-9]*(?:[.,][0-9]+)?)(?![\d:.,])",text))
    if len(hits)!=1:
        raise ValueError(f"PDF_SCALE: в зоне {bounds} не найден единственный масштаб.")
    marks=page.search_for(hits[0][0],clip=clip)
    if len(marks)!=1:
        raise ValueError(f"PDF_SCALE: в зоне {bounds} неоднозначная надпись масштаба.")
    raster=page.get_pixmap(matrix=fitz.Matrix(3,3),clip=marks[0],colorspace=fitz.csGRAY,alpha=False)
    if not any(value<145 for value in raster.samples_mv):
        raise ValueError(f"PDF_SCALE: в зоне {bounds} обозначение масштаба не видно.")
    m,n=(v.replace(".",",") for v in hits[0].groups());label=f"{m}:{n}"
    if scale_class(label)!="standard_series":raise ValueError(f"PDF_SCALE: {label}: неподтверждённый стандартный масштаб.")
    return label,Fraction(m.replace(",","."))/Fraction(n.replace(",","."))


def compare(view, marking, witnesses):
    """Свидетельства: имя элемента, длина в PDF, истинный размер в CAD."""
    label,factor=marking
    checks=[]
    for feature,pdf_mm,cad_mm in witnesses:
        if not (isfinite(pdf_mm) and isfinite(cad_mm) and pdf_mm>0 and cad_mm>0):
            raise ValueError(f"PDF_SCALE: {view}, {feature}: нет измеримой пары.")
        expected=float(factor)*cad_mm
        if abs(pdf_mm-expected)>EPS_MM:
            raise ValueError(f"PDF_SCALE: {view}, {feature}: масштаб {label}, "
                             f"измерено {pdf_mm:.3f} мм, ожидается {expected:.3f} мм.")
        checks.append({"feature":feature,"pdf_mm":round(pdf_mm,4),"nominal_mm":cad_mm})
    if not checks:
        raise ValueError(f"PDF_SCALE: {view}: нет контрольных размеров.")
    return {"view":view,"printed_scale":label,"checks":checks}


def one(paths, description):
    if len(paths)!=1:
        raise ValueError(f"PDF_SCALE: {description}: нужен единственный опознаваемый контур.")
    return paths[0]


def bounds_mm(path):
    return tuple(v/PT_PER_MM for v in path["rect"])


def verify_cup_scales(page,g):
    """Торец, разрез и увеличенная канавка одного зарегистрированного А2."""
    main=scale_at(page,(571,383,589,395))
    detail=scale_at(page,(488,61,540,77))
    paths=[p for p in page.get_drawings() if p["type"]=="s" and (p["width"] or 0)>.45*PT_PER_MM]
    rings=[]
    for p in paths:
        x0,y0,x1,y1=bounds_mm(p)
        if all(i[0]=="c" for i in p["items"]) and len(p["items"])==4 and (
                abs((x0+x1)/2-142)<EPS_MM and abs((y0+y1)/2-141)<EPS_MM):
            rings.append((x1-x0,y1-y0))
    if len(rings)!=3:
        raise ValueError("PDF_SCALE: торец не даёт три концентрических контура.")
    face=[]
    for name,r,(dx,dy) in zip(("rear_bore","seat_bore","flange"),(g["small"],g["seat"],g["front"]),sorted(rings)):
        face.extend(((name+"_x",dx,2*r),(name+"_y",dy,2*r)))

    lines=[p for p in paths if all(i[0]=="l" for i in p["items"])]
    def within(p,rectangle):
        x0,y0,x1,y1=bounds_mm(p)
        a,b,c,d=rectangle
        return a<x0<x1<c and b<y0<y1<d

    upper=one([bounds_mm(p) for p in lines if len(p["items"])==12 and within(p,(260,63,402,137))],
              "верхний основной контур А–А")
    lower=one([bounds_mm(p) for p in lines if len(p["items"])==12 and within(p,(260,145,402,219))],
              "нижний основной контур А–А")
    section=[("axial_upper",upper[2]-upper[0],g["end"]),("axial_lower",lower[2]-lower[0],g["end"]),
             ("bore_step_d36",lower[1]-upper[3],g["small"]*2)]
    notch=one([p for p in lines if len(p["items"])==8 and within(p,(463,90,565,143))],"контур канавки Б")
    # Внутренний горизонтальный отрезок над открытой частью паза — дно;
    # высоту боковой стенки читаем из следующего отрезка полного контура.
    edges=[(a,b) for _,a,b in notch["items"]]
    widths=[]
    x0,y0,x1,y1=bounds_mm(notch)
    for i,(a,b) in enumerate(edges):
        if abs(a.y-b.y)/PT_PER_MM<EPS_MM and y0+EPS_MM<a.y/PT_PER_MM<y1-EPS_MM:
            _,c=edges[i+1]
            widths.append((abs(a.x-b.x)/PT_PER_MM,abs(c.y-b.y)/PT_PER_MM))
    w,h=one(widths,"дно выносного элемента Б")
    return [compare("Торец",main,face),compare("А–А",main,section),
            compare("Б",detail,[("axial_groove_width",w,g["g1"]-g["g0"]),
                                ("radial_groove_depth",h,g["groove"]-g["seat"])])]


def verify_pocket_scales(page,d):
    """Основной контур и радиус выносного элемента зарегистрированной плиты."""
    marking=scale_at(page,(398,263,413,272))
    detail=scale_at(page,(307,75,354,89))
    paths=[p for p in page.get_drawings() if p["type"]=="s" and (p["width"] or 0)>.4*PT_PER_MM]
    plates=[]
    details=[]
    for p in paths:
        x0,y0,x1,y1=bounds_mm(p)
        items=p["items"]
        if len(items)==1 and items[0][0]=="re" and 57<x0<65 and 54<y0<64:
            plates.append((x1-x0,y1-y0))
        if 294<x0<306 and 92<y0<104 and 345<x1<370 and 136<y1<153:
            details += [(abs(a.x-b.x)/PT_PER_MM,abs(a.y-b.y)/PT_PER_MM)
                        for _,a,_,_,b in [i for i in items if i[0]=="c"]]
    lx,ly=one(plates,"наружный контур плиты")
    rx,ry=one(details,"дуга выносного элемента Б")
    return [compare("Вид сверху",marking,[("plate_x",lx,d["length"]),("plate_y",ly,d["width"])]),
            compare("Б",detail,[("fillet_dx",rx,d["floor_radius"]),("fillet_dy",ry,d["floor_radius"])])]
