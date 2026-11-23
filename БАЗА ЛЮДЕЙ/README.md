# PeopleDB

Локальная база контактов. Запуск одним файлом.

## Запуск

```bash
python3 run.py
```

Браузер: http://127.0.0.1:5000

## Импорт контактов с телефона

### Android (через ADB)

1. Установите ADB:
   ```bash
   sudo apt install android-tools-adb  # Kali/Debian
   sudo apt install adb               # Ubuntu
   ```

2. Включите отладку USB на телефоне:
   - Настройки → О телефоне → Сведения о телефоне → 7 раз нажать "Номер сборки"
   - Включить "Отладка по USB"

3. Запустите скрипт:
   ```bash
   ./scripts/export_android_contacts.sh
   ```

4. Загрузите файл `contacts_from_phone.vcf` в PeopleDB → Импорт текста → Импорт VCF

### iPhone

1. Откройте iCloud → Контакты
2. Нажмите "Выбрать все" → "Экспорт vCard"
3. Загрузите .vcf файл в PeopleDB

### Google Contacts

1. Откройте https://contacts.google.com
2. Выберите контакты → "Экспорт" → vCard формат
3. Загрузите .vcf файл в PeopleDB

## Где что лежит

**Читайте файл `FILES.md`** — там полная карта: какой файл за что отвечает.

Кратко:

|| Папка | Назначение |
||-------|------------|
|| `modules/db/` | База данных (1 функция = 1 файл) |
|| `modules/parser/` | Разбор текста |
|| `modules/web/routes/` | API и страницы |
|| `modules/startup/` | Запуск |
|| `config.py` | Настройки |
|| `data/` | База, медиа, backup |
|| `templates/` + `static/` | Интерфейс |

## Примеры правок

- Лучше искать телефоны → `modules/parser/patterns.py`
- Логика контакта → `modules/db/get_or_create_person.py`
- Новый API → новый файл в `modules/web/routes/` + строка в `register_routes.py`
