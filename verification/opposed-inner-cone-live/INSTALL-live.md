# Overlay живого профиля opposed_inner_cone_spindle
Это отдельный пакет обновления для актуального восстановленного базового комплекта preview26-corrected218; не заменяет весь репозиторий. Исходный зарегистрированный СПУРВ.0235 STEP/PDF не менять. Новые STEP/PDF в tests — проверочные живые случаи, не увеличивают счётчик учебных листов. Никакого рабочего выпуска.

1. Перенести новые файлы из `scripts/`, `references/`, `tests/opposed_inner_cone_live/`, `examples/hlr-0235/live-demo-requirements.json` в отдельную ветку/копию.
2. Применить по одному минимальные патчи из `integration/`: `patch -p1 --dry-run < ...`, затем `patch -p1 < ...`. Они подготовлены именно для preview26, включая обязательный общий `form1-aux-review.json` и его повторную физическую проверку. Не копировать старый целиком spurv.py: другие профили остаются как в базе.
3. Проверить `python scripts/spurv.py profiles`, `python scripts/spurv.py demo --profile opposed_inner_cone_spindle --out <new-folder>`, `python scripts/spurv.py verify <new-folder>`.
4. С корня: `PYTHONPATH=scripts python tests/opposed_inner_cone_live/test_opposed_inner_live.py`, затем `PYTHONPATH=scripts python tests/opposed_inner_cone_live/test_extra_root.py`. Тесты требуют штатного CAD/PDF окружения. Проверены novel и boundary, точный исходный 0235 demo, негативы и ручная ветка; отдельные протоколы в verification.
5. Если другие ветки уже изменили общие CLI/маршруты, разрешить конфликт по смыслу, не перезаписывать изменения; повторить пользовательский CLI и регрессии.

Новый живой профиль ограничен указанной геометрией. Материал, Ra, допуски, посадки и иные требования не выводятся из STEP.
