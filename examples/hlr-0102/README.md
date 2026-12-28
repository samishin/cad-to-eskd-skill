# СПУРВ.0102

Учебный CAD→чертёж гражданского переходного фланца с независимыми осями и эксцентричным выступом. `SPURV-0102.step`, `SPURV-0102.pdf` — номинальная пара. `geometry.py`, `drawing.py`, `check.py` — самостоятельный генератор детального листа и регрессии. `requirements.json`, `corpus-passport.json` — учебные исходные данные и привязка. `profile.md` — нормативный профиль и ограничения. `report.json` — результаты независимого чтения STEP и реального PDF. `render.png` — визуальная проверка.

`python check.py` (CadQuery/OCP, ReportLab, PyMuPDF, fontTools, osifont-italic.ttf; версии в requirements.txt). Для повторного построения `python geometry.py && python drawing.py && python check.py`; исходный STEP сохранять до регенерации, поскольку заголовок STEP содержит дату. PDF проверяется побайтно. Не для производства, не стандартное изделие, не расчёт прочности или технологичности. 
