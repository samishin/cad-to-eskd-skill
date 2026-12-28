# СПУРВ.0109

Учебный CAD→чертёж гражданского приборного корпуса с наклонным слепым карманом. `SPURV-0109.step`, `SPURV-0109.pdf` — номинальная пара. `geometry.py`, `drawing.py`, `check.py` — самостоятельный генератор детального листа и регрессии. `requirements.json`, `corpus-passport.json` — учебные исходные данные и привязка. `profile.md` — нормативный профиль и ограничения. `report.json` — результаты независимого чтения STEP и реального PDF. `render.png` — визуальная проверка.

`python check.py` (CadQuery/OCP, ReportLab, PyMuPDF, fontTools, osifont-italic.ttf; версии в requirements.txt). Публичные Python-функции профиля `check_model(step)->solid, geometry_report` и `check_pdf(pdf, solid, geometry_report)->pdf_report`. Для повторного построения `python geometry.py && python drawing.py && python check.py`; исходный STEP сохранять до регенерации, поскольку заголовок STEP содержит дату. PDF проверяется побайтно. Не для производства, не технологический процесс или расчёт прочности. 
