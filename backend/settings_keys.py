"""
Сохранение и чтение API-ключей в .env в корне проекта.
Один модуль — не зависит от инструментов.
"""
import os
import tempfile
from typing import Any

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENV_PATH = os.path.join(_PROJECT_ROOT, ".env")

# Список ключей: id (имя в .env), подпись для формы, текст помощи, ссылка
KEYS_CONFIG = [
    {
        "id": "TEXTBELT_API_KEY",
        "label": "Textbelt (SMS)",
        "helpText": (
            "Как получить ключ Textbelt для отправки SMS:\n\n"
            "1. Перейдите на сайт textbelt.com (ссылка ниже).\n"
            "2. Нажмите «Create key» или откройте раздел покупки ключа.\n"
            "3. Выберите сумму пополнения (квота — это количество SMS; один текст = одна единица).\n"
            "4. Оплатите. После оплаты вам покажут API-ключ (длинная строка символов).\n"
            "5. Скопируйте ключ и вставьте в поле выше, затем нажмите «Сохранить».\n\n"
            "Без ключа используется бесплатный тест — 1 SMS в день. Своим ключом можно отправлять больше сообщений."
        ),
        "helpUrl": "https://textbelt.com/create-key",
    },
    {
        "id": "BRAVE_SEARCH_API_KEY",
        "label": "Phone Intelligence: Brave Search API",
        "helpText": (
            "Ключ Brave Search API для автоматического поиска публичных упоминаний телефонного номера. "
            "Получение ключа: откройте Brave Search API Dashboard по ссылке ниже, создайте Search API subscription token "
            "и вставьте его сюда. Один анализ номера выполняет до 7 поисковых запросов; проверьте актуальные лимиты и тарифы "
            "в личном кабинете. Ключ сохраняется локально в .env и не передаётся браузеру."
        ),
        "helpUrl": "https://api-dashboard.search.brave.com/app/documentation/web-search",
    },
    {
        "id": "TWILIO_ACCOUNT_SID",
        "label": "Phone: Twilio Account SID",
        "helpText": "Account SID из Twilio Console. Используется только для дополнительной проверки типа телефонной линии после явного согласия пользователя в модуле Phone. Хранится локально в .env и не передаётся браузеру.",
        "helpUrl": "https://console.twilio.com/",
    },
    {
        "id": "TWILIO_AUTH_TOKEN",
        "label": "Phone: Twilio Auth Token",
        "helpText": "Секретный Auth Token из Twilio Console. Хранится только в локальном .env. Не публикуйте и не отправляйте его в чат. Расширенная Line Type Intelligence проверка может тарифицироваться Twilio.",
        "helpUrl": "https://console.twilio.com/",
    },
    {
        "id": "SHODAN_API_KEY",
        "label": "Shodan API",
        "helpText": (
            "API-ключ Shodan (бесплатный аккаунт на account.shodan.io).\n\n"
            "Бесплатный план: поиск — только 1-я страница без фильтров (по hostname нужен платный Membership); "
            "по IP при 403 панель автоматически использует бесплатный InternetDB (можно и без ключа).\n\n"
            "Тот же ключ можно указать как theHarvester: Shodan."
        ),
        "helpUrl": "https://account.shodan.io/",
    },
    {
        "id": "TH_SHODAN_KEY",
        "label": "theHarvester: Shodan",
        "helpText": "API-ключ Shodan для theHarvester (поиск хостов, портов). Без ключа модуль shodan недоступен.",
        "helpUrl": "https://account.shodan.io/",
    },
    {
        "id": "VIRUSTOTAL_API_KEY",
        "label": "Link Inspector: VirusTotal",
        "helpText": "API-ключ VirusTotal для проверки репутации конечного домена в Link Inspector. Ключ хранится локально в .env и не передаётся браузеру. Без ключа анализ редиректов и проверка похожих доменов продолжат работать.",
        "helpUrl": "https://www.virustotal.com/gui/my-apikey",
    },
    {
        "id": "TH_VIRUSTOTAL_KEY",
        "label": "theHarvester: VirusTotal",
        "helpText": "API-ключ VirusTotal для theHarvester. Без ключа модуль virustotal недоступен.",
        "helpUrl": "https://www.virustotal.com/gui/my-apikey",
    },
    {
        "id": "TH_HUNTER_KEY",
        "label": "theHarvester: Hunter.io",
        "helpText": "API-ключ Hunter.io для theHarvester (поиск email по домену). Без ключа модуль hunter недоступен.",
        "helpUrl": "https://hunter.io/api-keys",
    },
    {
        "id": "TH_SECURITYTRAILS_KEY",
        "label": "theHarvester: SecurityTrails",
        "helpText": "API-ключ SecurityTrails для theHarvester (поддомены, DNS). Без ключа модуль securityTrails недоступен.",
        "helpUrl": "https://securitytrails.com/corp/api",
    },
    {
        "id": "TH_CENSYS_ID",
        "label": "theHarvester: Censys ID",
        "helpText": "Censys API ID для theHarvester (нужен также Censys Secret). Без ключей модуль censys недоступен.",
        "helpUrl": "https://search.censys.io/account/api",
    },
    {
        "id": "TH_CENSYS_SECRET",
        "label": "theHarvester: Censys Secret",
        "helpText": "Censys API Secret (парный к Censys ID). Сохраняется в .env и подставляется в конфиг theHarvester.",
        "helpUrl": "https://search.censys.io/account/api",
    },
    {
        "id": "AI_OPENAI_API_KEY",
        "label": "ИИ: OpenAI API Key",
        "helpText": (
            "Ключ OpenAI для ИИ-помощника (чат и подсказки). Без ключа можно использовать локальный Ollama — укажите OLLAMA_URL в .env (например http://localhost:11434/v1)."
        ),
        "helpUrl": "https://platform.openai.com/api-keys",
    },
    {
        "id": "OLLAMA_URL",
        "label": "ИИ: Ollama URL",
        "helpText": (
            "URL API Ollama для локального ИИ (без ключа). Пример: http://localhost:11434/v1. Модель по умолчанию — OLLAMA_MODEL (например llama3.2)."
        ),
        "helpUrl": "https://ollama.com/",
    },
    {
        "id": "OPENROUTER_API_KEY",
        "label": "ИИ: OpenRouter API Key",
        "helpText": (
            "Токен OpenRouter для доступа к разным моделям (GPT, Claude и др.) через один API. Модель задаётся в OPENROUTER_MODEL (например openai/gpt-4o-mini, anthropic/claude-3.5-sonnet)."
        ),
        "helpUrl": "https://openrouter.ai/keys",
    },
    {
        "id": "OKRU_APP_ID",
        "label": "Одноклассники (OK.ru): App ID",
        "helpText": "ID OAuth-приложения Одноклассников. Найдите его в настройках созданного приложения OK.ru.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "OKRU_PUBLIC_KEY",
        "label": "Одноклассники (OK.ru): Public Key",
        "helpText": "Публичный ключ приложения OK.ru. Не путайте его с секретным ключом.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "OKRU_SECRET_KEY",
        "label": "Одноклассники (OK.ru): Secret Key",
        "helpText": "Секретный ключ приложения OK.ru. Хранится только в локальном .env; не отправляйте его в чат и не публикуйте.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "OKRU_REDIRECT_URI",
        "label": "Одноклассники (OK.ru): Redirect URI",
        "helpText": "Для локальной панели укажите точно: http://127.0.0.1:5000/api/okru/callback. Этот адрес должен совпадать со списком разрешённых redirect_uri в настройках OAuth OK.ru.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "OKRU_REFRESH_TOKEN",
        "label": "Одноклассники (OK.ru): Refresh Token",
        "helpText": "Секретный OAuth refresh token. Хранится только в локальном .env и используется для продления авторизации.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "OKRU_ACCESS_TOKEN",
        "label": "Одноклассники (OK.ru): Access Token",
        "helpText": "Токен доступа OK.ru. Секретное значение; оставьте пустым, пока OAuth-интеграция не будет настроена.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "OKRU_SESSION_SECRET_KEY",
        "label": "Одноклассники (OK.ru): Session Secret Key",
        "helpText": "Секрет сессии, выданный вместе с токеном доступа. Хранится только локально и никогда не публикуется.",
        "helpUrl": "https://apiok.ru/",
    },
    {
        "id": "H8MAIL_HIBP",
        "label": "h8mail: HaveIBeenPwned",
        "helpText": "API-ключ HaveIBeenPwned для h8mail (поиск email в утечках). Без ключа h8mail использует только публичные источники (Hunter public, Scylla — часто недоступны).",
        "helpUrl": "https://haveibeenpwned.com/API/Key",
    },
]


def load_env_into_os() -> None:
    """Загружает .env в os.environ при старте приложения."""
    for k, v in _read_env().items():
        if v and k not in os.environ:
            os.environ[k] = v


def _read_env() -> dict[str, str]:
    """Читает .env, включая файлы, ранее записанные со строковыми символами \\n."""
    out: dict[str, str] = {}
    if not os.path.isfile(_ENV_PATH):
        return out
    with open(_ENV_PATH, "r", encoding="utf-8-sig") as f:
        content = f.read()

    # Совместимость с прежней ошибочной версией _write_env:
    # она могла записать последовательности backslash+n вместо реальных переводов строк.
    if "\n" not in content and "\\n" in content:
        content = content.replace("\\r\\n", "\n").replace("\\n", "\n")

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k = k.strip()
        if not k or any(ch.isspace() for ch in k):
            continue
        out[k] = v.strip().strip('"').strip("'")
    return out


def _write_env(current: dict[str, str]) -> None:
    """Атомарно сохраняет настройки в корневой .env с правами только для владельца."""
    configured_ids = [c["id"] for c in KEYS_CONFIG]
    lines = ["# Local OSINT Panel settings (keep this file private)\n"]
    written = set()
    for kid in configured_ids:
        lines.append(f"{kid}={current.get(kid, '')}\n")
        written.add(kid)

    # Не теряем переменные, которые используются другими модулями проекта.
    for kid in sorted(current):
        if kid not in written and kid and "=" not in kid and "\n" not in kid:
            lines.append(f"{kid}={current[kid]}\n")

    directory = os.path.dirname(_ENV_PATH)
    fd, temp_path = tempfile.mkstemp(prefix=".env.", suffix=".tmp", dir=directory)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(lines)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, _ENV_PATH)
        os.chmod(_ENV_PATH, 0o600)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise

    for kid, value in current.items():
        os.environ[kid] = value

def get_keys_for_api() -> dict[str, Any]:
    """Для GET /api/settings/keys: конфиг ключей + замаскированные значения (установлен/нет)."""
    env = _read_env()
    keys = []
    for c in KEYS_CONFIG:
        kid = c["id"]
        val = env.get(kid, "")
        masked = "••••••••" + val[-4:] if len(val) > 4 else ("••••" if val else "")
        keys.append({
            **c,
            "value": masked if val else "",
            "isSet": bool(val),
        })
    return {"keys": keys}


def save_keys_from_api(data: dict[str, str]) -> None:
    """Для POST /api/settings/keys: сохраняет переданные ключи в .env."""
    key_ids = {c["id"] for c in KEYS_CONFIG}
    to_save = {k: (v or "").strip() for k, v in (data or {}).items() if k in key_ids}
    if not to_save:
        return
    current = _read_env()
    current.update(to_save)
    _write_env(current)
