# Внешние проверки Kinatric: крышка и зеркальные исполнения

Зафиксированный снимок: [Kinatric/d2w f8f5bfa](https://github.com/Kinatric/d2w/tree/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873). Лицензия и оговорки автора: [LICENSING.md](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/LICENSING.md). Оригиналы не входят в пакет.

| Имя для проверки | Оригинал |
|---|---|
| cap.step | [Крышка STEP](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/cad/D2W-Lower-Leg/D2W-02-07-Bearing-End-Cap.STEP) |
| cap.pdf | [Крышка PDF](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/cad/D2W-Lower-Leg/D2W-02-07-Bearing-End-Cap.pdf) |
| leg.step | [Оригинальное исполнение STEP](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/cad/D2W-Lower-Leg/D2W-02-05-Lower-Leg.STEP) |
| leg-mirror.step | [Зеркальное исполнение STEP](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/cad/D2W-Lower-Leg/Mirrored-D2W-02-05-Lower-Leg.STEP) |
| leg.pdf | [Указание на два исполнения в PDF](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/cad/D2W-Lower-Leg/D2W-02-05-Lower-Leg.pdf) |
| orders.xlsx | [Ведомость мехобработки XLSX](https://github.com/Kinatric/d2w/blob/f8f5bfa367d2c54e0b37fbbfbf164e19a5732873/cad/D2W-Machining-List.xlsx) |

/usr/bin/python3 scripts/kinatric_geometry.py СЫРЬЁ/cap.step СЫРЬЁ/leg.step СЫРЬЁ/leg-mirror.step --freecad-lib /usr/lib/freecad/lib > geometry.json

python tests/kinatric_pdf.py СЫРЬЁ geometry.json

Протокол: [evidence/kinatric-holdout.json](../evidence/kinatric-holdout.json), включая SHA-256 всех материалов. В этом эталоне 18 полуцилиндрических граней относятся к девяти осям. После группировки проверены полные стенки, проход через материал, девять видимых контуров на А4 и соединение полки выноски с одним из них. Толщина фланца 4,0 мм и протяжённость цилиндрической части 3,5 мм не равны технологической глубине сверления. Потеря THRU в PDF отклоняется. Материал крышки и количество проверены отдельно по XLSX, а не берутся из STEP.

Для пары деталей 475 вершин совпадают после отражения Z в исходных координатах, при прямом наложении совпадают лишь 114; после отражения булевы разности нулевые в данном ядре и допуске, хотя отчётные объёмы отличаются примерно на 0,005 мм³. Другие собственные жёсткие преобразования не перебирались. PDF и XLSX однозначно задают 2 + 2, а не 4 одной детали. Шлифование струёй и анодирование из ведомости не равны параметру Ra/Rz.

Это регрессии конкретного эталона, не универсальный распознаватель. Допуски GB/T не заменяются ГОСТ. Совпадает снимок репозитория, не удостоверена формальная ревизия КД; отдельный чертёж по ЕСКД не создан.
