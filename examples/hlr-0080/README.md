# СПУРВ.0080
Учебная каретка с консольной осью и двумя подшипниками 201. STEP содержит шесть именованных экземпляров пяти позиций.
- SPURV-0080.step и SPURV-0080.pdf — учебный СБ A2.
- specification.pdf — отдельная спецификация A4 (не ещё один чертёж в корпусе).
- specification.csv — вспомогательная ведомость, не замена спецификации.
- requirements.json, corpus-passport.json — замороженные требования/адресат ревизии.
- geometry.py/drawing.py/check.py — сборка, оформление и проверка.
- profile.md — правила, нормативные ориентиры, ограничения.
Проверить: `python3 examples/hlr-0080/check.py`. Требуются CadQuery 2.7.0 / OCP, PyMuPDF, ReportLab, fontTools, osifont-italic.
Не для производства.
