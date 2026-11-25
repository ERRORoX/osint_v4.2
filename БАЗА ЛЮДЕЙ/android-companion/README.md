# ERRORoX Contacts (Android companion)

Небольшое приложение-компаньон для чтения контактов Android после явного разрешения владельца телефона.

## Сборка APK

Нужны JDK 17+ и Android SDK Platform 35, установленный Gradle 8.9+:

```bash
gradle assembleDebug
```

APK: `app/build/outputs/apk/debug/app-debug.apk`

Установить:

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell am start -n ru.errorox.contacts/.MainActivity
```

Один раз откройте приложение и разрешите доступ к контактам.

## Автоматическая синхронизация на Kali/Linux

1. Включите «Для разработчиков» → «Отладка по USB» на Android и подтвердите RSA-ключ ноутбука.
2. Установите `adb` и `curl` (`sudo apt install android-tools-adb curl`).
3. Запустите PeopleDB на `127.0.0.1:5000`.
4. Запустите из корня проекта `bash "БАЗА ЛЮДЕЙ/scripts/watch_android_contacts.sh"`.
5. При каждом новом подключении ADB-устройства скрипт вызовет приложение, получит контакты и отправит их прямо в API PeopleDB.

Синхронизация происходит при обнаружении нового подключения/переподключения. Это не извлекает данные скрытно: Android показывает системное разрешение, а ADB требует подтверждения доверия к компьютеру.
