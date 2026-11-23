#!/bin/bash
# Скрипт для извлечения контактов с Android устройства через ADB
# Требует: adb, установленный на компьютере

echo "PeopleDB: Извлечение контактов с Android"
echo "============================================"
echo ""

# Проверка ADB
if ! command -v adb &> /dev/null; then
    echo "Ошибка: ADB не найден"
    echo "Установите adb:"
    echo "  Kali/Debian: sudo apt install android-tools-adb"
    echo "  Ubuntu: sudo apt install adb"
    echo "  Или скачайте с https://developer.android.com/studio/releases"
    exit 1
fi

# Проверка подключения устройства
DEVICES=$(adb devices | grep -v "List" | grep -v "^$")
if [ -z "$DEVICES" ]; then
    echo "Ошибка: Устройство не подключено"
    echo "Подключите Android телефон по USB и включите отладку USB"
    exit 1
fi

echo "Найдено устройств:"
echo "$DEVICES"
echo ""

# Извлечение контактов
echo "Извлекаю контакты..."
adb shell content query --uri content://com.android.contacts/contacts > /tmp/contacts_query.txt 2>/dev/null

# Экспорт в VCF
echo "Экспортирую в VCF формат..."
adb shell content export --uri content://com.android.contacts/contacts > /tmp/contacts.vcf 2>/dev/null

if [ -f /tmp/contacts.vcf ] && [ -s /tmp/contacts.vcf ]; then
    cp /tmp/contacts.vcf "./contacts_from_phone.vcf"
    echo "✓ Готово! Файл сохранен: contacts_from_phone.vcf"
    echo "Загрузите его в PeopleDB через 'Импорт VCF'"
else
    echo "Ошибка: Не удалось экспортировать контакты"
    echo "Возможные причины:"
    echo "  - На телефоне нет контактов"
    echo "  - Нет прав доступа к контактам"
    echo "  - Требуется подтверждение на телефоне"
fi

# Очистка
rm -f /tmp/contacts_query.txt /tmp/contacts.vcf
