"""Проверка заявленного происхождения пары контрольный чертёж/STEP."""
from hashlib import file_digest
import json
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_pair(manifest, step, drawing):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("Нужен паспорт пары схемы 1")
    report = {}
    for key, file in (("drawing", drawing), ("step", step)):
        entry = data.get(key)
        if not isinstance(entry, dict):
            raise ValueError(f"{key}: нет подтверждённого описания файла")
        for field in ("part", "revision", "execution", "variant"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip() or value != value.strip() or value.casefold() in {"unknown", "неизвестно", "?"}:
                raise ValueError(f"{key}: не подтверждено поле {field}")
        if entry.get("sha256") != digest(file):
            raise ValueError(f"{key}: SHA-256 не совпадает с паспортом пары")
        report[key] = entry
    for field in ("part", "revision", "execution", "variant"):
        if report["step"][field] != report["drawing"][field]:
            raise ValueError(f"STEP и чертёж не совпадают по полю {field}")
    state = report["step"].get("state")
    if state in ("midpoint", "upper", "lower", "custom"):
        raise ValueError(f"STEP пересчитан ({state}); не использовать его для номинальных размеров")
    if state != "nominal":
        raise ValueError("Состояние геометрии STEP не подтверждено; номиналы не проверены")
    evidence = data.get("export_evidence")
    if not isinstance(evidence, str) or not evidence.strip() or evidence.strip().casefold() in {"unknown", "неизвестно", "?"}:
        raise ValueError("Не указан источник сведений о настройках экспорта")
    # Паспорт фиксирует заявление, не удостоверяет автора и не сверяет размеры чертежа.
    return "declared_nominal_pair"
