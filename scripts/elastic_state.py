"""Контроль измерения при заданном состоянии, не расчёт деформации."""

from hashlib import file_digest


def dimension_condition(value_um, *, state, bounds_um, condition_ref):
    """Проверяет только поле размера; не решает приёмку с неопределённостью."""
    if state != "measuring" or not isinstance(condition_ref,str) or not condition_ref.strip():
        raise ValueError("ELASTIC_STATE: нужен результат в подтверждённом состоянии измерения.")
    a,b=bounds_um
    if any(type(x) is not int for x in (value_um,a,b)) or not 0<a<=b or value_um<=0:
        raise ValueError("ELASTIC_VALUE: ожидаются положительные целые микрометры.")
    return a<=value_um<=b


def check_pair(models, ticket, *, digests):
    """Сверяет роль и отпечаток каждого файла с подтверждённым паспортом."""
    if not isinstance(ticket.get("condition_ref"),str) or not ticket["condition_ref"].strip():
        raise ValueError("ELASTIC_STATE: условия измерения не подтверждены.")
    if set(models)!={"free","measuring"} or set(digests)!=set(models):
        raise ValueError("ELASTIC_PAIR: нужны обе подтверждённые версии формы.")
    if digests["free"]==digests["measuring"]:
        raise ValueError("ELASTIC_PAIR: одна модель передана в двух ролях.")
    for state,path in models.items():
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=digests[state]:
                raise ValueError("ELASTIC_PAIR: подмена модели или перестановка состояний.")
    return {"condition_ref":ticket["condition_ref"],"release_allowed":False}
