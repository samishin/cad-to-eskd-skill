# СПУРВ.0183
Учебный гражданский стакан с наклонным открытым торцом, ступенчатой полостью, продольным неосесимметричным каналом и двумя независимыми глухими отверстиями. См. profile.md и requirements.json. Не производственная КД; материал и посадки неизвестны, расчёты отсутствуют. Нативный КОМПАС/CDW не проверены.
Генерация:
```sh
python3 geometry.py
python3 drawing.py
python3 check.py
```
Требуются CADQuery/OCP, SciPy, NumPy, PyMuPDF, ReportLab, fontTools и osifont-italic, общие section_geometry.py, centerlines.py и roughness_symbol.py. Checker проверяет BRep, реальные геометрические контуры и 3 разреза; 19 STEP и 31 PDF мутаций, включая исходный сырой многоугольный HLR. Результат полного теста записывается только после полного прогона.
