# СПУРВ.0144 — Переходник кожуха

Гражданская учебная пассивная оснастка с действительным переходом круг—скруглённый прямоугольник; не проектирование давления, герметичности, потока или прочности. Один STEP и один А2.

- `requirements.json` — геометрия, авторские учебные размеры и отклонения.
- `geometry.py` — реальный OCCT ruled loft: наружный и внутренний переходы между круглым и скруглённым прямоугольным профилями; прямые участки, фланец, три отверстия и капсульный паз.
- `drawing.py` — два истинных HLR-вида и два действительных разреза; однолистовой векторный А2.
- `check.py` — независимое измерение истинных сечений, линейная интерполяция точек перехода, численная проверка объёма, адресность размеров/стрелок, штриховок.
- `profile.md` — источники, ограничения.

В общей среде СПУРВ: Python, CadQuery/OCP, ReportLab, PyMuPDF, fontTools, osifont-italic, штатные scripts/section_geometry.py, scripts/centerlines.py, scripts/pdf_unilateral_deviation.py.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python geometry.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python drawing.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python check.py
```

Не выпускать в производство без утверждённого задания и независимого нормоконтроля.
