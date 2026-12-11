# CAD → ЕСКД: скилл чертежей механообработки

Описание и маршруты запуска: [SKILL.md](SKILL.md). [Приёмка учебного корпуса](references/corpus-verify.md) повторяет сверку STEP, требований и финального PDF. Архив содержит собственные учебные примеры; сторонние модели и чертежи не включаются без разрешения на распространение. Выход не утверждён для производства.

```bash
python tests/linear_chain.py
python tests/corpus_registry.py
python scripts/verify_corpus.py --freecad-lib /usr/lib/freecad/lib
```

Сравнение архитектуры открытых CAD-скиллов: [обзор аналогов](references/cad-skill-benchmark.md).

Внешний эталон со сложным выносным элементом: [пара PDF/STEP на шкив ODRI](references/odri-pulley-holdout.md), вне счётчика корпуса.
