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

        # Append newly discovered partner evidence as a separate idempotent run.
        # This path also runs on installations where the original seed is already present.
        supplement_id = "kamiteka-partners-supplement-20261227"
        with get_db() as conn:
            supplement_exists = conn.execute(
                "SELECT 1 FROM ci_research_runs WHERE id=?", (supplement_id,)
            ).fetchone()
        if not supplement_exists:
            supplement = {
                "run_id": supplement_id,
                "company": "MB KAMITEKA",
                "name_variants": ["MB KAMITEKA", "KAMITEKA"],
                "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA",
                             "registration_number": "304256548",
            "company_code": "304256548", "jurisdiction": "LT"},
                "discovered_domain": "kamiteka.eu",
                "scope": "partners",
                "status": "completed",
                "started_at": "2026-12-27T00:00:00+00:00",
                "summary": {
                    "research_scope": "partners_only",
                    "note": "Дополнительная фиксация новых публичных свидетельств. Каталог и проекты подтверждают коммерческое присутствие/поставку оборудования, но сами по себе не доказывают эксклюзивную или действующую авторизацию."
                },
                "sources": [
                    {
                        "name": "TECH INDUSTRY 2025 — каталог участника KAMITEKA",
                        "ok": True,
                        "results": [
                            {
                                "name": "KIMLA", "entity_type": "brand",
                                "role": "Бренд в торговом портфеле KAMITEKA; на сайте также опубликованы проекты с оборудованием KIMLA",
                                "confidence": "medium", "verification_status": "portfolio_listed",
                                "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
                                "excerpt": "Каталог выставки TECH INDUSTRY 2025 указывает KIMLA среди торговых марок KAMITEKA. Отдельная страница проектов KAMITEKA показывает поставки/установки KIMLA PowerCut 3015 и KIMLA 2141 в Литве. Это подтверждает коммерческое присутствие бренда, но не устанавливает эксклюзивность или актуальный статус официального дистрибьютора."
                            },
                            {
                                "name": "Eckert", "entity_type": "brand",
                                "role": "Бренд в торговом портфеле KAMITEKA; опубликован проект с оборудованием Eckert Sapphire Plasma",
                                "confidence": "medium", "verification_status": "portfolio_listed",
                                "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
                                "excerpt": "Каталог TECH INDUSTRY 2025 перечисляет Eckert среди торговых марок KAMITEKA; сайт KAMITEKA отдельно показывает проект Eckert Sapphire Plasma от 15.12.2023. Это свидетельство коммерческой связи, но не независимое подтверждение дилерского договора."
                            },
                            {
                                "name": "Transfluid", "entity_type": "brand",
                                "role": "Указан в каталоге KAMITEKA и назван trusted partner руководителем компании; текущая территория дистрибуции требует проверки",
                                "confidence": "medium", "verification_status": "company_claimed",
                                "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
                                "excerpt": "Каталог TECH INDUSTRY 2025 включает Transfluid в перечень торговых марок KAMITEKA. Руководитель KAMITEKA также публично назвал Transfluid trusted partner на EuroBLECH 2026. Однако официальный sales network Transfluid сейчас указывает Tapimer Oy для Эстонии, Финляндии, Латвии и Литвы; KAMITEKA в найденном списке не указана. Нельзя автоматически считать KAMITEKA официальным эксклюзивным дистрибьютором Transfluid в Балтии."
                            }
                        ]
                    },
                    {
                        "name": "KAMITEKA — опубликованные проекты с оборудованием",
                        "ok": True,
                        "results": [
                            {
                                "name": "KIMLA", "entity_type": "brand",
                                "role": "Поставка/установка оборудования KIMLA в Литве; проектные свидетельства 2022–2023 годов",
                                "confidence": "medium", "verification_status": "project_delivery_evidence",
                                "url": "https://kamiteka.eu/projects",
                                "excerpt": "Портфолио проектов KAMITEKA перечисляет KIMLA PowerCut 3015 (13.07.2022), KIMLA 2141 Linear (10.03.2023) и KIMLA 2141 5D (15.11.2023), с техническими характеристиками установленных станков. Это сильнее простого упоминания бренда, но не доказывает текущую авторизацию."
                            },
                            {
                                "name": "Eckert", "entity_type": "brand",
                                "role": "Проект с оборудованием Eckert Sapphire Plasma в Литве",
                                "confidence": "medium", "verification_status": "project_delivery_evidence",
                                "url": "https://kamiteka.eu/projects",
                                "excerpt": "Портфолио KAMITEKA содержит проект Eckert Sapphire Plasma от 15.12.2023. Подтверждает проектное/коммерческое взаимодействие, но не условия дилерского договора."
                            },
                            {
                                "name": "HWACHEON", "entity_type": "brand",
                                "role": "Проектная поставка HWACHEON VESTA-1000+ и наличие оборудования HWACHEON в текущем каталоге продуктов",
                                "confidence": "medium", "verification_status": "project_delivery_evidence",
                                "url": "https://kamiteka.eu/projects",
                                "excerpt": "Портфолио KAMITEKA указывает проект HWACHEON VESTA-1000+ от 12.12.2023. Текущий каталог продукции KAMITEKA также перечисляет CNC-центры HWACHEON VESTA и токарные центры CUTEX. Это свидетельствует о коммерческом предложении/поставке, но не подтверждает территориальную эксклюзивность или действующий статус авторизованного дилера."
                            },
                            {
                                "name": "VOLTER", "entity_type": "brand",
                                "role": "Поставка/установка VOLTER L6020 в Литве; проектное свидетельство 2023 года",
                                "confidence": "medium", "verification_status": "project_delivery_evidence",
                                "url": "https://kamiteka.eu/projects",
                                "excerpt": "Портфолио KAMITEKA перечисляет проект VOLTER L6020 от 20.01.2023 с техническими характеристиками. Это подтверждает коммерческую поставку/установку оборудования, но не текущую эксклюзивную авторизацию."
                            }
                        ]
                    },
                    {
                        "name": "Transfluid — официальный международный Sales Network",
                        "ok": True,
                        "results": [
                            {
                                "name": "Tapimer Oy", "entity_type": "organization",
                                "role": "Указан Transfluid как дистрибьютор для Эстонии, Финляндии, Латвии и Литвы; это территориальный контекст, а не установленная связь Tapimer с KAMITEKA",
                                "confidence": "high", "verification_status": "manufacturer_listed_territorial_context",
                                "url": "https://www.transfluid.eu/en/sales-network/",
                                "excerpt": "Официальная сеть продаж Transfluid перечисляет Tapimer Oy как дистрибьютора для Estonia, Finland, Latvia и Lithuania. В доступном списке KAMITEKA не указана. Это не исключает отдельной продуктовой, субдилерской или проектной связи KAMITEKA с Transfluid, но требует уточнения объёма полномочий."
                            }
                        ]
                    },
                    {
                        "name": "KAMITEKA — текущий каталог продуктов",
                        "ok": True,
                        "results": [
                            {
                                "name": "HWACHEON", "entity_type": "brand",
                                "role": "Бренд представлен в текущем продуктовом каталоге KAMITEKA: CNC machining centres и turning centres",
                                "confidence": "medium", "verification_status": "portfolio_listed",
                                "url": "https://kamiteka.eu/products",
                                "excerpt": "Страница продуктов KAMITEKA включает модели HWACHEON VESTA-1300, VESTA-1000, VESTA-660 и CUTEX-240/180/160. Наличие в каталоге подтверждает коммерческое предложение, но не само по себе официальный статус дистрибьютора."
                            }
                        ]
                    }
                ]
            }
            supplement_saved = save_research_report(supplement)
        else:
            supplement_saved = {"status": "already_loaded", "run_id": supplement_id}

        # User-provided OSINT leads and current official-site portfolio snapshot.
        # Personal/private identifiers from third-party data dumps are intentionally
        # excluded; only corporate contact and company infrastructure are retained.
        osint_id = "kamiteka-osint-leads-and-site-portfolio-20261228"
        with get_db() as conn:
            osint_exists = conn.execute(
                "SELECT 1 FROM ci_research_runs WHERE id=?", (osint_id,)
            ).fetchone()
        if not osint_exists:
            osint_report = {
                "run_id": osint_id,
                "company": "MB KAMITEKA",
                "name_variants": ["MB KAMITEKA", "KAMITEKA"],
                "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA",
                             "registration_number": "304256548", "jurisdiction": "LT"},
                "discovered_domain": "kamiteka.eu",
                "scope": "partners",
                "status": "completed",
                "started_at": "2026-12-28T00:00:00+00:00",
                "summary": {
                    "research_scope": "corporate_osint_and_partner_portfolio",
                    "note": "Сохранены корпоративные зацепки из пользовательской многоточечной OSINT-выгрузки и снимок публичного каталога. Для OSINT-выгрузки исходные URL не предоставлены; геолокация IP и связь контактного имени не проверены независимо. Частные идентификаторы, дата рождения, гостиничные записи, личные номера и Telegram ID не импортируются."
                },
                "sources": [
                    {
                        "name": "Пользовательская OSINT-выгрузка — корпоративные инфраструктура и контакт",
                        "ok": True,
                        "results": [
                            {
                                "name": "212.24.97.17",
                                "entity_type": "infrastructure",
                                "role": "IP-адрес, указанный в пользовательской выгрузке как связанный с kamiteka.eu; геолокация Вильнюс и провайдер Interneto vizija пока не проверены",
                                "confidence": "low",
                                "verification_status": "user_supplied_unverified",
                                "excerpt": "В пользовательской OSINT-выгрузке для домена kamiteka.eu указан IP 212.24.97.17; также приведены Vilnius, Lithuania, UAB Interneto vizija / AS212531 и обратное имя nr6u.l.dedikuoti.lt. Это зафиксировано как непроверенная техническая зацепка; IP-геолокация не равна юридическому или фактическому адресу компании."
                            },
                            {
                                "name": "info@kamiteka.eu",
                                "entity_type": "corporate_contact",
                                "role": "Корпоративный почтовый адрес, повторно встречающийся в нескольких пользовательских источниках",
                                "confidence": "medium",
                                "verification_status": "user_supplied_multi_source_lead",
                                "excerpt": "Пользователь сообщает о повторном обнаружении info@kamiteka.eu в нескольких независимых точках информации. Это корпоративный контактный адрес; конкретные регистрации сторонних сервисов и их первичные страницы в этой записи не приложены."
                            },
                            {
                                "name": "Ivan Savickij — возможная связь с info@kamiteka.eu",
                                "entity_type": "person_association_candidate",
                                "role": "Неподтверждённая гипотеза о профессиональной связи имени с корпоративным адресом KAMITEKA",
                                "confidence": "low",
                                "verification_status": "candidate_unverified",
                                "excerpt": "В предоставленной пользователем агрегированной выгрузке имя Ivan Savickij сопоставлено с адресом info@kamiteka.eu. Первичные URL и метод сопоставления не представлены; запись является только кандидатом на проверку и не устанавливает владение почтой, должность или личность."
                            }
                        ]
                    },
                    {
                        "name": "KAMITEKA — официальный раздел Our partners",
                        "ok": True,
                        "url": "https://kamiteka.eu/",
                        "results": [{
                            "name": "Our partners — четыре логотипа партнёров",
                            "entity_type": "partner_section_observation",
                            "role": "Главная страница KAMITEKA выделяет четыре партнёрских логотипа; названия логотипов требуют отдельного визуального извлечения",
                            "confidence": "high",
                            "verification_status": "official_site_section_observed_names_pending",
                            "url": "https://kamiteka.eu/",
                            "excerpt": "На официальной главной странице kamiteka.eu присутствует отдельный раздел Our partners. В текущем текстовом представлении страницы отображается заголовок раздела, но названия четырёх логотипов не извлекаются; они не подменяются предположениями."
                        }]
                    },
                    {
                        "name": "KAMITEKA — All Products / фильтр Brand",
                        "ok": True,
                        "url": "https://kamiteka.eu/products",
                        "results": [
                            {"name": "LeMans", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд LeMans присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "KIMLA", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд KIMLA присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Volter", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Volter присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "IECHO", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд IECHO присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Hwacheon", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Hwacheon присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Eckert", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Eckert присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "ABB", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд ABB присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Transfluid", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Transfluid присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Kayakocvib", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Kayakocvib присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Ozgenc Makina", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Ozgenc Makina присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Thunder Laser", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Thunder Laser присутствует в фильтре Brand каталога All Products KAMITEKA; отдельно имеется подтверждение представительства в Литве на сайте производителя."},
                            {"name": "Tigemma", "entity_type": "brand", "role": "Бренд в официальном каталоге продукции KAMITEKA", "confidence": "high", "verification_status": "official_catalog_listed", "url": "https://kamiteka.eu/products", "excerpt": "Бренд Tigemma присутствует в фильтре Brand каталога All Products KAMITEKA. Каталожное присутствие само по себе не доказывает отдельный договор партнёрства."},
                            {"name": "Other manufacturers", "entity_type": "catalog_category", "role": "Категория каталога для прочих производителей, а не отдельный бренд или компания", "confidence": "high", "verification_status": "official_catalog_category", "url": "https://kamiteka.eu/products", "excerpt": "В каталоге All Products имеется отдельная категория Other manufacturers; это агрегирующая категория, а не название производителя."}
                        ]
                    }
                ]
            }
            osint_saved = save_research_report(osint_report)
        else:
            osint_saved = {"status": "already_loaded", "run_id": osint_id}

        return {"status": "already_loaded", "run_id": RUN_ID,
                "evidence_backfilled": bool(finding),
                "supplement": supplement_saved,
                "osint_leads": osint_saved}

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


def load_kamiteka_contact_seed():
    """Persist public KAMITEKA contact points and separately marked digital leads."""
    run_id = "kamiteka-public-contact-identifiers-20261228"
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM ci_research_runs WHERE id=?", (run_id,)).fetchone()
    if exists:
        return {"status": "already_loaded", "run_id": run_id}
    report = {
        "run_id": run_id, "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA",
                     "registration_number": "304256548", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu", "scope": "public_contact_identifiers",
        "status": "completed", "started_at": "2026-12-28T00:00:00+00:00",
        "summary": {"research_scope": "public_business_contacts_and_unverified_digital_leads",
                    "note": "Официально опубликованные деловые телефоны отделены от Telegram-идентификаторов, для которых независимое подтверждение связи с компанией отсутствует."},
        "sources": [
            {"name": "KAMITEKA — официальная страница контактов", "ok": True,
             "url": "https://kamiteka.eu/ru/contacts", "results": [{
                "name": "+370 633 33382", "entity_type": "contact_phone",
                "role": "Официальный общий телефон MB KAMITEKA, опубликованный на странице контактов",
                "confidence": "high", "verification_status": "officially_published",
                "url": "https://kamiteka.eu/ru/contacts",
                "excerpt": "На официальной странице контактов KAMITEKA номер +370 633 33382 указан в контактном блоке MB KAMITEKA."
             }, {
                "name": "763333382", "entity_type": "contact_phone",
                "role": "Сырой номер из ранее предоставленного OSINT-экспорта; формат и связь с официальным контактом не подтверждены",
                "confidence": "low", "verification_status": "unverified_lead",
                "url": "https://kamiteka.eu/ru/contacts",
                "excerpt": "Значение 763333382 сохранено в исходном виде из ранее предоставленного экспорта. На официальной странице контактов оно в таком формате не опубликовано; не объединять с +370 633 33382 без дополнительной проверки."
             }]},
            {"name": "LeMans GENIUS series catalogue — контактные данные", "ok": True,
             "url": "https://kamiteka.eu/upload/file/%5B2024.07.29%5D%20LeMans%20GENIUS%20series%20catalogue.pdf#page=14",
             "results": [{
                "name": "+971 58 585 7473", "entity_type": "contact_phone",
                "role": "Телефон UAE, опубликованный в каталоге LeMans; территориальная роль указана в самом каталоге",
                "confidence": "high", "verification_status": "officially_published",
                "url": "https://kamiteka.eu/upload/file/%5B2024.07.29%5D%20LeMans%20GENIUS%20series%20catalogue.pdf#page=14",
                "excerpt": "В разделе Contact Information каталога LeMans GENIUS указан телефон United Arab Emirates: +971 58 5857473."
             }, {
                "name": "971585875473", "entity_type": "contact_phone",
                "role": "Сырой вариант телефона UAE из ранее предоставленного экспорта; не совпадает с написанием в найденном каталоге",
                "confidence": "low", "verification_status": "source_discrepancy",
                "url": "https://kamiteka.eu/upload/file/%5B2024.07.29%5D%20LeMans%20GENIUS%20series%20catalogue.pdf#page=14",
                "excerpt": "В ранее предоставленном экспорте сохранено значение 971585875473. Каталог GENIUS печатает +971 58 5857473; расхождение сохранено явно и требует сверки, автоматическая нормализация запрещена."
             }]},
            {"name": "LeMans Pipe/Tube catalogue — контактные данные", "ok": True,
             "url": "https://kamiteka.eu/upload/file/%5B2024.07.19%5D%20LeMans%20Pipe%3ATube%20Fiber%20Solutions.pdf#page=1",
             "results": [{
                "name": "+971 58 587 5473", "entity_type": "contact_phone",
                "role": "Альтернативный вариант телефона UAE, опубликованный в другом каталоге LeMans; расхождение с каталогом GENIUS требует сверки",
                "confidence": "medium", "verification_status": "source_discrepancy",
                "url": "https://kamiteka.eu/upload/file/%5B2024.07.19%5D%20LeMans%20Pipe%3ATube%20Fiber%20Solutions.pdf#page=1",
                "excerpt": "В каталоге LeMans Pipe/Tube в контактном блоке United Arab Emirates напечатан номер +971 58 5875473. Он отличается от номера в каталоге GENIUS и не должен автоматически объединяться с ним."
             }]},
            {"name": "Telegram — публичный профиль и ранее предоставленные цифровые зацепки", "ok": True,
             "url": "https://t.me/Ivan_Savicki_Kamiteka", "results": [
                {"name": "@Ivan_Savicki_Kamiteka", "entity_type": "telegram_account",
                 "role": "Публичный Telegram username, сохранённый как цифровая зацепка; принадлежность и официальный статус канала не подтверждены",
                 "confidence": "low", "verification_status": "unverified_lead",
                 "url": "https://t.me/Ivan_Savicki_Kamiteka",
                 "excerpt": "Username взят из ранее предоставленного OSINT-экспорта. Ссылка ведёт на публичный Telegram-профиль, но сама по себе не подтверждает связь аккаунта с MB KAMITEKA."},
                {"name": "7672713716", "entity_type": "telegram_id",
                 "role": "Числовой Telegram ID из ранее предоставленного OSINT-экспорта; соответствие username и принадлежность компании не подтверждены",
                 "confidence": "low", "verification_status": "unverified_lead",
                 "url": "https://t.me/Ivan_Savicki_Kamiteka",
                 "excerpt": "ID сохранён как отдельная непроверенная зацепка. URL username не доказывает соответствие этому числовому ID."},
                {"name": "642553337", "entity_type": "telegram_id",
                 "role": "Числовой Telegram ID из ранее предоставленного OSINT-экспорта; соответствие username и принадлежность компании не подтверждены",
                 "confidence": "low", "verification_status": "unverified_lead",
                 "url": "https://t.me/Ivan_Savicki_Kamiteka",
                 "excerpt": "ID сохранён как отдельная непроверенная зацепка. URL username не доказывает соответствие этому числовому ID."}
             ]}
        ]
    }
    saved = save_research_report(report)
    return {"status": "loaded", "run_id": run_id, **saved}


def load_kamiteka_profile_seed():
    """Persist registry-derived identity and activity classification for MB KAMITEKA."""
    run_id = "kamiteka-company-profile-registry-20261228"
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM ci_research_runs WHERE id=?", (run_id,)).fetchone()
    if exists:
        return {"status": "already_loaded", "run_id": run_id}

    profile_sources = [
        {
            "name": "Rekvizitai.lt — юридическая запись и EVRK",
            "url": "https://rekvizitai.vz.lt/ru/company/kamiteka/juridinis-asmuo/",
            "status": "registry_derived",
            "excerpt": "Указаны код предприятия 304256548, регистрация 16.05.2016, правовая форма Mažoji bendrija, VAT LT100010424212 и основная деятельность по EVRK 2.1: оптовая торговля станками (46.62.00). Страница ссылается на Registrų centras, VIRSIS и Valstybės duomenų agentūra."
        },
        {
            "name": "Okredo — карточка MB KAMITEKA",
            "url": "https://okredo.com/lt-lt/imone/mb-kamiteka-304256548",
            "status": "business_registry_aggregator",
            "excerpt": "Сверяет код 304256548, VAT LT100010424212, дату регистрации 16.05.2016, правовую форму Mažoji bendrija, статус Veikiantis и EVRK 46.62.00 — Staklių didmeninė prekyba."
        },
        {
            "name": "KAMITEKA — официальный сайт",
            "url": "https://kamiteka.eu/",
            "status": "company_published",
            "excerpt": "Официальный сайт описывает поставку промышленного оборудования, металлообрабатывающих станков, лазерных решений и автоматизацию производств. Это описание фактического предложения компании, а не замена зарегистрированного EVRK."
        },
        {
            "name": "KAMITEKA — официальные контакты",
            "url": "https://kamiteka.eu/ru/contacts",
            "status": "company_published",
            "excerpt": "Официальная контактная страница компании; используется для сверки домена и корпоративной идентичности."
        }
    ]
    report = {
        "run_id": run_id,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "MB Kamiteka"],
        "identity": {
            "legal_name": "MB Kamiteka",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "company_code": "304256548",
            "jurisdiction": "LT",
            "country": "Литва",
            "country_code": "LT",
            "legal_form": "Mažoji bendrija (MB) — малое товарищество",
            "registration_status": "Действующая; специальный статус ликвидации или банкротства в доступной записи не указан",
            "founded": "2016-05-16",
            "registration_date": "2016-05-16",
            "vat_number": "LT100010424212",
            "industry": "Оптовая торговля станками и промышленным оборудованием",
            "sector": "Оптовая торговля промышленным оборудованием",
            "economic_activity_code": "46.62.00",
            "evrk_code": "46.62.00",
            "economic_activity_name": "Staklių didmeninė prekyba — оптовая торговля станками",
            "industry_classification": "EVRK 2.1 / NACE Rev. 2.1",
            "registered_address": "Savanorių pr. 151, LT-03150, Vilnius, Lithuania",
            "headquarters": "Vilnius, Lithuania",
            "website": "https://kamiteka.eu/",
            "description": "Литовская компания, специализирующаяся на оптовых поставках металлообрабатывающих станков и промышленного оборудования, включая CNC-фрезерные и токарные станки, лазерную и плазменную резку, гибочное оборудование, лазерную сварку и решения для автоматизации производства.",
            "legal_record_source": "Rekvizitai.lt; данные юридического лица со ссылкой на Registrų centras (VĮ Registrų centras) и VIRSIS",
            "profile_sources": profile_sources
        },
        "discovered_domain": "kamiteka.eu",
        "scope": "company_profile",
        "status": "completed",
        "started_at": "2026-12-28T00:00:00+00:00",
        "summary": {
            "research_scope": "registry_identity_and_activity_classification",
            "note": "Краткий профиль дополнен юридической формой, датой регистрации, VAT-кодом и классификацией EVRK 46.62.00. Зарегистрированная основная деятельность отделена от более широкого фактического ассортимента на сайте. Источники и пределы проверки указаны в profile_sources."
        },
        "sources": []
    }
    saved = save_research_report(report)
    return {"status": "loaded", "run_id": run_id, **saved}



def load_kamiteka_partner_verification_seed():
    """Persist newly checked manufacturer and historical partner evidence idempotently."""
    run_id = "kamiteka-partner-verification-20261228-v2"
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM ci_research_runs WHERE id=?", (run_id,)).fetchone()
    if exists:
        return {"status": "already_loaded", "run_id": run_id}

    report = {
        "run_id": run_id,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA"],
        "identity": {
            "legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA",
            "registration_number": "304256548", "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "scope": "partner_verification",
        "status": "completed",
        "started_at": "2026-12-28T00:00:00+00:00",
        "summary": {
            "research_scope": "manufacturer_primary_source_and_historical_partner_checks",
            "note": "Статусы отражают тип и период доказательства. Текущая запись производителя отделена от заявления самой KAMITEKA и исторического стороннего сообщения; отсутствие названия в одном публичном списке не трактуется как доказательство отсутствия любых договорных отношений."
        },
        "sources": [
            {
                "name": "Thunder Laser Europe — официальный список контактов по странам",
                "ok": True,
                "url": "https://eu.thunderlaser.com/contact-us/",
                "results": [{
                    "name": "Thunder Laser", "entity_type": "brand",
                    "role": "KAMITEKA указана самим производителем как контактная компания для Литвы",
                    "territory": "Lithuania", "period": "Страница проверена 2026-12-28",
                    "source_type": "manufacturer_primary_source",
                    "confidence": "high", "verification_status": "manufacturer_verified",
                    "url": "https://eu.thunderlaser.com/contact-us/",
                    "excerpt": "В разделе Lithuania официальной страницы Thunder Laser Europe указана MAZOJI BENDRIJA KAMITEKA, телефон +370 633 33382, email info@kamiteka.eu, контакт Ivan Savickij и VAT LT100010424212. Это подтверждает опубликованную производителем контактную/представительскую роль в Литве; не доказывает эксклюзивность или условия договора."
                }]
            },
            {
                "name": "Ivan Savickij / KAMITEKA — публичное заявление об авторизации BOCHU",
                "ok": True,
                "url": "https://lt.linkedin.com/company/kamiteka",
                "results": [{
                    "name": "BOCHU", "entity_type": "brand",
                    "role": "KAMITEKA заявляет об авторизации представителя BOCHU; отдельно заявлена продажа wear parts в Чехии и Словакии через KAMITEKA CZ",
                    "territory": "Czech Republic and Slovakia for wear-parts sales; broader representative territory not specified",
                    "period": "Публикации проверены 2026-12-28; точная дата начала и срок полномочий не установлены",
                    "source_type": "company_self_claim",
                    "confidence": "medium", "verification_status": "company_claimed_unverified",
                    "url": "https://lt.linkedin.com/company/kamiteka",
                    "excerpt": "Публичные публикации Ivan Savickij на странице KAMITEKA утверждают, что компания стала authorized BOCHU representative, а KAMITEKA CZ авторизована для продажи wear parts в Чехии и Словакии. Это заявление стороны KAMITEKA; независимое подтверждение BOCHU с точной ролью и территорией пока не найдено."
                }]
            },
            {
                "name": "JUMSINFO — отраслевое интервью о представителях Kimla и Warcom",
                "ok": True,
                "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                "results": [
                    {
                        "name": "KIMLA", "entity_type": "brand",
                        "role": "KAMITEKA названа уполномоченным представителем Kimla в странах Балтии",
                        "territory": "Baltic States", "period": "Публикация от 2019-05-23; актуальность на 2026 год не установлена",
                        "source_type": "third_party_historical_industry_publication",
                        "confidence": "medium", "verification_status": "historical_claim",
                        "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                        "excerpt": "Отраслевое издание в материале от 23.05.2019 называет MB KAMITEKA уполномоченным представителем Kimla (Польша) в странах Балтии. Это независимое историческое сообщение, но не текущий первоисточник производителя."
                    },
                    {
                        "name": "WARCOM", "entity_type": "brand",
                        "role": "KAMITEKA названа уполномоченным представителем Warcom в странах Балтии",
                        "territory": "Baltic States", "period": "Публикация от 2019-05-23; актуальность на 2026 год не установлена",
                        "source_type": "third_party_historical_industry_publication",
                        "confidence": "medium", "verification_status": "historical_claim",
                        "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                        "excerpt": "Отраслевое издание в материале от 23.05.2019 называет MB KAMITEKA уполномоченным представителем Warcom (Италия) в странах Балтии. Это независимое историческое сообщение, но не текущий первоисточник производителя."
                    }
                ]
            },
            {
                "name": "KAMITEKA — официальный раздел Our partners",
                "ok": True,
                "url": "https://kamiteka.eu/",
                "results": [
                    {
                        "name": "Thunder Laser", "entity_type": "brand",
                        "role": "Указан в разделе Our partners на сайте KAMITEKA; отдельно подтверждена производителем контактная/представительская роль KAMITEKA в Литве",
                        "territory": "Lithuania (manufacturer contact listing); broader partner territory not stated",
                        "period": "Официальная страница KAMITEKA проверена 2026-12-28",
                        "source_type": "company_site_partner_section",
                        "confidence": "high", "verification_status": "company_claimed_unverified",
                        "url": "https://kamiteka.eu/",
                        "excerpt": "Thunder Laser указан в блоке Our partners на главной странице KAMITEKA. Отдельная страница Thunder Laser Europe указывает KAMITEKA как контактную компанию в Литве."
                    },
                    {
                        "name": "Tigemma", "entity_type": "brand",
                        "role": "Указан в разделе Our partners; фильтрационное оборудование Tigemma представлено в каталоге KAMITEKA",
                        "territory": "Не указана",
                        "period": "Официальная страница KAMITEKA проверена 2026-12-28",
                        "source_type": "company_site_partner_section",
                        "confidence": "high", "verification_status": "company_claimed_unverified",
                        "url": "https://kamiteka.eu/",
                        "excerpt": "Tigemma указан KAMITEKA в разделе Our partners. Каталог KAMITEKA содержит TIGTOWER, TFS и TFD; это подтверждает коммерческое предложение продукции, но не раскрывает эксклюзивность и территорию полномочий."
                    },
                    {
                        "name": "Özgenç Makina", "entity_type": "brand",
                        "role": "Указан в разделе Our partners; оборудование для оконных профилей представлено в каталоге KAMITEKA",
                        "territory": "Не указана",
                        "period": "Официальная страница KAMITEKA проверена 2026-12-28",
                        "source_type": "company_site_partner_section",
                        "confidence": "high", "verification_status": "company_claimed_unverified",
                        "url": "https://kamiteka.eu/",
                        "excerpt": "Özgenç Makina указан KAMITEKA в разделе Our partners. В каталоге KAMITEKA представлены станки Özgenç Makina для PVC- и алюминиевых оконных профилей; это заявление самой KAMITEKA о партнёрской связи, а не независимая авторизация производителя."
                    },
                    {
                        "name": "KIMLA", "entity_type": "brand",
                        "role": "Указан в разделе Our partners; станки KIMLA представлены в каталоге KAMITEKA",
                        "territory": "Не указана на странице Our partners",
                        "period": "Официальная страница KAMITEKA проверена 2026-12-28; отдельное историческое отраслевое упоминание относится к 2019 году",
                        "source_type": "company_site_partner_section",
                        "confidence": "high", "verification_status": "company_claimed_unverified",
                        "url": "https://kamiteka.eu/",
                        "excerpt": "KIMLA указан KAMITEKA в разделе Our partners. Каталог содержит волоконные лазеры, фрезерные и 5-осевые станки KIMLA. Отраслевое издание 2019 года также называло KAMITEKA представителем KIMLA в странах Балтии, но актуальность статуса требует подтверждения производителем."
                    }
                ]
            },
            {
                "name": "KAMITEKA — каталог All Products, фильтр Brand",
                "ok": True,
                "url": "https://kamiteka.eu/products",
                "results": [
                    {
                        "name": "Volter", "entity_type": "brand", "role": "Бренд в фильтре каталога оборудования KAMITEKA",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "Volter присутствует в фильтре Brand и в категории CNC Routers. Каталожное присутствие само по себе не подтверждает дилерский договор."
                    },
                    {
                        "name": "IECHO", "entity_type": "brand", "role": "Бренд в фильтре каталога оборудования KAMITEKA",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "IECHO присутствует в фильтре Brand и представлен цифровыми режущими системами. Каталожное присутствие не подтверждает официальную авторизацию."
                    },
                    {
                        "name": "Hwacheon", "entity_type": "brand", "role": "Бренд в фильтре каталога KAMITEKA; представлены CNC machining centers",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "Каталог KAMITEKA содержит модели Hwacheon VESTA и CUTEX и показывает бренд в фильтре Brand."
                    },
                    {
                        "name": "Eckert", "entity_type": "brand", "role": "Бренд в фильтре каталога KAMITEKA; представлены плазменные станки",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "В каталоге KAMITEKA перечислены плазменные станки Eckert Sapphire, Ruby и Jantar."
                    },
                    {
                        "name": "ABB", "entity_type": "brand", "role": "Бренд в фильтре каталога KAMITEKA; представлены промышленные роботы",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "Каталог KAMITEKA включает промышленные роботы ABB и показывает бренд в фильтре Brand."
                    },
                    {
                        "name": "Transfluid", "entity_type": "brand", "role": "Бренд в фильтре каталога KAMITEKA; представлены трубогибочные и трубопроцессинговые станки",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "Каталог KAMITEKA перечисляет шесть моделей Transfluid для обработки труб. Это подтверждает предложение продукции, а не территориальные дилерские права."
                    },
                    {
                        "name": "Kayakocvib", "entity_type": "brand", "role": "Бренд в фильтре каталога KAMITEKA; представлены шлифовальные и финишные машины",
                        "territory": "Не указана", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_product_catalog", "confidence": "high", "verification_status": "portfolio_listed",
                        "url": "https://kamiteka.eu/products", "excerpt": "Каталог KAMITEKA содержит шесть серий Kayakocvib/Kayakocvid для финишной обработки и полировки."
                    },
                    {
                        "name": "LeMans", "entity_type": "brand", "role": "Собственный бренд KAMITEKA в каталоге оборудования",
                        "territory": "Собственный бренд компании", "period": "Каталог проверен 2026-12-28",
                        "source_type": "company_owned_brand", "confidence": "high", "verification_status": "own_brand",
                        "url": "https://kamiteka.eu/products", "excerpt": "LeMans широко представлен в каталоге KAMITEKA; по имеющимся материалам это собственный бренд KAMITEKA, поэтому он не считается внешним партнёром."
                    }
                ]
            }
        ]
    }
    saved = save_research_report(report)
    return {"status": "loaded", "run_id": run_id, **saved}
