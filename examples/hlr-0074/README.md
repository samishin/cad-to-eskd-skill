# СПУРВ.0074
Учебный сборочный лист и отдельная спецификация. STEP содержит шесть именованных экземпляров четырёх позиций.
- SPURV-0074.step и SPURV-0074.pdf — учебный СБ A2.
- specification.pdf — отдельная спецификация A4 (не ещё один чертёж в корпусе).
- specification.csv — вспомогательная ведомость, не замена спецификации.
- requirements.json, corpus-passport.json — замороженные требования/адресат ревизии.
- geometry.py/drawing.py/check.py — сборка, оформление и проверка.
- profile.md — правила, нормативные ориентиры, ограничения.
Проверить: `python3 examples/hlr-0074/check.py`. Требуются CadQuery 2.7.0 / OCP, PyMuPDF, ReportLab, fontTools, osifont-italic.
Не для производства.
