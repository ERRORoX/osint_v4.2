"""Curated, idempotent public-source partner research seed for MB KAMITEKA.

Loaded into the existing Corporate Intelligence SQLite store at panel startup.
No second database is created. Every relationship retains its source and caveat.
"""
from .database import get_db
from .corporate_store import save_research_report

RUN_ID = "kamiteka-partners-20261227"


def load_kamiteka_partner_seed():
    with get_db() as conn:
        row = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if row:
        # Backfill the direct 2017 primary-source citation for VOLTER into existing
        # installations without duplicating the original research run.
        with get_db() as conn:
            finding = conn.execute(
                """SELECT f.id FROM ci_findings f
                   JOIN ci_companies c ON c.id=f.company_id
                   WHERE lower(f.name)='volter'
                     AND (lower(c.brand_name)='kamiteka' OR lower(c.canonical_name) LIKE '%kamiteka%')
                   ORDER BY f.id LIMIT 1"""
            ).fetchone()
            if finding:
                source_url = "https://kamiteka.eu/ru/news_events/balttechnika_2017_litekspo_vilnyus"
                exists = conn.execute(
                    "SELECT 1 FROM ci_evidence WHERE finding_id=? AND source_url=? LIMIT 1",
                    (finding["id"], source_url),
                ).fetchone()
                if not exists:
                    conn.execute(
                        """INSERT INTO ci_evidence
                           (finding_id, run_id, source_name, source_url, evidence_text, payload_json, captured_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (finding["id"], RUN_ID, "KAMITEKA — BaltTechnika 2017",
                         source_url,
                         "В публикации KAMITEKA о выставке BaltTechnika 2017 компания прямо называет VOLTER одним из своих партнёров и сообщает о совместном участии в выставке. Это историческое заявление самой KAMITEKA, а не независимое подтверждение действующего дилерского договора.",
                         '{"evidence_type":"company_statement","period":"2017","relationship":"partner"}',
                         "2026-12-27T00:00:00+00:00"),
                    )
        return {"status": "already_loaded", "run_id": RUN_ID, "evidence_backfilled": bool(finding)}

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "jurisdiction": "LT",
        },
        "discovered_domain": "kamiteka.eu",
        "scope": "partners",
        "status": "completed",
        "started_at": "2026-12-27T00:00:00+00:00",
        "summary": {
            "research_scope": "partners_only",
            "note": "Кураторская фиксация ранее найденных публичных свидетельств. Не является исчерпывающим списком и не доказывает наличие действующих эксклюзивных договоров.",
        },
        "sources": [
            {
                "name": "Thunder Laser Europe — официальный список представителей",
                "ok": True,
                "results": [{
                    "name": "Thunder Laser",
                    "entity_type": "brand",
                    "role": "Представитель производителя в Литве",
                    "confidence": "high",
                    "verification_status": "manufacturer_listed",
                    "url": "https://eu.thunderlaser.com/contact-us/",
                    "excerpt": "Официальная контактная страница Thunder Laser Europe указывает MAZOJI BENDRIJA KAMITEKA в разделе Lithuania, с VAT LT100010424212, телефоном и корпоративной почтой. Это независимое подтверждение статуса представителя в Литве.",
                }],
            },
            {
                "name": "Ivan Savickij / KAMITEKA — публичные заявления о BOCHU",
                "ok": True,
                "results": [
                    {
                        "name": "BOCHU / FSCUT",
                        "entity_type": "brand",
                        "role": "KAMITEKA заявляет об авторизованном представительстве; территория и объём полномочий требуют отдельной проверки",
                        "confidence": "medium",
                        "verification_status": "company_claimed",
                        "url": "https://lt.linkedin.com/in/ivan-savickij-53b66084",
                        "excerpt": "Публикация Ivan Savickij сообщает о многолетнем прямом сотрудничестве с BOCHU и получении KAMITEKA статуса authorized representative, включая обучение инженеров и наличие запасных частей. Это заявление представителя KAMITEKA, а не найденный сертификат BOCHU.",
                    },
                    {
                        "name": "UAB EUROWELD GROUP",
                        "entity_type": "organization",
                        "role": "Контекст территории: отдельная компания публично заявляет об официальном партнёрстве BOCHU в странах Балтии; прямую связь с KAMITEKA не установлено",
                        "confidence": "medium",
                        "verification_status": "territorial_context_only",
                        "url": "https://en.euroweldgroup.lt/post/bochu-partner-in-baltics",
                        "excerpt": "EUROWELD GROUP объявила 20 октября 2026 года об официальном партнёрстве с BOCHU для Литвы, Латвии и Эстонии. Это требует уточнения территориального объёма полномочий KAMITEKA; не означает, что компании связаны между собой.",
                    },
                    {
                        "name": "BOCHU / FSCUT — авторизация KAMITEKA CZ",
                        "entity_type": "brand",
                        "role": "KAMITEKA CZ заявляет об авторизации BOCHU на продажу wear parts в Чехии и Словакии",
                        "confidence": "medium",
                        "verification_status": "company_claimed_limited_territory",
                        "url": "https://lt.linkedin.com/company/kamiteka",
                        "excerpt": "Публичная публикация KAMITEKA сообщает, что KAMITEKA CZ авторизована BOCHU для продажи изнашиваемых деталей в Чехии и Словакии. Не следует расширять это заявление на все продукты и страны.",
                    },
                ],
            },
            {
                "name": "Ivan Savickij — партнёры, упомянутые на EuroBLECH 2026",
                "ok": True,
                "results": [
                    {
                        "name": "Transfluid",
                        "entity_type": "brand",
                        "role": "Упомянут руководителем KAMITEKA среди trusted partners на EuroBLECH 2026; договор и территория не проверены",
                        "confidence": "medium",
                        "verification_status": "company_claimed",
                        "url": "https://lt.linkedin.com/in/ivan-savickij-53b66084",
                        "excerpt": "Публичная публикация Ivan Savickij благодарит Transfluid как одного из trusted partners KAMITEKA Group.",
                    },
                    {
                        "name": "DAVI",
                        "entity_type": "brand",
                        "role": "Упомянут руководителем KAMITEKA среди trusted partners на EuroBLECH 2026; договор и территория не проверены",
                        "confidence": "medium",
                        "verification_status": "company_claimed",
                        "url": "https://lt.linkedin.com/in/ivan-savickij-53b66084",
                        "excerpt": "Публичная публикация Ivan Savickij благодарит DAVI как одного из trusted partners KAMITEKA Group.",
                    },
                    {
                        "name": "Eurostamp",
                        "entity_type": "brand",
                        "role": "Упомянут руководителем KAMITEKA среди trusted partners на EuroBLECH 2026; договор и территория не проверены",
                        "confidence": "medium",
                        "verification_status": "company_claimed",
                        "url": "https://lt.linkedin.com/in/ivan-savickij-53b66084",
                        "excerpt": "Публичная публикация Ivan Savickij благодарит Eurostamp как одного из trusted partners KAMITEKA Group.",
                    },
                    {
                        "name": "Hidroliksan",
                        "entity_type": "brand",
                        "role": "Упомянут руководителем KAMITEKA среди trusted partners на EuroBLECH 2026; договор и территория не проверены",
                        "confidence": "medium",
                        "verification_status": "company_claimed",
                        "url": "https://lt.linkedin.com/in/ivan-savickij-53b66084",
                        "excerpt": "Публичная публикация Ivan Savickij благодарит Hidroliksan как одного из trusted partners KAMITEKA Group.",
                    },
                    {
                        "name": "WICAM",
                        "entity_type": "brand",
                        "role": "Упомянут руководителем KAMITEKA среди trusted partners на EuroBLECH 2026; договор и территория не проверены",
                        "confidence": "medium",
                        "verification_status": "company_claimed",
                        "url": "https://lt.linkedin.com/in/ivan-savickij-53b66084",
                        "excerpt": "Публичная публикация Ivan Savickij благодарит WICAM как одного из trusted partners KAMITEKA Group.",
                    },
                ],
            },
            {
                "name": "KAMITEKA — публичный ассортимент и бренды",
                "ok": True,
                "results": [
                    {
                        "name": "VOLTER",
                        "entity_type": "brand",
                        "role": "Бренд в продуктовом портфеле KAMITEKA; дилерский договор и эксклюзивность не подтверждены",
                        "confidence": "medium",
                        "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.cz/",
                        "excerpt": "Официальный сайт KAMITEKA описывает VOLTER CNC routers как часть предлагаемых решений и собственного раздела Our brands.",
                    },
                    {
                        "name": "TPS",
                        "entity_type": "brand",
                        "role": "Бренд в продуктовом портфеле KAMITEKA; независимое партнёрство не подтверждено",
                        "confidence": "medium",
                        "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.cz/",
                        "excerpt": "Официальный сайт KAMITEKA включает TPS Digital Cutting Machine в раздел Our brands.",
                    },
                    {
                        "name": "CKLASER",
                        "entity_type": "brand",
                        "role": "Бренд в продуктовом портфеле KAMITEKA; независимое партнёрство не подтверждено",
                        "confidence": "medium",
                        "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.cz/",
                        "excerpt": "Официальный сайт KAMITEKA включает CKLASER в раздел Our brands.",
                    },
                    {
                        "name": "LeMans",
                        "entity_type": "brand",
                        "role": "Собственная марка KAMITEKA, не внешний партнёр",
                        "confidence": "high",
                        "verification_status": "company_owned_brand",
                        "url": "https://kamiteka.cz/",
                        "excerpt": "Официальный сайт описывает LeMans как разработчика и производителя оборудования и инструментов для обработки листового металла; в исследовании классифицируется как собственная марка KAMITEKA.",
                    },
                    {
                        "name": "Thunder Laser",
                        "entity_type": "brand",
                        "role": "Бренд в продуктовом портфеле; отдельно подтверждён как представитель в Литве самим Thunder Laser Europe",
                        "confidence": "high",
                        "verification_status": "manufacturer_listed",
                        "url": "https://kamiteka.cz/",
                        "excerpt": "Thunder Laser указан на сайте KAMITEKA среди брендов; независимое подтверждение представительства в Литве хранится отдельным источником.",
                    },
                    {
                        "name": "KIMLA",
                        "entity_type": "brand",
                        "role": "Ранее заявлялось KAMITEKA как дистрибьюторство; независимое подтверждение производителя не найдено",
                        "confidence": "low",
                        "verification_status": "company_claimed_unverified",
                        "url": "https://lt.linkedin.com/company/kamiteka",
                        "excerpt": "KIMLA встречается в ранее найденных материалах и заявлениях KAMITEKA о дистрибьюторстве. Не считать подтверждённым официальным дилерством без записи у производителя или сертификата.",
                    },
                    {
                        "name": "Eckert",
                        "entity_type": "brand",
                        "role": "Ранее указан в каталоге/материалах KAMITEKA; действующий статус партнёра не подтверждён",
                        "confidence": "low",
                        "verification_status": "portfolio_or_exhibition_mention",
                        "url": "https://lt.linkedin.com/company/kamiteka",
                        "excerpt": "Eckert упоминался в ранее изученных выставочных и корпоративных материалах KAMITEKA. Требуется независимое подтверждение дилерского статуса.",
                    },
                ],
            },
            {
                "name": "KAMITEKA — спецификация оборудования LeMans PRO",
                "ok": True,
                "results": [
                    {
                        "name": "Raycus",
                        "entity_type": "brand",
                        "role": "Производитель лазерного источника, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "В спецификации LeMans PRO Raycus указан как один из вариантов источника лазера.",
                    },
                    {
                        "name": "MAX",
                        "entity_type": "brand",
                        "role": "Производитель лазерного источника, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "В спецификации LeMans PRO MAX указан как один из вариантов источника лазера.",
                    },
                    {
                        "name": "Raytools",
                        "entity_type": "brand",
                        "role": "Производитель лазерной режущей головки, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "Raytools указан в спецификации LeMans PRO как вариант режущей головки.",
                    },
                    {
                        "name": "Inovance",
                        "entity_type": "brand",
                        "role": "Производитель сервоприводов, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "Inovance указан в спецификации LeMans PRO в разделе servo motors and drivers.",
                    },
                    {
                        "name": "Techmech",
                        "entity_type": "brand",
                        "role": "Производитель редукторов, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "Techmech указан в спецификации LeMans PRO в разделе speed reducers.",
                    },
                    {
                        "name": "SMC",
                        "entity_type": "brand",
                        "role": "Производитель пневматических компонентов, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "SMC указан в спецификации LeMans PRO среди пневматических компонентов.",
                    },
                    {
                        "name": "AirTAC",
                        "entity_type": "brand",
                        "role": "Производитель пневматических компонентов, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "AirTAC указан в спецификации LeMans PRO среди пневматических компонентов.",
                    },
                    {
                        "name": "TONGFEI",
                        "entity_type": "brand",
                        "role": "Производитель промышленного чиллера, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "TONGFEI указан в спецификации LeMans PRO в разделе water chiller.",
                    },
                    {
                        "name": "SCHNEIDER",
                        "entity_type": "brand",
                        "role": "Производитель электротехнических компонентов, указан в спецификации LeMans; партнёрский договор не подтверждён",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "SCHNEIDER указан в спецификации LeMans PRO среди электрических компонентов.",
                    },
                    {
                        "name": "FSCUT",
                        "entity_type": "brand",
                        "role": "Система CNC-управления, указанная в спецификации LeMans; связь с BOCHU хранится отдельным finding",
                        "confidence": "medium",
                        "verification_status": "component_in_product_spec",
                        "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
                        "excerpt": "В спецификации LeMans PRO перечислены системы FSCUT разных серий.",
                    },
                ],
            },
        ],
    }
    saved = save_research_report(report)
    return {"status": "loaded", **saved}
