# PeopleDB

Локальная база контактов. Запуск одним файлом.

## Запуск

```bash
python3 run.py
```

Браузер: http://127.0.0.1:5000

## Где что лежит

**Читайте файл `FILES.md`** — там полная карта: какой файл за что отвечает.

Кратко:

| Папка | Назначение |
|-------|------------|
| `modules/db/` | База данных (1 функция = 1 файл) |
| `modules/parser/` | Разбор текста |
| `modules/web/routes/` | API и страницы |
| `modules/startup/` | Запуск |
| `config.py` | Настройки |
| `data/` | База, медиа, backup |
| `templates/` + `static/` | Интерфейс |

## Примеры правок

- Лучше искать телефоны → `modules/parser/patterns.py`
- Логика контакта → `modules/db/get_or_create_person.py`
- Новый API → новый файл в `modules/web/routes/` + строка в `register_routes.py`
