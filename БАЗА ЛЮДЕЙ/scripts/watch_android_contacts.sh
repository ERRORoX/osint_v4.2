#!/usr/bin/env bash
# Автоматически устанавливает ERRORoX Contacts на новые ADB-устройства
# и синхронизирует контакты каждого телефона с локальной PeopleDB.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ANDROID_DIR="$ROOT/android-companion"
APK="$ANDROID_DIR/app/build/outputs/apk/debug/app-debug.apk"
PACKAGE="ru.errorox.contacts"
API="${PEOPLEDB_URL:-http://127.0.0.1:5000/api/import/vcf}"
POLL_SECONDS="${POLL_SECONDS:-3}"
RETRY_SECONDS="${RETRY_SECONDS:-8}"
EXPORT_TIMEOUT="${EXPORT_TIMEOUT:-60}"

for bin in adb curl gradle; do
  command -v "$bin" >/dev/null || { echo "Не найдена команда: $bin" >&2; exit 1; }
done

gradle_version="$(gradle --version | awk '/^Gradle / {print $2; exit}')"
if [[ -z "$gradle_version" ]] || ! awk -v v="$gradle_version" 'BEGIN { split(v,a,"."); exit !((a[1]+0)>8 || ((a[1]+0)==8 && (a[2]+0)>=9)) }'; then
  echo "Нужен Gradle 8.9 или новее. Обнаружена версия: ${gradle_version:-неизвестно}" >&2
  exit 1
fi

if [[ ! -f "$APK" ]] || find "$ANDROID_DIR" -type f \( -name '*.kt' -o -name '*.xml' -o -name '*.gradle' \) -newer "$APK" -print -quit | grep -q .; then
  echo "Собираю ERRORoX Contacts..."
  (cd "$ANDROID_DIR" && gradle --no-daemon assembleDebug)
fi
[[ -s "$APK" ]] || { echo "APK не создан: $APK" >&2; exit 1; }

declare -A DEVICE_STATE=()
declare -A LAST_TRY=()

echo "ERRORoX: ожидание Android-устройств. Можно подключать несколько телефонов."
echo "Ctrl+C — выход."

while true; do
  mapfile -t DEVICES < <(adb devices | awk 'NR>1 && $2=="device" {print $1}')

  for serial in "${!DEVICE_STATE[@]}"; do
    present=false
    for current in "${DEVICES[@]}"; do
      [[ "$serial" == "$current" ]] && present=true && break
    done
    if [[ "$present" == false ]]; then
      unset 'DEVICE_STATE[$serial]' 'LAST_TRY[$serial]'
      echo "Устройство отключено: $serial"
    fi
  done

  for serial in "${DEVICES[@]}"; do
    now=$(date +%s)
    state="${DEVICE_STATE[$serial]:-new}"
    last_try="${LAST_TRY[$serial]:-0}"
    if [[ "$state" == "done" ]] || (( now - last_try < RETRY_SECONDS )); then
      continue
    fi
    LAST_TRY[$serial]="$now"

    if [[ "$state" == "new" ]]; then
      echo "Новое устройство: $serial — устанавливаю ERRORoX Contacts..."
      if ! adb -s "$serial" install -r "$APK"; then
        echo "[$serial] Установка не удалась. Разблокируйте телефон и подтвердите USB-отладку."
        continue
      fi
      DEVICE_STATE[$serial]="installed"
      state="installed"
    fi

    if [[ "$state" == "installed" ]]; then
      adb -s "$serial" shell am start -n "$PACKAGE/.MainActivity" >/dev/null 2>&1 || true
      echo "[$serial] Приложение открыто. При первом запуске разрешите доступ к контактам."
      DEVICE_STATE[$serial]="waiting_permission"
    fi

    # Удаляем результат прошлой синхронизации, чтобы не отправить старый файл.
    if ! adb -s "$serial" shell run-as "$PACKAGE" rm -f files/contacts.vcf files/contacts.vcf.tmp >/dev/null 2>&1; then
      echo "[$serial] Не удалось подготовить экспорт. Проверьте, что установлена debug-сборка."
      continue
    fi

    if ! adb -s "$serial" shell am broadcast -n "$PACKAGE/.SyncReceiver" -a ru.errorox.contacts.SYNC >/dev/null 2>&1; then
      echo "[$serial] Не удалось запустить экспорт. Повторю позже."
      continue
    fi

    tmp="$(mktemp --suffix=.vcf)"
    ready=false
    for ((attempt=0; attempt<EXPORT_TIMEOUT; attempt++)); do
      if adb -s "$serial" exec-out run-as "$PACKAGE" cat files/contacts.vcf > "$tmp" 2>/dev/null; then
        ready=true
        break
      fi
      sleep 1
    done

    if [[ "$ready" == true && -s "$tmp" ]]; then
      if response="$(curl --fail --silent --show-error --connect-timeout 5 --max-time 60 -F "file=@$tmp;filename=contacts-$serial.vcf" "$API" 2>&1)"; then
        echo "[$serial] Импорт в PeopleDB завершён: $response"
        DEVICE_STATE[$serial]="done"
      else
        echo "[$serial] PeopleDB не приняла импорт: $response"
      fi
    else
      echo "[$serial] Экспорт не готов. Проверьте разрешение на контакты; повторю автоматически."
    fi
    rm -f "$tmp"
  done
  sleep "$POLL_SECONDS"
done
