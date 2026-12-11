"""Номинальная ориентация равномерных групп; не расчёт позиционного допуска."""
from math import atan2, cos, degrees, dist, isfinite, pi, radians, sin


def check_group(points, *, center, pin, normal_sign, count, radius, angle, eps=1e-4):
    # Узкий профиль вдоль Z: ориентация вида задана, а не найдена по world-Z.
    if normal_sign not in (-1,1) or pin is None or dist(pin,center)<=eps:
        raise ValueError("PHASE_REFERENCE: нужен независимый луч и направление взгляда.")
    if angle is None or not isfinite(angle):
        raise ValueError("PHASE_REQUIREMENT: нет подтверждённого номинального угла.")
    if len(points)!=count or count<2 or radius<=0:
        raise ValueError("PHASE_COUNT: не совпадают число и радиус группы.")
    x0,y0=center
    reference=atan2(pin[1]-y0,pin[0]-x0)
    period=2*pi/count
    # Сопоставление всех центров с сеткой: среднее группы не скрывает локальный сдвиг.
    expected=[(x0+radius*cos(reference+normal_sign*(radians(angle)+k*period)),
               y0+radius*sin(reference+normal_sign*(radians(angle)+k*period))) for k in range(count)]
    assigned=set()
    for p in points:
        if abs(dist(p,center)-radius)>eps:
            raise ValueError("PHASE_RADIUS: центр не на заданной окружности.")
        matches=[i for i,q in enumerate(expected) if dist(p,q)<=eps]
        if len(matches)!=1 or matches[0] in assigned:
            raise ValueError("PHASE_LOCATION: центр не совпал с угловой сеткой от штифта.")
        assigned.add(matches[0])
    measured=(normal_sign*(degrees(atan2(points[0][1]-y0,points[0][0]-x0)-reference))) % (360/count)
    # Нормализация результата около границы сектора нужна только для отчёта.
    return round(measured,5) % (360/count)
