# КАРТА ФАЙЛОВ PeopleDB
# =====================
# Правило: 1 функция = 1 файл. Имя файла = имя функции.
# Запуск только через: python3 run.py

## Корень
- run.py                 — ЗАПУСК программы
- config.py              — настройки (порт, пути, лимиты)
- requirements.txt       — зависимости Python
- README.md              — краткая инструкция
- FILES.md               — эта карта
- database.py            — мост к modules/db (не править логику здесь)
- parser.py              — мост к modules/parser
- app.py                 — мост к modules/web

## Данные (создаются сами)
- data/people.db         — база SQLite
- data/uploads/          — фото / голос / видео
- data/backups/          — резервные копии

## Интерфейс
- templates/index.html   — главная страница
- templates/person.html  — карточка контакта
- static/css/style.css   — стили
- static/js/app.js       — JS главной
- static/js/person.js    — JS карточки

## modules/db/ — База данных
- ensure_dirs.py           — создать папки
- get_connection.py        — соединение с SQLite
- migrate_legacy_db.py     — перенос старой БД
- init_db.py               — создать таблицы
- normalize_phone.py       — нормализация телефона
- get_or_create_person.py  — найти/создать контакт
- get_all_people.py        — список контактов
- get_person.py            — один контакт полностью
- update_person.py         — изменить контакт
- delete_person.py         — удалить контакт
- add_record.py            — добавить запись
- update_record.py         — изменить запись
- delete_record.py         — удалить запись
- add_media.py             — запись о медиа в БД
- delete_media.py          — удалить медиа
- get_all_tags.py          — список тегов
- create_tag.py            — создать тег
- delete_tag.py            — удалить тег
- get_person_tags.py       — теги контакта
- set_person_tags.py       — назначить теги
- get_stats.py             — счётчики
- get_export_rows.py       — данные для экспорта
- backup_database.py       — backup БД

## modules/parser/ — Разбор текста
- patterns.py              — regex и словари (шаблоны)
- phone_from_match.py      — телефон из regex
- extract_phones.py        — найти телефоны
- extract_date.py          — найти дату
- extract_time.py          — найти время
- extract_email.py         — найти email
- extract_name.py          — найти имя
- detect_category.py       — категория записи
- clean_text.py            — очистить текст
- split_blocks.py          — разбить на блоки
- parse_block.py           — разобрать один блок
- import_text.py           — импорт в базу

## modules/web/ — Веб и API
- create_app.py            — создать Flask-приложение
- register_routes.py       — подключить все URL
- allowed_file.py          — проверка формата файла
- export_headers.py        — заголовки экспорта
- routes/page_index.py     — страница /
- routes/page_person.py    — страница /person/<id>
- routes/api_health.py     — /api/health
- routes/api_stats.py      — /api/stats
- routes/api_people_list.py
- routes/api_people_get.py
- routes/api_people_create.py
- routes/api_people_update.py
- routes/api_people_delete.py
- routes/api_record_add.py
- routes/api_record_update.py
- routes/api_record_delete.py
- routes/api_import.py
- routes/api_preview.py
- routes/api_tags_list.py
- routes/api_tags_create.py
- routes/api_tags_delete.py
- routes/api_backup.py
- routes/api_export.py
- routes/api_media_upload.py
- routes/api_media_delete.py
- routes/serve_upload.py

## modules/startup/ — Запуск
- ensure_packages.py       — установка pip-пакетов
- parse_args.py            — аргументы CLI
- open_browser.py          — открыть браузер
- print_banner.py          — баннер в терминале
- start_server.py          — старт сервера

## Как править самому
1. Хочу лучше искать телефоны → modules/parser/patterns.py и extract_phones.py
2. Хочу другую БД-логику контакта → modules/db/get_or_create_person.py
3. Хочу новый API → новый файл в modules/web/routes/ + строка в register_routes.py
4. Хочу сменить порт по умолчанию → config.py
