# СПУРВ.0131 — Заклёпка полупустотелая

Гражданская учебная ступенчатая заклёпка кожуха в номинальном состоянии до расклёпывания. Полноценная BRep-геометрия и один векторный А2; нет расчёта усилия, режимов формирования, прочности или пригодности.

- `requirements.json` — геометрия, подтверждённое авторское учебное назначение, допуски.
- `geometry.py` — реальные цилиндры, два тора, два конуса, сферический сегмент головки и полусферическое дно осевого отверстия.
- `drawing.py` — HLR вида и торцевого вида, действительный осевой разрез А-А, увеличенный элемент Б.
- `check.py` — независимое измерение поверхностей и объёма, позиции размеров и стрелок, физические буквы, контуры/штриховка и негативы.
- `profile.md` — нормативные основания и ограничения.
- `SPURV-0131.step`, `SPURV-0131.pdf` — артефакты.

В общей среде СПУРВ: Python, CadQuery/OCP, ReportLab, PyMuPDF, fontTools, osifont-italic, штатные scripts/section_geometry.py, scripts/centerlines.py, scripts/pdf_unilateral_deviation.py.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python geometry.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python drawing.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python check.py
```

Проверка должна завершиться успешно и привязать SHA к точным файлам. Не выдавать как готовую рабочую КД.
