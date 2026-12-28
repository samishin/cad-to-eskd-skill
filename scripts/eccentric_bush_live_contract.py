"""Strict, explicit supported live eccentric-bush requirement fields."""
from fractions import Fraction as F
import re
FIELDS=("outer","flange","length","shoulder","bore","counter","depth","offset")
REQUIRED={"step_sha256","designation","revision","source","material","title","deviations","bore_ra","general_ra"}
LABELS={"outer":"наружный цилиндр","flange":"наружный диаметр бурта","length":"общая длина","shoulder":"толщина нижнего бурта","bore":"диаметр сквозной ступени","counter":"диаметр верхней расточки","depth":"глубина верхней расточки от верхнего торца","offset":"расстояние между параллельными осями"}
DEC=re.compile(r'^(?:0|[1-9][0-9]*)(?:[,.][0-9]{1,3})?$')
def parse_number(s,limit):
    if not isinstance(s,str) or not DEC.fullmatch(s):raise ValueError("нужна десятичная строка от 1 до 3 знаков после запятой")
    v=F(s.replace(',','.'))
    if not 0<v<=limit:raise ValueError("число вне диапазона")
    return v
def deviation(s):
    if not isinstance(s,str) or not s.startswith(('±','+')):raise ValueError("поддерживается только подтвержденное ± или + с нижним отклонением 0")
    v=parse_number(s[1:],1)
    return (-v if s[0]=='±' else F(0)),v
def one_line(s):
    return isinstance(s,str) and bool(s.strip()) and not any(ord(c)<32 for c in s)
def validate(g,r):
    if set(r)!=REQUIRED:raise ValueError("ECC_LIVE_REQ: отсутствующие или лишние требования; ручная ветка.")
    if r['step_sha256']!=g['step_sha256']:raise ValueError("ECC_PAIR: SHA-256 не совпадает с текущей моделью.")
    if not all(one_line(r[k]) for k in ('designation','revision','source','material','title')):raise ValueError("ECC_LIVE_REQ: нужны непустые однострочные реквизиты.")
    if r['title']!='Втулка эксцентриковая':raise ValueError("ECC_LIVE_REQ: иное наименование требует отдельной компоновки/проверки.")
    if not re.fullmatch(r'[A-Za-zА-Яа-яЁё0-9]{1,3}',r['revision']):raise ValueError("ECC_LIVE_REQ: ревизия 1–3 буквы/цифры.")
    if not isinstance(r['deviations'],dict) or set(r['deviations'])!=set(FIELDS):raise ValueError("ECC_TOLERANCE: нужны все восемь адресов.")
    for v in r['deviations'].values():deviation(v)
    for k in ('bore_ra','general_ra'):parse_number(r[k],25)
    from eccentric_bush_geometry import live_layout
    live_layout(g)
    return True
