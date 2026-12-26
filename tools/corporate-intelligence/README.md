# Corporate Intelligence

Однополевая рабочая область для автоматического исследования компаний по публичным источникам.

## Использование

1. Откройте `/modules/corporate-intelligence/`.
2. Введите название компании в единственное поле.
3. Нажмите «Начать полный анализ».
4. Дождитесь сводки источников и откройте найденные публикации/записи.
5. Скачайте единый JSON-отчёт.

Программа пытается определить официальный домен по публичной записи Wikidata, затем параллельно запрашивает доступные источники:

- Wikidata — идентификация организации и возможный официальный сайт.
- GLEIF — открытые юридические записи LEI.
- GDELT DOC 2.0 — публикации СМИ и кандидаты на партнёров, поставщиков и клиентов.
- Публичные страницы установленного официального домена — sitemap и ограниченный набор страниц.
- SEC EDGAR — публичные эмитенты и записи SEC, если компания присутствует в этом реестре.
- TED Search API — опубликованные закупочные уведомления ЕС; поиск по заказчику и участнику/поставщику торгов без API-ключа.

Каждый источник обрабатывается независимо. Ошибка одного провайдера не прерывает остальные запросы; ошибка и статус отображаются в сводке. Одинаковые URL удаляются из повторов. Результаты можно скачать в JSON.

## API

- `GET /api/corporate-intelligence/company-search?q=...`
- `GET /api/corporate-intelligence/lei-search?q=...`
- `GET /api/corporate-intelligence/lithuania-registry?q=...`
- `GET /api/corporate-intelligence/latvia-registry?q=...`
- `GET /api/corporate-intelligence/opencorporates-search?q=...`
- `GET /api/corporate-intelligence/news-search?q=...`
- `GET /api/corporate-intelligence/relationship-leads?company=...&kind=supplier|customer|partner`
- `GET /api/corporate-intelligence/official-site-leads?company=...&domain=...&kind=supplier|customer|partner`
- `GET /api/corporate-intelligence/sec-search?q=...`
- `GET /api/corporate-intelligence/ted-search?q=...`

## Ограничения точности

Инструмент собирает публичные сведения и кандидатов на деловые связи. Упоминание компании в статье, совпадение названий или запись в агрегаторе не доказывают действующее партнёрство. Юридические отношения, поставки и клиентские контракты подтверждаются только первичными документами или прямыми заявлениями сторон.

Автоматическое определение домена по Wikidata может не сработать для частной или малоизвестной компании. В таком случае модуль всё равно выполняет остальные доступные поиски, но проверка официального сайта пропускается. GLEIF и SEC имеют ограниченный охват. GDELT может быть временно недоступен; его сбой не должен блокировать остальные источники.

Инструмент не обращается к закрытым реестрам, частным системам, учётным данным или коммерческим тайнам.


TED не является реестром всех коммерческих отношений: он покрывает опубликованные закупочные уведомления. Отсутствие совпадений не означает отсутствие контрактов; найденные роли и уведомления проверяются по первоисточнику.


### OpenCorporates API token

Для включения глобального поиска получи токен в аккаунте OpenCorporates и задай переменную окружения `OPENCORPORATES_API_TOKEN` для процесса OSINT Panel. Не вставляй токен во frontend, Git или отчёты. Без токена endpoint явно сообщает, что источник не настроен.

Пример для временного запуска из shell:

```bash
export OPENCORPORATES_API_TOKEN='YOUR_TOKEN'
```

Постоянную настройку выполняй в защищённом окружении/файле конфигурации сервиса с правами доступа только владельцу процесса.


## Research history and SQLite persistence (0.16.0)

Each completed automatic research run is saved to the existing \`data/osint_panel.db\`; no separate database is created and the existing corporate portfolio state is retained.

Tables:
- \`ci_companies\` — company identity, brand/legal-name fields, jurisdiction, registration number, domain and name aliases.
- \`ci_research_runs\` — every completed research run and its consolidated report.
- \`ci_source_results\` — per-source success/error status, raw structured response and result count.
- \`ci_findings\` — normalized discovered entities and relationship candidates, deduplicated per company.
- \`ci_evidence\` — source URL, evidence excerpt and original result payload for each finding.
- \`ci_manual_tasks\` — follow-up tasks generated when sources fail or public information is incomplete.

API:
- \`POST /api/corporate-intelligence/research-runs\` — persist a completed report.
- \`GET /api/corporate-intelligence/research-runs\` — list recent saved reports.
- \`GET /api/corporate-intelligence/research-runs/<run_id>\` — retrieve a saved report and its manual tasks.
- \`PUT /api/corporate-intelligence/manual-tasks/<task_id>\` — update task status.

The UI searches both the entered name and a variant with common legal-form prefixes removed (e.g. \`MB KAMITEKA\` and \`KAMITEKA\`). A short brand name is not treated as a verified legal name. Findings are retained with source provenance; unverified mentions are not presented as proven commercial relationships. Manual follow-up tasks and their completion status are stored in SQLite.


## Shared OSINT graph integration (0.17.0)

After a report is saved to SQLite, the Corporate Intelligence UI offers **Add all data to shared graph**. It calls \`POST /api/corporate-intelligence/research-runs/<run_id>/graph\`, converts the saved source records into graph entities and candidate edges, and merges them into the existing shared graph store through \`merge_graph_data\`.

Each generated node and edge carries source name, source URL when available, captured timestamp, excerpt/evidence, tool identifier and a conservative confidence value. Stable IDs allow the shared graph store to deduplicate repeat imports. Mentions and inferred roles are explicitly labelled as candidates, not verified partnerships. The existing \`POST /api/corporate-intelligence/graph\` route for manually curated portfolio relationships remains available.

The graph export uses the saved report as its source of truth; an unsaved report cannot be exported. After importing, open the panel's existing Graph/OSINT Graph view to explore the merged network. Runtime rendering and end-to-end testing still need confirmation on the local Kali installation.
