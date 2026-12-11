"""Проверка независимых линейных размеров и расчёт предельной цепи."""
import argparse
from collections import defaultdict, deque
from fractions import Fraction
import json
from pathlib import Path


class LinearChain:
    """Узлы — реальные элементы одной оси; размер задаёт b − a в мм."""

    def __init__(self, rows, origins, required):
        self.edges = defaultdict(list)
        self.coordinates = {}
        ids, references = set(), []
        for row in rows:
            key, a, b = (row[k] for k in ("id", "a", "b"))
            if not all(isinstance(s, str) and s.strip() for s in (key,a,b)) or key in ids or a == b:
                raise ValueError(f"{key}: повтор или неверно задан размер.")
            ids.add(key)
            nominal = Fraction(str(row["mm"]))
            if nominal <= 0 or type(row.get("reference", False)) is not bool:
                raise ValueError(f"{key}: неверно задан номинал или тип размера.")
            deviations = row.get("deviations_mm")
            bounds = None if deviations is None else tuple(Fraction(str(v)) for v in deviations)
            if bounds is not None and (len(bounds) != 2 or bounds[0] > bounds[1] or nominal+bounds[0] <= 0):
                raise ValueError(f"{key}: некорректные предельные отклонения.")
            if row.get("reference"):
                if bounds is not None:
                    raise ValueError(f"{key}: справочный размер не задаёт рабочего допуска.")
                references.append((a,b,nominal,key))
                continue
            path = self._path(a,b)
            if path is not None:
                detail = "противоречивая" if self._sum(path)[0] != nominal else "замкнутая"
                raise ValueError(f"{detail} рабочая цепь: {key}.")
            self.edges[a].append((b,nominal,key,bounds))
            reverse = None if bounds is None else (-bounds[1],-bounds[0])
            self.edges[b].append((a,-nominal,key,reverse))
        roots = {}
        for origin in origins:
            queue = deque([(origin,Fraction(0))])
            while queue:
                node,nominal = queue.popleft()
                if node in roots:
                    if roots[node] != origin or node == origin and nominal:
                        raise ValueError("Рабочий размер соединяет независимые системы координат.")
                    continue
                roots[node] = origin
                self.coordinates[node] = nominal
                queue.extend((other,nominal+step) for other,step,_,_ in self.edges[node])
        if missing := sorted((set(required)|set(self.edges)) - self.coordinates.keys()):
            raise ValueError("Геометрия не определяется однозначно; недостающие координаты: "+", ".join(missing))
        for a,b,nominal,key in references:
            path = self._path(a,b)
            if path is None or a not in roots:
                raise ValueError(f"{key}: справочный размер не заменяет недостающий рабочий.")
            if self._sum(path)[0] != nominal:
                raise ValueError(f"{key}: справочный размер противоречит рабочим.")

    def _path(self, start, end):
        queue, seen = deque([(start,())]), {start}
        while queue:
            node,path = queue.popleft()
            if node == end:
                return path
            for other,nominal,key,bounds in self.edges.get(node, ()):
                if other not in seen:
                    seen.add(other)
                    queue.append((other, path+((nominal,key,bounds),)))
        return None

    @staticmethod
    def _sum(path):
        nominal = sum((step for step,_,_ in path), Fraction(0))
        missing = [key for _,key,bounds in path if bounds is None]
        limits = None if missing else [nominal+sum(bounds[i] for _,_,bounds in path) for i in range(2)]
        return nominal,limits,missing

    def span(self, start, end):
        path = self._path(start,end)
        if path is None or start not in self.coordinates:
            raise ValueError(f"Нет рабочей цепи от {start} до {end}.")
        nominal,limits,missing = self._sum(path)
        return {"nominal_mm":float(nominal), "limits_mm":None if limits is None else list(map(float,limits)),
                "path":[key for _,key,_ in path], "missing_deviations":missing}


def check_plan(plan):
    chain=LinearChain(plan["dimensions"],plan["origins"],plan["required_points"])
    return {"coordinates_mm":{k:float(v) for k,v in chain.coordinates.items()},
            "derived":{row["id"]:chain.span(row["a"],row["b"]) for row in plan.get("derived_spans",[])},
            "release_allowed":False}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan",type=Path)
    p=cli.parse_args()
    try:
        result=check_plan(json.loads(p.plan.read_text(encoding="utf-8")))
    except (ValueError,TypeError,KeyError,OSError,ZeroDivisionError) as exc:
        cli.exit(2,f"Цепь не принята: {exc}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
