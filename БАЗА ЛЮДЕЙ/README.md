# PeopleDB

Локальная база людей и контактов.

## Запуск PeopleDB

```bash
python3 run.py
```

По умолчанию интерфейс: http://127.0.0.1:5000

## Автоматическая установка ERRORoX Contacts и синхронизация Android

На Kali/Linux нужны JDK 17+, Android SDK Platform 35, Gradle 8.9+ и ADB. Установите системные инструменты:

```bash
sudo apt update
sudo apt install android-tools-adb curl default-jdk
```

Установите совместимый Gradle 8.9 или новее и Android SDK Platform 35. Затем включите на каждом телефоне «Для разработчиков» → «Отладка по USB», подключите кабель и подтвердите RSA-ключ ноутбука.

Запустите PeopleDB, а затем из корня репозитория:

```bash
bash "БАЗА ЛЮДЕЙ/scripts/watch_android_contacts.sh"
```

Watcher сам соберёт debug APK при отсутствии/изменении исходников, установит его на каждое новое авторизованное ADB-устройство, откроет приложение и дождётся разрешения на контакты. Все подключённые устройства обнаруживаются по отдельным ADB serial ID; они обрабатываются по очереди, а не параллельно.

### Автозапуск watcher при входе в Linux

Чтобы не запускать watcher вручную после каждого входа в систему:

```bash
bash "БАЗА ЛЮДЕЙ/scripts/install_android_contact_service.sh"
```

Проверить состояние и логи:

```bash
systemctl --user status errorox-android-contacts.service
journalctl --user -u errorox-android-contacts.service -f
```

Отключить автозапуск:

```bash
systemctl --user disable --now errorox-android-contacts.service
```

Сервис запускается от текущего пользователя и использует его ADB-ключи. PeopleDB должна быть запущена отдельно; если API временно недоступен, watcher повторит попытку.

При первом подключении каждого телефона необходимо вручную подтвердить USB-отладку и разрешить ERRORoX Contacts доступ к контактам. Это обязательные меры безопасности Android. После этого переподключение распознаётся автоматически.

По умолчанию используется API `http://127.0.0.1:5000/api/import/vcf`. Для другого адреса задайте `PEOPLEDB_URL` перед запуском watcher.

Подробности: `android-companion/README.md`.
