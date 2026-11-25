#!/usr/bin/env bash
# Устанавливает пользовательский systemd-сервис постоянного обнаружения Android.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WATCHER="$ROOT/scripts/watch_android_contacts.sh"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
UNIT_FILE="$UNIT_DIR/errorox-android-contacts.service"

[[ -f "$WATCHER" ]] || { echo "Не найден watcher: $WATCHER" >&2; exit 1; }
command -v systemctl >/dev/null || { echo "systemd не найден." >&2; exit 1; }
command -v bash >/dev/null || exit 1

mkdir -p "$UNIT_DIR"

# systemd требует экранировать кавычки, обратные слеши и знак процента.
escaped="${WATCHER//\\/\\\\}"
escaped="${escaped//\"/\\\"}"
escaped="${escaped//%/%%}"

cat > "$UNIT_FILE" <<EOF
[Unit]
Description=ERRORoX automatic Android contacts installer and sync
After=default.target

[Service]
Type=simple
WorkingDirectory="$ROOT"
ExecStart=/usr/bin/bash "$escaped"
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now errorox-android-contacts.service

echo "Сервис установлен и запущен."
echo "Статус: systemctl --user status errorox-android-contacts.service"
echo "Логи:   journalctl --user -u errorox-android-contacts.service -f"
echo "Остановить: systemctl --user disable --now errorox-android-contacts.service"
