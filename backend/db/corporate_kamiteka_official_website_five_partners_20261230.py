"""Канонический список пяти брендов из раздела Our partners на сайте KAMITEKA."""
import hashlib
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_official_website_five_partners_20261230-v1"
BRANDS = [
    "Thunder Laser",
    "TIGEMMA",
    "LeMans",
    "Özgenç Makina",
    "KIMLA",
]


def load_kamiteka_official_website_five_partners():
    """Заменяет расширенное досье KAMITEKA ровно пятью брендами с официальной страницы."""
    base_name = "KAMITEKA"
    company_id = hashlib.sha256(base_name.casefold().encode("utf-8")).hexdigest()[:24]
    with get_db() as conn:
        exists = conn.execute(
            "SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)
        ).fetchone()
        if exists:
            rows = conn.execute(
                "SELECT name FROM ci_findings WHERE company_id=?", (company_id,)
            ).fetchall()
            current_names = {str(row["name"]).casefold() for row in rows}
            expected_names = {brand.casefold() for brand in BRANDS}
            if len(rows) == len(BRANDS) and current_names == expected_names:
                return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": len(rows)}

        # Старые расширенные исследования удаляются из активного корпоративного
        # досье KAMITEKA. Связанные источники, доказательства и задачи удаляются
        # каскадно вместе с запусками; остальные компании не затрагиваются.
        old_runs = conn.execute(
            "SELECT id FROM ci_research_runs WHERE company_id=?", (company_id,)
        ).fetchall()
        for row in old_runs:
            conn.execute("DELETE FROM ci_research_runs WHERE id=?", (row["id"],))
        conn.execute("DELETE FROM ci_findings WHERE company_id=?", (company_id,))
        conn.execute("DELETE FROM ci_manual_tasks WHERE company_id=?", (company_id,))

    source_url = "https://kamiteka.eu/"
    results = []
    for brand in BRANDS:
        results.append({
            "name": brand,
            "entity_type": "partner",
            "role": "Бренд указан KAMITEKA в разделе «Our partners» на официальном сайте компании.",
            "description": "На главной странице KAMITEKA бренд представлен в разделе «Our partners». Это фиксирует публичное заявление самой KAMITEKA о партнёрской связи; отдельное подтверждение от производителя этим фактом не устанавливается.",
            "excerpt": "Главная страница KAMITEKA — раздел «Our partners»; отображается логотип бренда " + brand + ".",
            "url": source_url,
            "confidence": "Высокая — прямое наблюдение официального сайта KAMITEKA",
            "verification_status": "company_claim",
            "relationship_type": "указан в разделе «Our partners»",
            "source_type": "company_website_partner_section",
            "company_claim_status": "Указан на официальном сайте KAMITEKA в разделе «Our partners»",
            "observation_method": "Проверка главной страницы официального сайта KAMITEKA",
        })

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAŽOJI BENDRIJA KAMITEKA", "KAMITEKA"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT",
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partners",
        "selected_categories": ["partners"],
        "summary": {
            "research_scope": "Пять брендов, указанных на официальном сайте KAMITEKA в разделе «Our partners».",
            "checked_at": "2026-12-30",
            "classification": "В активном досье оставлены только Thunder Laser, TIGEMMA, LeMans, Özgenç Makina и KIMLA. Основание для каждой записи — прямое отображение бренда в разделе «Our partners» на сайте KAMITEKA. Это заявление самой компании, а не независимое подтверждение назначения производителем.",
            "verification_tasks": [],
        },
        "sources": [{
            "name": "Официальный сайт KAMITEKA — раздел «Our partners»",
            "ok": True,
            "url": source_url,
            "results": results,
        }],
        "findings": results,
        "evidence": [],
        "manual_tasks": [],
    }
    saved = save_research_report(report)
    return {
        "run_id": RUN_ID,
        "status": "replaced",
        "findings_saved": len(BRANDS),
        "saved": saved,
    }
