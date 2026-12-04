# Nmap / Network Intelligence

Модуль OSINT Panel для проверки одного собственного или разрешённого IP-адреса/домена.

- TCP connect scan (`-sT`)
- Профиль top-100 или top-1000 TCP-портов
- Лёгкое определение версий служб
- Разбор XML-вывода Nmap
- Экспорт JSON и CSV
- Одна цель; CIDR и списки целей запрещены
- Без NSE, UDP, OS detection и stealth/evasion

Перед запуском требуется явное подтверждение разрешения. Максимальный таймаут — 5 минут.

Установка в Kali Linux: `sudo apt install nmap`.
