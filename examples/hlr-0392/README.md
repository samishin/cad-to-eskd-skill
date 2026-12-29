# СПУРВ.0392 — образец учебный с двумя перекрещёнными планками

Оригинальный гражданский нефункциональный учебный образец. Один сборочный STEP/XCAF, один A1 сборочный лист, две фактические связанные деталировки A2 и отдельная A4 спецификация, два CSV. Два самостоятельных определения, два именованных вхождения, встречные комплементарные выемки. Геометрическое касание не означает функциональную посадку или способ соединения.

```sh
python geometry.py
python drawing.py
python check.py --light
python check.py
python address_dimension_proof.py
```

CadQuery/OCP XCAF, Python, ReportLab, PyMuPDF, NumPy, fontTools, osifont-italic. Независимые геометрические и физические проверки, действительные номинальные контакты, реальные разрезы и позиционные адреса, отрицательные мутации и exact PDF/CSV replay. Не выпуск КД, не универсальный генератор, не полный нормоконтроль или нативный КОМПАС/CDW.

Integration: `check_model(step)->d,g,m`; `check_pdf(pdf,d,g)`; `check_spec(spec,cc,oc)`; `check_detail_model(step,d,i)->s,gs`; `check_detail_pdf(pdf,s,gs,i)`; `render(step,pdf)`; `detail_render(step,pdf,i)`; `specification/spec_csv/occurrences_csv`. Связанные деталировки не дополнительные строки корпуса 500.
