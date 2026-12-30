# СПУРВ · CAD → ЕСКД

Скилл для Codex и локальные инструменты для подготовки и проверки машиностроительных чертежей по STEP и подтверждённым требованиям ЕСКД.

**Preview** · Linux · Python 3.11+ · FreeCAD · [Некоммерческая лицензия](LICENSE)

## Возможности

- Анализ геометрии STEP, тел и состава сборок.
- Виды, разрезы, размеры, допуски, шероховатость и основная надпись для поддерживаемых профилей.
- Проверка PDF и учебные спецификации; выявление недостающих требований.

Скилл не назначает инженерные требования по внешнему виду модели. Универсальная генерация чертежей, нативный КОМПАС/CDW и производственная приёмка пока не подтверждены.

## Быстрый старт

Установите Python, FreeCAD, Poppler и зависимости по [инструкции](references/handoff.md). Распакуйте пакет в `.agents/skills/spurv-cad-to-eskd/` проекта и вызовите `$spurv-cad-to-eskd`.

Из каталога скилла:

```bash
python3 scripts/spurv.py doctor
python3 scripts/spurv.py profiles
python3 scripts/spurv.py demo --profile flange --out ./demo-flange
```

Для своей модели работайте вне репозитория:

```bash
python3 scripts/spurv.py inspect /path/to/part.step
python3 scripts/spurv.py prepare /path/to/part.step --profile flange
python3 scripts/spurv.py draw /path/to/part.step --profile flange \
  --requirements /path/to/requirements.json --out /path/to/result
```

Выберите поддерживаемый профиль по геометрии и подтвердите недостающие данные перед построением.

## Документация

- [Пример чертежа PDF](examples/back-counterbore/drawing.pdf) · [каталог примеров](docs/examples.md)
- [Инструкция скилла](SKILL.md) · [сценарии работы](references/user-workflow.md)
- [Проверки](docs/verification.md) · [ограничения](docs/quality-frontier.md) · [релизы](RELEASE.md)

## Лицензия и участие

Собственное ПО проекта и сопроводительные материалы, права на которые принадлежат лицензиару, предоставлены по [PolyForm Noncommercial 1.0.0](LICENSE). Коммерческое применение вне разрешений лицензии требует отдельного письменного соглашения с правообладателем. Это доступный исходный код, а не лицензия OSI open source. Сторонние материалы сохраняют свои условия: [NOTICE](NOTICE.md).

Изменения — через ветку и PR с тестами: [CONTRIBUTING](CONTRIBUTING.md). Не публикуйте клиентские чертежи, ключи и производственные данные: [SECURITY](SECURITY.md).
