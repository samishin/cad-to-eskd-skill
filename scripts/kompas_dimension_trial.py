"""Оракул опыта «одна правка за раз»; не запускает КОМПАС."""
TARGET_GEOMETRY={"base":[8000,8000],"only_a":[8400,8000],"only_b":[8000,8600]}
CASES=tuple(TARGET_GEOMETRY)


def evaluate(report):
    """Все номиналы в мкм; PDF читать с конкретной выноски, а не со страницы в целом."""
    def result(status, **extra):
        return {"result":status,"manufacturing_release_allowed":False,**extra}

    if not isinstance(report,dict):
        raise ValueError("Ожидается объект наблюдений.")
    source=report.get("source")
    if source not in ("simulation","kompas_operator"):
        return result("not_verified",reason="evidence_source")
    if source=="kompas_operator" and not report.get("kompas_build"):
        return result("not_verified",reason="kompas_build")
    cases=report.get("cases")
    if not isinstance(cases,dict) or set(cases)!=set(CASES):
        return result("not_verified",reason="three_independent_copies")
    for name in CASES:
        case=cases[name]
        if not isinstance(case,dict):
            raise ValueError("Ожидается объект отдельной пробы.")
        if case.get("reopened") is not True:
            return result("not_verified",reason="reopened",case=name)
        dims=case.get("cad_ab_um")
        if (not isinstance(dims,list) or any(type(v) is not int for v in dims)
                or dims!=TARGET_GEOMETRY[name]):
            return result("not_verified",reason="isolated_change_not_demonstrated",case=name)
        if case.get("pdf_visible") is not True or type(case.get("pdf_um")) is not int:
            return result("not_verified",reason="visible_target_in_pdf",case=name)
        if source=="kompas_operator" and any(not case.get(k) for k in ("native_ref","pdf_ref")):
            return result("not_verified",reason="source_files",case=name)
    values=[cases[n]["pdf_um"] for n in CASES]
    support=[cases[n].get("support") for n in CASES]
    auto=[cases[n].get("auto") for n in CASES]
    extra={"source":source,"pdf_um":values,"support":support,"auto":auto}
    kinds=[cases[n].get("object_kind") for n in CASES]
    if support==["none"]*3 and auto==[True]*3 and kinds==["dimension"]*3:
        if values==[8000]*3:
            return result("coordinate_auto_without_model_support",object_kind=kinds,**extra)
        return result("inconsistent_response",object_kind=kinds,**extra)
    if (values==[8000]*3 and support==["none"]*3 and auto==[None]*3
            and kinds in ([None]*3,["text"]*3)):
        return result("static_not_associative",**extra)
    if any(s not in ("A","B") or type(a) is not bool for s,a in zip(support,auto)):
        return result("not_verified",reason="support_or_auto_unknown",**extra)
    if support==["A"]*3 and auto==[True]*3 and values==[8000,8400,8000]:
        return result("expected_auto_response",**extra)
    if support==["B"]*3 and auto==[True]*3 and values==[8000,8000,8600]:
        return result("wrong_auto_support",**extra)
    if support==["A"]*3 and auto==[False]*3 and values==[8000]*3:
        return result("manual_nominal",**extra)
    return result("inconsistent_response",**extra)


if __name__=="__main__":
    import argparse
    import json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("observations",type=Path)
    try:
        r=evaluate(json.loads(p.parse_args().observations.read_text(encoding="utf-8")))
    except (ValueError,OSError) as exc:
        p.exit(2,f"Ошибка исходных данных: {exc}\n")
    print(json.dumps(r,ensure_ascii=False))
    raise SystemExit({"expected_auto_response":0,"not_verified":2}.get(r["result"],1))
