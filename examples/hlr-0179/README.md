# СПУРВ.0179
Учебный гражданский фасонный сектор с семью неэвольвентными зубьями, не КД для производства и не расчёт передачи. См. profile.md и requirements.json. Не утверждены материал, сопряжения, посадки и технология. Нативный КОМПАС/CDW не проверены.
Генерация:
```sh
python3 geometry.py
python3 drawing.py
python3 check.py
```
Требуются CADQuery/OCP, NumPy, PyMuPDF, ReportLab, fontTools и osifont-italic, общие section_geometry.py, centerlines.py и roughness_symbol.py. Checker проверяет геометрию, наклонный разрез, стрелки, центры, размеры, адреса, таблицы и локальную шероховатость. Подготовлены 17 STEP и 28 PDF мутаций, результат полного теста записывается только после полного прогона.
