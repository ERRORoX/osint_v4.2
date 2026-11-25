#!/usr/bin/env bash
# Обнаруживает все подключённые ADB-устройства, при необходимости устанавливает
# ERRORoX Contacts, запускает приложение и синхронизирует контакты с PeopleDB.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ANDROID_DIR="$ROOT/android-companion"
APK="$ANDROID_DIR/app/build/outputs/apk/debug/app-debug.apk"
PACKAGE="ru.errorox.contacts"
API="${PEOPLEDB_URL:-http://127.0.0.1:5000/api/import/vcf}"
POLL_SECONDS="${POLL_SECONDS:-3}"
RETRY_SECONDS="${RETRY_SECONDS:-8}"

for bin in adb curl gradle; do
  command -v "$bin" >/dev/null || { echo "Не найдена команда: $bin" >&2; exit 1; }
done

if [[ ! -f "$APK" ]] || find "$ANDROID_DIR" -type f \( -name '*.kt' -o -name '*.xml' -o -name '*.gradle' \) -newer "$APK" -print -quit | grep -q .; then
  echo "Собираю ERRORoX Contacts..."
  (cd "$ANDROID_DIR" && gradle --no-daemon assembleDebug)
fi
[[ -s "$APK" ]] || { echo "APK не создан: $APK" >&2; exit 1; }

declare -A DEVICE_STATE=()
declare -A LAST_TRY=()

echo "ERRORoX: ожидание Android-устройств. Можно подключать несколько телефонов."
echo "APK будет устанавливаться автоматически на каждое новое разрешённое ADB-устройство."
echo "Ctrl+C — остановка."

while true; do
  mapfile -t DEVICES < <(adb devices | awk 'NR>1 && $2=="device" {print $1}')

  # Удаляем из состояния отключённые устройства, чтобы повторное подключение
  # снова запускало установку/синхронизацию.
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
      echo "Новое устройство: $serial"
      if ! adb -s "$serial" install -r "$APK"; then
        echo "Не удалось установить приложение на $serial. Проверьте разблокировку телефона и подтверждение USB-отладки."
        continue
      fi
      DEVICE_STATE[$serial]="installed"
      state="installed"
    fi

    if [[ "$state" == "installed" ]]; then
      adb -s "$serial" shell am start -n "$PACKAGE/.MainActivity" >/dev/null 2>&1 || true
      echo "Приложение запущено на $serial. Если Android спросит разрешение на контакты — нажмите «Разрешить»."
      DEVICE_STATE[$serial]="waiting_permission"
    fi

    tmp="$(mktemp --suffix=.vcf)"
    if adb -s "$serial" shell am broadcast -n "$PACKAGE/.SyncReceiver" -a ru.errorox.contacts.SYNC >/dev/null 2>&1 \
      && sleep 2 \
      && adb -s "$serial" exec-out run-as "$PACKAGE" cat files/contacts.vcf > "$tmp" 2>/dev/null \
      && [[ -s "$tmp" ]]; then
      if response="$(curl --fail --silent --show-error -F "file=@$tmp;filename=contacts-$serial.vcf" "$API" 2>&1)"; then
        echo "[$serial] Синхронизация завершена: $response"
        DEVICE_STATE[$serial]="done"
      else
        echo "[$serial] PeopleDB недоступна или отклонила импорт: $response"
      fi
    else
      echo "[$serial] Ожидаю разрешение на чтение контактов или готовность приложения. Повторю автоматически."
    fi
    rm -f "$tmp"
  done
  sleep "$POLL_SECONDS"
done
