"""Сверка адресов признаков и связей между ведомостью, STEP и итоговым PDF."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

DIGEST = re.compile(r"[0-9a-f]{64}")
STATUSES = {"pass", "fail", "unknown", "manual"}


def named(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def entries(report, key):
    rows = report.get(key)
    if not isinstance(rows, list):
        raise ValueError(f"{key}: ожидается список записей.")
    result = {}
    for entry in rows:
        ident = entry.get("id") if isinstance(entry, dict) else None
        if not named(ident) or ident in result:
            raise ValueError(f"{key}: пустой или повторный идентификатор: {ident!r}.")
        result[ident] = entry
    return result


def compare(inventory, cad, pdf, *, step_sha256, pdf_sha256, requirements_sha256=None):
    """Проверяет согласованность уже полученных свидетельств, а не STEP/PDF."""
    sha_ok = all(isinstance(s, str) and DIGEST.fullmatch(s) for s in (step_sha256, pdf_sha256))
    revision = inventory.get("revision")
    if not sha_ok or not named(revision):
        raise ValueError("Нет проверяемой ревизии или SHA-256 исходных файлов.")
    if any((p.get("revision"), p.get("step_sha256")) != (revision, step_sha256)
           for p in (inventory, cad, pdf)) or pdf.get("pdf_sha256") != pdf_sha256:
        raise ValueError("Ревизия или байты STEP/PDF не соответствуют протоколам.")
    reports = (("inventory", inventory), ("step", cad), ("pdf", pdf))
    blockers = []
    if requirements_sha256 is None:
        blockers.append({"id": "requirements", "reason": "requirements_file_missing"})
    elif not isinstance(requirements_sha256, str) or not DIGEST.fullmatch(requirements_sha256):
        raise ValueError("Некорректная контрольная сумма паспорта требований.")
    for layer, r in reports:
        seen = r.get("requirements_sha256")
        if seen is None:
            blockers.append({"id": "requirements", "layer": layer, "reason": "requirements_link_missing"})
        elif (not isinstance(seen, str) or not DIGEST.fullmatch(seen)
              or requirements_sha256 is not None and seen != requirements_sha256):
            raise ValueError(f"{layer}: протокол не относится к поданному паспорту требований.")
    features = entries(inventory, "features")
    relations = entries(inventory, "relations")
    if features.keys() & relations.keys():
        raise ValueError("Признак и связь используют один идентификатор.")
    models = {}
    if not features or inventory.get("features_reviewed") is not True:
        blockers.append({"id": "inventory", "reason": "feature_inventory_not_confirmed"})
    if inventory.get("relations_reviewed") is not True:
        blockers.append({"id": "inventory", "reason": "relation_inventory_not_confirmed"})
    for ident, f in features.items():
        kind = f.get("kind")
        if kind is None:
            blockers.append({"id": ident, "reason": "unidentified_feature"})
        elif not named(kind):
            raise ValueError(f"{ident}: некорректный вид признака.")
        models[ident] = (kind, (ident,))
    for ident, v in relations.items():
        members = v.get("members")
        if (not named(v.get("kind")) or not isinstance(members, list) or len(members) < 2
                or any(not named(m) or m not in features for m in members)
                or len(members) != len(set(members))):
            raise ValueError(f"{ident}: связь должна ссылаться на разные известные признаки.")
        # Порядок значим, например база → зависимый элемент или вход → выход.
        models[ident] = (v["kind"], tuple(members))
    for layer, report in (("step", cad), ("pdf", pdf)):
        checks = entries(report, "checks")
        for extra in sorted(checks.keys() - models.keys()):
            blockers.append({"id": extra, "layer": layer, "reason": "unexpected_observation"})
        for ident, target in models.items():
            row = checks.get(ident)
            if row is None:
                reason = "missing_observation"
            elif not isinstance(row.get("members"), list) or (row.get("kind"), tuple(row["members"])) != target:
                reason = "wrong_target"
            elif row.get("status") not in STATUSES:
                raise ValueError(f"{ident}: неизвестный статус проверки {layer}.")
            elif row["status"] != "pass":
                reason = row["status"]
            elif not named(row.get("evidence")):
                reason = "missing_evidence"
            else:
                continue
            blockers.append({"id": ident, "layer": layer, "reason": reason})
    return {"result": "manual" if blockers else "declared_inventory_checked",
            "features": len(features), "relations": len(relations), "blockers": blockers,
            "release_allowed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inventory", "cad_report", "pdf_report", "step", "pdf"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--requirements", type=Path,
                        help="Паспорт требований, по которому выполнены проверки.")
    p = parser.parse_args()
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    try:
        result = compare(*(json.loads(path.read_text(encoding="utf-8"))
                           for path in (p.inventory, p.cad_report, p.pdf_report)),
                         step_sha256=digest(p.step), pdf_sha256=digest(p.pdf),
                         requirements_sha256=digest(p.requirements) if p.requirements else None)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["blockers"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
