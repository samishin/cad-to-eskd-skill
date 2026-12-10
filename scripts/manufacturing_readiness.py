"""Чек-лист для нормоконтроля, не полномочие на выпуск КД."""
import argparse
import json
from pathlib import Path

PROCESSES_WITH_30893_1={"machining","sheet_forming"}

def review(basis,evidence):
    dims={r["id"] for r in basis["constraints"]}
    rows=[]
    def gap(id,label,status,**data):
        rows.append({"id":id,"title":label,"status":status,**data})
    gap("nominal_geometry","Номинальная геометрия","verified_subset" if len(dims)==10 else "missing",
        verified_linear_dimensions=len(dims),limit="Только данный учебный кронштейн и его подтверждённая топология.")
    explicit=evidence.get("dimension_tolerances",{})
    if set(explicit)-dims:
        raise ValueError("Введены допуски для неизвестных размеров этой детали.")
    explicit_ids={name for name,r in explicit.items() if isinstance(r,dict) and
                  isinstance(r.get("source"),str) and r["source"].strip() and
                  type(r.get("min_mm")) in (float,int) and type(r.get("max_mm")) in (float,int) and
                  r["min_mm"]<=r["max_mm"]}
    process=evidence.get("process","unknown")
    general=evidence.get("general_tolerance")
    candidate=set()
    rejected=None
    if general:
        if general.get("standard")=="ГОСТ 30893.1-2002":
            if process not in PROCESSES_WITH_30893_1:
                rejected="Не подтверждена область применения ГОСТ 30893.1-2002 для выбранного изготовления."
            elif general.get("class") not in {"f","m","c","v"} or not general.get("source"):
                rejected="Нет подтверждённого класса общих допусков или ссылки на КД."
            else:
                ranges=general.get("covered_dimensions",[])
                if not isinstance(ranges,list) or set(ranges)-dims:
                    raise ValueError("Список размеров для общего допуска не соответствует комплекту.")
                candidate=set(ranges)-explicit_ids
        else:
            rejected="В этом профиле другой общий стандарт не подтверждён."
    gap("linear_tolerances","Предельные отклонения рабочих размеров",
        "review_required" if explicit_ids|candidate==dims else "missing",
        individually_documented=sorted(explicit_ids),possible_general_coverage=sorted(candidate),
        missing=sorted(dims-(explicit_ids|candidate)),reason=rejected,
        limit="Даже заявление об общем классе не подтверждает, что покрытие и численные пределы проверены.")
    for key,label in (
        ("material","Материал, документ и требуемое состояние"),
        ("surface_finish","Шероховатость и нормируемые поверхности"),
        ("geometry_tolerances","Функциональные базы и геометрические допуски"),
        ("technical_requirements","Технические требования, включая нужные покрытия или обработку"),
        ("inspection","Контролируемые параметры, метод и критерии приёмки"),
        ("approval","Утверждение КД и нормоконтроль"),
    ):
        source=evidence.get(key)
        gap(key,label,"review_required" if source else "missing",claimed_source=source)
    return {"profile":"reference_rib_dimension_basis","release_allowed":False,"status":"blocked",
            "checks":rows,"scope_warning":"Проверяется учебный профиль. Отметки в JSON не заменяют подтверждение инженером и выпуск."}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("basis",type=Path);cli.add_argument("evidence",type=Path)
    p=cli.parse_args()
    a,b=(json.loads(f.read_text(encoding="utf-8")) for f in (p.basis,p.evidence))
    print(json.dumps(review(a,b),ensure_ascii=False,indent=2,allow_nan=False))
