# СПУРВ.0382 — образец учебный с двумя одинаковыми угловыми вкладышами

Оригинальный учебный гражданский образец. Один реальный STEP/XCAF, один сборочный A1, две действительные связанные деталировки A2 и отдельная A4 спецификация формы2, два CSV. Два независимо именованных вхождения одной несимметричной детали P2 с поворотами 0°/90°, действительные номинальные контакты по шести сторонам и дну, независимые глухие отверстия. Не рабочее изделие, не назначены нагрузки, посадки, соединение, материал, шероховатость, допуски и технология.

```sh
python geometry.py
python drawing.py
python check.py --light
python check.py
python address_trap_proof.py
```

CadQuery/OCP XCAF, Python, ReportLab, PyMuPDF, NumPy, fontTools, osifont-italic. Фактические адреса вхождений и определений, реальные rigid transforms, независимые контактные площади, BRep и локальная деталировка; действительные полные разрезы и физические векторы/штриховка/стрелки/глифы; негативные мутации и точный повтор PDF/CSV. Не универсальный CAD генератор, не полный нормоконтроль, не нативный КОМПАС/CDW.

Integration: `check_model(step)->d,g,m`; `check_pdf(pdf,d,g)`; `check_spec(spec,cc,oc)`; `check_detail_model(step,d,i)->s,gs`; `check_detail_pdf(pdf,s,gs,i)`; `render(step,pdf)`; `detail_render(step,pdf,i)`; `specification/spec_csv/occurrences_csv`. Общий корпус/реестр не изменены.
