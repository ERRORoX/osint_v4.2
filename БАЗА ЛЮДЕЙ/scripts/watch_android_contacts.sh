#!/usr/bin/env bash
# Автоматически обнаруживает Android по ADB, запрашивает экспорт у ERRORoX Contacts
# и отправляет VCF прямо в локальный API PeopleDB.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKAGE="ru.errorox.contacts"
API="${PEOPLEDB_URL:-http://127.0.0.1:5000/api/import/vcf}"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/errorox-contacts"
mkdir -p "$STATE_DIR"
SEEN="$STATE_DIR/last_device"

command -v adb >/dev/null || { echo "Установите android-tools-adb" >&2; exit 1; }
command -v curl >/dev/null || { echo "Не найден curl" >&2; exit 1; }

last=""
echo "ERRORoX: ожидание Android по USB. Ctrl+C — выход."
while true; do
  device="$(adb devices | awk 'NR>1 && $2=="device" {print $1; exit}')"
  if [[ -n "$device" && "$device" != "$last" ]]; then
    echo "Обнаружено устройство: $device"
    if adb shell pm path "$PACKAGE" >/dev/null 2>&1; then
      adb shell am broadcast -n "$PACKAGE/.SyncReceiver" -a ru.errorox.contacts.SYNC >/dev/null
      sleep 2
      tmp="$(mktemp --suffix=.vcf)"
      if adb exec-out run-as "$PACKAGE" cat files/contacts.vcf > "$tmp" 2>/dev/null && [[ -s "$tmp" ]]; then
        response="$(curl --fail --silent --show-error -F "file=@$tmp;filename=phone-contacts.vcf" "$API")" || { rm -f "$tmp"; echo "Ошибка отправки в PeopleDB" >&2; last="$device"; sleep 3; continue; }
        echo "Импорт завершён: $response"
      else
        echo "Не удалось получить контакты. Откройте ERRORoX Contacts и разрешите доступ к контактам."
      fi
      rm -f "$tmp"
    else
      echo "На телефоне не установлено приложение ERRORoX Contacts."
    fi
    last="$device"
  elif [[ -z "$device" ]]; then
    last=""
  fi
  sleep 2
done
