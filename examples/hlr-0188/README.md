# СПУРВ.0188
Учебный гражданский палец с поперечным квадратным отверстием и независимым открытым пазом. Не производственная КД; резьба, материал и посадки неизвестны. Нативный КОМПАС/CDW не проверены. См. profile.md и requirements.json.
Генерация:
```sh
python3 geometry.py
python3 drawing.py
python3 check.py
```
Требуются CADQuery/OCP, SciPy, NumPy, PyMuPDF, ReportLab, fontTools и osifont-italic, общие section_geometry.py, centerlines.py и roughness_symbol.py. Checker проверяет BRep, геометрические контуры и 2 разреза; 18 STEP и 25 PDF подготовленных мутаций, результат полного теста записывается только после полного прогона.
