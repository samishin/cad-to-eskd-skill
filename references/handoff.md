# Как проверить и передать скилл

Для проверки сохранённых комплектов из папки скилла:

```bash
python3 scripts/check_bundle.py
```

Команда перепроверяет 34 файла пяти учебных образцов. Она сопоставляет STEP с требованиями и выходами, проверяет сохранённый контейнер FCStd, заново читает PDF независимыми аудиторами и проверяет три блокировки производственного выпуска. Дата эталона — 10.12.2026. С `--as-of YYYY-MM-DD` проверка откажется подтверждать комплект, если редакция стандартов не совпала с реализованной методикой.

Нужны Python 3.11+, PyMuPDF и Poppler: `pdftotext`, `pdftoppm`, `pdftocairo` в PATH. Для этого аудита не требуются FreeCAD, модель ИИ, интернет или GUI. Перестроение и повторный импорт — другой маршрут, с FreeCAD и зависимостями профиля. SHA-256 подтверждает совпадение файлов, а не личность издателя. Для проверки подмен добавь `--negative`.

## Запуск из другого проекта Codex

Помести полный пакет в `.agents/skills/spurv-cad-to-eskd/` проекта: на этом уровне должен лежать `SKILL.md`, рядом `agents/`, `references/`, `scripts/`, `examples/`, `tests/` и другие каталоги пакета. Не оставляй лишний слой с именем ZIP или исходного репозитория. В Codex CLI проверь наличие скилла через `/skills`; явный вызов — `$spurv-cad-to-eskd`.

Из корня этого проекта, не меняя рабочую папку:

```bash
SKILL_ROOT="$PWD/.agents/skills/spurv-cad-to-eskd"
python3 "$SKILL_ROOT/scripts/profile_preflight.py" \
  plate solid rectangular_outline offset_counterbores stepped_cut through_hole blind_flat_hole
python3 "$SKILL_ROOT/scripts/check_bundle.py"
```

Первый вызов должен выбрать ограниченный `draft` с профилем `stepped_section`, ссылку `references/stepped-section.md`, отсутствие необработанных признаков и запрет выпуска. Второй показывает целостность пяти комплектов. `python3 tests/skill_portability.py` из исходного репозитория проверяет обнаружение скилла локальным Codex App Server и обе команды в чистом проекте Linux, а также отказ для неподдерживаемого признака. Запуск модели, интерактивный выбор скилла, macOS и Windows этим не подтверждены. Локальный аудит не делает облачный Codex офлайн-продуктом.

Передавай инженеру исходный STEP, файл требований, PDF, FCStd и протокол вместе, без подмены ревизии. Для незнакомой детали применяй отдельную инженерную проверку и заполняй пробелы, а не подгоняй эталон.

## Актуальный выпуск и проверка большого корпуса

`check_bundle.py` проверяет отдельный исторический комплект из пяти учебных образцов и его доказательства; не использовать его для подсчёта современного корпуса. Для текущей версии из чистой копии скилла:

```bash
python3 scripts/spurv.py doctor
python3 tests/user_entrypoint.py
python3 scripts/verify_corpus_parallel.py --freecad-lib /usr/lib/freecad/lib --jobs 3 > verification/full-corpus-current.json
python3 scripts/pdf_form1_normcheck.py . verification/stamp-current.json
python3 scripts/release_status.py --root . --verification verification/full-corpus-current.json --stamp-screen verification/stamp-current.json
```

Параллельная команда повторяет те же профильные проверки и сверяет исходные байты, а не только PDF. `release_status` отдельно сообщает профильные листы, замечания оформления, пустые обязательные реквизиты и статус ввода. Проверенный учебный выпуск скилла возможен при явно отмеченных нерешённых требованиях; рабочий документ и автоматический производственный выпуск — нет. Смотрите [RELEASE.md](../RELEASE.md) и актуальные отчёты, не подменяйте хеши или старые разметки новыми без повторного экспорта.
