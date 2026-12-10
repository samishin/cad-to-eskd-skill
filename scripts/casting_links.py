"""ГОСТ 2.307-2011, п. 4.15: предварительная проверка явных связей."""
from collections import defaultdict


def check_casting_links(dimensions, surface_states, *, scope_confirmed=False):
    """Проверяет только переданный перечень, не выводит обработку из формы STEP."""
    if not scope_confirmed:
        return {"status":"unverified","cause":"Не подтверждена применимость п. 4.15 к заготовке и обработке."}
    links=defaultdict(list)
    unknown=[]
    ids=set()
    for row in dimensions:
        id=row["id"]
        axis=row["axis"]
        role=row["role"]
        a,b=row["ends"]
        if id in ids or axis not in ("X","Y","Z") or a==b or role not in ("working","reference"):
            raise ValueError(f"{id}: неверная или повторная размерная связь.")
        ids.add(id)
        if role=="reference":
            continue
        first,second=(surface_states.get(name) for name in (a,b))
        if first not in ("machined","unmachined") or second not in ("machined","unmachined"):
            unknown.append(id)
        elif first!=second:
            links[axis].append(id)
    conflict={axis:values for axis,values in links.items() if len(values)>1}
    return {"status":"conflict" if conflict else "unverified" if unknown or not ids else "listed_checks_pass",
            "conflicts":conflict,"unknown_surface_states":unknown,
            "note":"Не удостоверяет полноту исходного списка и не разрешает выпуск."}
