"""Учебный контрпример: проверка узлов не доказывает непрерывный зазор."""

from math import ceil, cos, floor, isclose, radians


def gap(angle, radius, phase, barrier=235.0):
    return barrier - radius * cos(radians(angle-phase))


def minimum(start, stop, radius, phase):
    # Проверяем именно тот интервал развёрнутых углов, который пройден.
    # Концы дают граничные значения; внутренние минимумы — phase + 360*k.
    left, right = sorted((start, stop))
    ks = range(ceil((left-phase)/360), floor((right-phase)/360)+1)
    return min((gap(a,radius,phase),a) for a in (left,right,*(phase+360*k for k in ks)))


def close(x,y):
    assert isclose(x,y,abs_tol=1e-6,rel_tol=0), (x,y)


def run():
    assert min(gap(a,250,60) for a in (0,90)) > 18
    g, a = minimum(0,90,250,60)
    close(g,-15)
    assert a == 60

    g, a = minimum(0,90,235.05,62.5)
    close(g,-.05)
    assert a == 62.5
    close(min(gap(a,235.05,62.5) for a in range(0,91,5)),.173716)
    close(minimum(0,90,235,62.5)[0],0)       # Касание, не безопасный запас.
    close(minimum(0,90,234.95,62.5)[0],.05)  # Запас только в учебной модели.

    for args, expected in (
        ((12,18,250,13.7),13.7),         # Между несимметричными концами.
        ((-25,35,250,350),-10),         # Проход через нулевое положение.
        ((373,368,250,12),372),         # Обратный ход, развёрнутые углы.
        ((500,770,250,62.5),770),       # Ближайшая фаза за правым концом.
        ((0,10,250,60),10),             # На участке стационарной точки нет.
    ):
        value,where = minimum(*args)
        assert where == expected, (args,where)
        close(value,gap(expected,*args[2:]))
    # Независимая мелкая сетка лишь сверяет синтетический расчёт;
    # от неё не зависит доказательство в minimum().
    for r, p in ((250,60),(235.05,62.5)):
        close(minimum(0,90,r,p)[0],min(gap(t/100,r,p) for t in range(9001)))
    print('PASS: крайние положения, промежуток между узлами, касание и развёрнутые углы.')


if __name__ == '__main__':
    run()
