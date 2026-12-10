# Внешний эталон: моторный шкив ODRI

[Чертёж A4](https://github.com/open-dynamic-robot-initiative/open_robot_actuator_hardware/blob/66af1522b4fba0ec4a1d7790e66f5e4652208d30/mechanics/actuator_module_v1/drawings/motor_pulley_at3_t10.PDF) · [STEP](https://github.com/open-dynamic-robot-initiative/open_robot_actuator_hardware/blob/66af1522b4fba0ec4a1d7790e66f5e4652208d30/mechanics/actuator_module_v1/step_files/transmission_pulley_at3_t10_motor.STEP) · [Описание обработки](https://github.com/open-dynamic-robot-initiative/open_robot_actuator_hardware/blob/66af1522b4fba0ec4a1d7790e66f5e4652208d30/mechanics/actuator_module_v1/details/details_machined_parts.md) · [Лицензия источника](https://github.com/open-dynamic-robot-initiative/open_robot_actuator_hardware/blob/66af1522b4fba0ec4a1d7790e66f5e4652208d30/LICENSE).

Сохраните исходники по ссылкам отдельно и проверьте локально:

```bash
/usr/bin/python3 tests/odri_pulley_holdout.py pulley.step pulley.pdf --freecad-lib /usr/lib/freecad/lib
```

Сценарий требует FreeCAD и Poppler, принимает только пару с закреплёнными SHA-256 и ничего не скачивает. STEP импортируется как одно валидное тело. Сверены шесть номиналов: отверстие Ø4, вершины Ø9,14 по десяти цилиндрическим участкам, осевая ширина 6,70, 7,14 между противоположными плоскостями впадин, угловой шаг 36° и двадцать скруглений R0,50. В чертеже есть размер 7,14 со знаком диаметра, но цилиндра Ø7,14 в теле нет. Измерение только по вершинам B-rep также не восстанавливает наружный Ø9,14.

На отрендеренном A4 выносной элемент зуба действительно имеет подпись 20:1. Отверстие Ø4 H7 задаёт базу A; две отдельные рамки с ⌀0,02 и A графически привязаны к размерам 9,14 и 7,14, а не к отверстию. Это ручное наблюдение по PDF: командный тест не проверяет поле допуска, рамки, фаски, весь профиль или соответствие ЕСКД. Автор описывает AT3 как модифицированный; совпадение названия не разрешает заменить профиль типовым. Проба проволочной ЭЭО не подтверждает выбор серийной технологии или назначение шероховатости.

STEP экспортирован раньше даты чертежа; равенство ревизий не подтверждено. Это внешняя пара для проверки интерпретации геометрии, не рабочая КД и не лист из 500. Исходные файлы в репозиторий скилла не включены.
