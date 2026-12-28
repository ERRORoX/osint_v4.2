"""Idempotent official-site audit snapshot for MB KAMITEKA.

Persists catalog, partner-section, project, geography and corporate-profile
evidence into the existing Corporate Intelligence SQLite store.
Catalog presence and project delivery are deliberately NOT promoted to
manufacturer-verified partner status.
"""
from .database import get_db
from .corporate_store import save_research_report

RUN_ID = "kamiteka-official-site-audit-20261228"


def load_kamiteka_site_audit():
    with get_db() as conn:
        exists = conn.execute(
            "SELECT 1 FROM ci_research_runs WHERE id=?", (RUN_ID,)
        ).fetchone()
    if exists:
        return {"status": "already_loaded", "run_id": RUN_ID}

    catalog = [
        ("LeMans", 31), ("KIMLA", 5), ("Volter", 3), ("IECHO", 1),
        ("Hwacheon", 6), ("Eckert", 3), ("ABB", 4), ("Transfluid", 6),
        ("Kayakocvib", 6), ("Ozgenc Makina", 46), ("Thunder Laser", 3),
        ("Tigemma", 3),
    ]
    catalog_results = [{
        "name": name, "entity_type": "catalog_brand",
        "role": f"Бренд в фильтре каталога KAMITEKA; отображается {count} товарных позиций. Это подтверждает включение в ассортимент, но не официальный дилерский статус.",
        "confidence": "high", "verification_status": "official_catalog_listed",
        "url": "https://kamiteka.eu/products",
        "excerpt": f"В официальном фильтре Brand каталога All Products указано: {name} — {count} позиций. Всего каталог показывает 182 товара в 24 категориях. Каталожное присутствие не доказывает авторизацию, эксклюзивность или действующий договор."
    } for name, count in catalog]
    catalog_results.append({
        "name": "Other manufacturers", "entity_type": "catalog_bucket",
        "role": "Сводная категория каталога, не отдельная компания; 65 товарных позиций.",
        "confidence": "high", "verification_status": "official_catalog_category",
        "url": "https://kamiteka.eu/products",
        "excerpt": "Фильтр Brand показывает Other manufacturers — 65 позиций. Названия этих производителей не раскрыты в агрегированном фильтре; требуется извлечение из карточек товаров."
    })

    partner_results = [{
        "name": name, "entity_type": "partner_brand",
        "role": "Прямо включён в раздел Our partners на официальной главной странице KAMITEKA; это заявление самой KAMITEKA, независимое подтверждение производителя проверяется отдельно.",
        "confidence": "high", "verification_status": "company_claimed_partner",
        "url": "https://kamiteka.eu/",
        "excerpt": f"Раздел Our partners главной страницы KAMITEKA визуально перечисляет {name} среди партнёров. Это первичное свидетельство заявления KAMITEKA, но не подтверждение со стороны самого производителя."
    } for name in ("Thunder Laser", "Tigemma", "Ozgenc Makina", "KIMLA")]

    project_results = [
        {"name": "KIMLA", "entity_type": "project_delivery_brand",
         "role": "Публично показаны проекты с оборудованием KIMLA в Литве (2022–2024). Коммерческая/проектная связь; дилерский мандат не установлен.",
         "confidence": "high", "verification_status": "project_delivery_evidence",
         "url": "https://kamiteka.eu/projects",
         "excerpt": "В проектном портфолио есть KIMLA PowerCut 3015 (июль 2022), KIMLA 2141 Linear (февраль и март 2023), KIMLA 2141 5D (ноябрь 2023), KIMLA BPF1216 и KIMLA BPF2131 (2024)."},
        {"name": "Volter", "entity_type": "project_delivery_brand",
         "role": "Публично показаны проекты с оборудованием Volter в Литве (2023–2025); дилерский мандат не установлен.",
         "confidence": "high", "verification_status": "project_delivery_evidence",
         "url": "https://kamiteka.eu/projects",
         "excerpt": "В портфолио указаны Volter L6020 (январь 2023), Volter L6020 (март 2024), Volter M3020 (март 2025)."},
        {"name": "Hwacheon", "entity_type": "project_delivery_brand",
         "role": "Публично показан проект Hwacheon VESTA1000+ и CUTEX; дилерский мандат не установлен.",
         "confidence": "high", "verification_status": "project_delivery_evidence",
         "url": "https://kamiteka.eu/projects",
         "excerpt": "В проектном портфолио есть Hwacheon VESTA1000+ (декабрь 2024) и Hwacheon CUTEX-180BL (октябрь 2024)."},
        {"name": "Eckert", "entity_type": "project_delivery_brand",
         "role": "Публично показан проект Eckert Sapphire Plasma в Литве; дилерский мандат не установлен.",
         "confidence": "high", "verification_status": "project_delivery_evidence",
         "url": "https://kamiteka.eu/projects",
         "excerpt": "Портфолио KAMITEKA содержит проект Eckert Sapphire Plasma, установленный в декабре 2023 года."},
        {"name": "LeMans", "entity_type": "project_delivery_brand",
         "role": "Наиболее часто встречающийся бренд в опубликованном портфолио и каталоге; статус владельца бренда/производственной группы требует отдельной проверки.",
         "confidence": "high", "verification_status": "project_delivery_evidence",
         "url": "https://kamiteka.eu/projects",
         "excerpt": "В портфолио опубликованы многочисленные установки LeMans в Литве в 2022–2025 годах. В размещённом KAMITEKA PDF LeMans описывается как группа производителей/производственная компания; это не доказывает, что бренд принадлежит KAMITEKA."}
    ]

    report = {
        "run_id": RUN_ID, "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA",
                     "registration_number": "304256548", "tax_id": "LT100010424212",
                     "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu", "scope": "official_site_audit",
        "status": "completed", "started_at": "2026-12-28T00:00:00+00:00",
        "summary": {
            "research_scope": "official_company_website_full_review",
            "note": "Снимок официального сайта на 2026-12-28. Статусы company_claimed_partner, official_catalog_listed и project_delivery_evidence не равны manufacturer_verified. 12 именованных марок в фильтре каталога, 65 позиций в Other manufacturers, 182 товара в 24 категориях. На главной заявлено 408 проектов, при этом текущая выдача проектов показывает 51 опубликованную карточку."
        },
        "sources": [
            {"name": "KAMITEKA — главная страница и Our partners", "ok": True,
             "url": "https://kamiteka.eu/", "results": partner_results + [
                 {"name": "Операционная география", "entity_type": "company_operating_footprint",
                  "role": "KAMITEKA заявляет работу в Литве, Латвии, Эстонии и Чехии.",
                  "confidence": "high", "verification_status": "company_claim",
                  "url": "https://kamiteka.eu/",
                  "excerpt": "Главная страница сообщает о 4 странах обслуживания и указывает, что инженеры устанавливают, обслуживают и ремонтируют оборудование, а также обучают операторов в Lithuania, Latvia, Estonia and Czechia."},
                 {"name": "Сервисные показатели", "entity_type": "company_service_claim",
                  "role": "Заявленные компанией SLA, гарантия и склад запчастей; требуют независимой проверки.",
                  "confidence": "high", "verification_status": "company_claim",
                  "url": "https://kamiteka.eu/",
                  "excerpt": "На главной странице заявлены: удалённая поддержка в течение 3 часов в рабочее время, доставка запчастей за 3 дня, SLA реакции сервиса 48 часов, стандартная гарантия 24 месяца с возможностью расширения."}
             ]},
            {"name": "KAMITEKA — All Products / Brand filter", "ok": True,
             "url": "https://kamiteka.eu/products", "results": catalog_results},
            {"name": "KAMITEKA — Project portfolio", "ok": True,
             "url": "https://kamiteka.eu/projects", "results": project_results + [
                 {"name": "Published project portfolio count", "entity_type": "company_operational_metric",
                  "role": "На странице проектов заголовок заявляет 408 проектов; текущий фильтр/список страницы показывает 51 результат.",
                  "confidence": "high", "verification_status": "company_claim_with_page_count_discrepancy",
                  "url": "https://kamiteka.eu/projects",
                  "excerpt": "Заголовок страницы: 408 projects from machine delivery to on-site service; метрики также показывают 408 completed projects. При этом блок All projects отображает 51 results и кнопку Show more projects. Необходимо различать заявленный совокупный показатель и число публично индексируемых карточек на странице."},
                 {"name": "Countries in project portfolio", "entity_type": "company_operating_footprint",
                  "role": "Страница проектов указывает Lithuania, Latvia, Estonia and Czechia.",
                  "confidence": "high", "verification_status": "company_claim",
                  "url": "https://kamiteka.eu/projects",
                  "excerpt": "Раздел Where we work перечисляет четыре страны: Lithuania (head office and service center in Vilnius), Latvia (sales and service engineers), Estonia (sales and service engineers), Czechia (business development and service)."}
             ]},
            {"name": "KAMITEKA — Contacts and country sales managers", "ok": True,
             "url": "https://kamiteka.eu/contacts", "results": [
                 {"name": "Czech office", "entity_type": "company_office",
                  "role": "Офис, указанный на официальной странице контактов KAMITEKA CZ; не считать автоматически отдельным юридическим лицом без проверки реестра.",
                  "confidence": "high", "verification_status": "company_published_office",
                  "url": "https://kamiteka.eu/contacts",
                  "excerpt": "Страница контактов указывает Czech office: Havelcova 70, 280 02 Kolín III, Czech Republic; email info@kamiteka.cz; региональный контакт Radim."},
                 {"name": "Regional sales structure", "entity_type": "company_sales_coverage",
                  "role": "Опубликована разбивка менеджеров по странам: Latvia, Lithuania, Estonia, Czech Republic.",
                  "confidence": "high", "verification_status": "company_published_contact_structure",
                  "url": "https://kamiteka.eu/contacts",
                  "excerpt": "На странице контактов есть таблица Sales managers by country с отдельными строками для Латвии, Литвы, Эстонии и Чехии. Это полезно для определения географии деятельности и последующего поиска локальных юридических/операционных связей."}
             ]},
            {"name": "KAMITEKA — About us and legal identity", "ok": True,
             "url": "https://kamiteka.eu/about-us", "results": [
                 {"name": "Spare parts warehouse claim", "entity_type": "company_operational_metric",
                  "role": "Заявленная стоимость складского запаса запчастей.",
                  "confidence": "high", "verification_status": "company_claim",
                  "url": "https://kamiteka.eu/about-us",
                  "excerpt": "Страница About us утверждает, что на складе компании хранится запас запчастей стоимостью €120,000."},
                 {"name": "Financial and insurance claims", "entity_type": "company_operational_claim",
                  "role": "Заявления о сертификате финансовой устойчивости и страховании ответственности.",
                  "confidence": "medium", "verification_status": "company_claim_requires_document",
                  "url": "https://kamiteka.eu/about-us",
                  "excerpt": "Страница About us заявляет о Financial Soundness Certificate и страховании деятельности в If Insurance. Для подтверждения нужны сами документы, номер полиса/сертификата и срок действия."},
                 {"name": "Registered address discrepancy", "entity_type": "corporate_identity_conflict",
                  "role": "Различие между публичным контактным адресом и адресом в privacy policy; требует проверки по литовскому реестру.",
                  "confidence": "high", "verification_status": "needs_registry_review",
                  "url": "https://kamiteka.eu/privacy-policy",
                  "excerpt": "Контакты сайта указывают Vilnius, Savanorių pr. 151, 03150; privacy policy называет MB Kamiteka и адрес Kuprioniškės, Vilties str. 11, ID 304256548, VAT LT100010424212. Контактный адрес и зарегистрированный адрес могут различаться; не объединять их как один тип адреса без реестровой проверки."}
             ]},
            {"name": "KAMITEKA — LeMans company PDF hosted on kamiteka.eu", "ok": True,
             "url": "https://kamiteka.eu/upload/file/%5B2024.07.19%5D%20LeMans%20Pipe%3ATube%20Fiber%20Solutions.pdf",
             "results": [
                 {"name": "LeMans manufacturer group", "entity_type": "manufacturer_identity_lead",
                  "role": "PDF описывает LeMans как группу производителей оборудования для обработки листового металла; это аргумент не считать LeMans собственным брендом KAMITEKA без дополнительных доказательств.",
                  "confidence": "medium", "verification_status": "manufacturer_identity_candidate",
                  "url": "https://kamiteka.eu/upload/file/%5B2024.07.19%5D%20LeMans%20Pipe%3ATube%20Fiber%20Solutions.pdf",
                  "excerpt": "В размещённом KAMITEKA PDF сказано, что LeMans group of manufacturers designs and manufactures sheet-metal processing equipment; также описана фабрика лазерного оборудования в Китае и приведены контакты LeMans по Литве, Латвии, Эстонии, Чехии и ОАЭ. Необходимо установить точное юридическое лицо производителя и договорную связь с MB KAMITEKA."}
             ]}
        ]
    }
    return save_research_report(report)
