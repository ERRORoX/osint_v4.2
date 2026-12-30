"""SQLite persistence for Corporate Intelligence research, evidence and follow-up tasks."""
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from .database import get_db


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def _normal(value):
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()


def init_corporate_store():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS corporate_intelligence_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO corporate_intelligence_state (id, state_json, updated_at) VALUES (1, ?, ?)",
            (_json({"companies": [], "relations": []}), _now()),
        )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ci_companies (
                id TEXT PRIMARY KEY,
                canonical_name TEXT NOT NULL,
                brand_name TEXT,
                legal_name TEXT,
                registration_number TEXT,
                jurisdiction TEXT,
                website TEXT,
                aliases_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ci_research_runs (
                id TEXT PRIMARY KEY,
                company_id TEXT NOT NULL,
                query TEXT NOT NULL,
                discovered_domain TEXT,
                status TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                report_json TEXT NOT NULL,
                FOREIGN KEY(company_id) REFERENCES ci_companies(id)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ci_runs_company_date ON ci_research_runs(company_id, completed_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ci_source_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                source_name TEXT NOT NULL,
                status TEXT NOT NULL,
                result_count INTEGER NOT NULL DEFAULT 0,
                error_text TEXT,
                payload_json TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                FOREIGN KEY(run_id) REFERENCES ci_research_runs(id) ON DELETE CASCADE
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ci_source_run ON ci_source_results(run_id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ci_findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id TEXT NOT NULL,
                entity_key TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT,
                confidence TEXT NOT NULL DEFAULT 'unassessed',
                verification_status TEXT NOT NULL DEFAULT 'unverified',
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                UNIQUE(company_id, entity_key),
                FOREIGN KEY(company_id) REFERENCES ci_companies(id)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ci_findings_company ON ci_findings(company_id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ci_evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id INTEGER NOT NULL,
                run_id TEXT NOT NULL,
                source_name TEXT NOT NULL,
                source_url TEXT,
                evidence_text TEXT,
                payload_json TEXT NOT NULL,
                captured_at TEXT NOT NULL,
                FOREIGN KEY(finding_id) REFERENCES ci_findings(id) ON DELETE CASCADE,
                FOREIGN KEY(run_id) REFERENCES ci_research_runs(id) ON DELETE CASCADE
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ci_evidence_finding ON ci_evidence(finding_id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ci_manual_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                task_type TEXT NOT NULL,
                title TEXT NOT NULL,
                instructions TEXT NOT NULL,
                query_suggestions_json TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(company_id) REFERENCES ci_companies(id),
                FOREIGN KEY(run_id) REFERENCES ci_research_runs(id) ON DELETE CASCADE
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ci_tasks_company_status ON ci_manual_tasks(company_id, status)")


def get_corporate_state():
    with get_db() as conn:
        row = conn.execute(
            "SELECT state_json, updated_at FROM corporate_intelligence_state WHERE id = 1"
        ).fetchone()
    if not row:
        return {"companies": [], "relations": [], "updated_at": None}
    try:
        state = json.loads(row["state_json"])
    except (TypeError, ValueError):
        state = {"companies": [], "relations": []}
    if not isinstance(state, dict):
        state = {"companies": [], "relations": []}
    state["updated_at"] = row["updated_at"]
    return state


def save_corporate_state(state):
    payload = {"companies": state["companies"], "relations": state["relations"]}
    updated_at = _now()
    with get_db() as conn:
        conn.execute(
            """INSERT INTO corporate_intelligence_state (id, state_json, updated_at)
               VALUES (1, ?, ?)
               ON CONFLICT(id) DO UPDATE SET state_json = excluded.state_json,
                                             updated_at = excluded.updated_at""",
            (_json(payload), updated_at),
        )
    return updated_at


def _manual_hints(company, domain, sources, result_count, selected_categories=None):
    hints = []
    successful = {str(s.get("name") or ""): s for s in sources if s.get("ok")}
    failed = [str(s.get("name") or "Источник") for s in sources if not s.get("ok")]
    if not domain:
        hints.append({
            "task_type": "identity",
            "title": "Установить официальный сайт компании",
            "instructions": "Сверь юридическое название и регистрационный номер в национальном реестре. Затем проверь сайт по контактам, адресу, телефону и корпоративной почте. Не принимай одноимённый домен без подтверждения.",
            "queries": [company + " официальный сайт", '"' + company + '" контакты', '"' + company + '" company registration'],
        })
    if not any(("реестр" in n.lower() or "gleif" in n.lower() or "opencorporates" in n.lower()) for n in successful):
        hints.append({
            "task_type": "registry",
            "title": "Проверить юридическую запись вручную",
            "instructions": "Найди компанию в официальном реестре страны регистрации. Сохрани регистрационный номер, юридический статус, адрес и прежние названия.",
            "queries": ['"' + company + '" company register', '"' + company + '" registration number', '"' + company + '" legal entity'],
        })
    hints.extend([
        {
            "task_type": "suppliers",
            "title": "Проверить производителей и поставщиков",
            "instructions": "Проверь страницы официальных дистрибьюторов и дилеров у производителей, каталоги продукции, сертификаты, выставочные каталоги и совместные пресс-релизы. Отделяй продажу бренда от подтверждённого договора поставки.",
            "queries": ['"' + company + '" distributor', '"' + company + '" supplier', '"' + company + '" authorized partner', '"' + company + '" дилер OR дистрибьютор'],
        },
        {
            "task_type": "customers",
            "title": "Найти публичные свидетельства клиентов",
            "instructions": "Ищи опубликованные кейсы внедрения, отзывы клиентов, тендеры, референс-листы, фото/видео поставок и публичные проекты. Не выводи список клиентов только из факта посещения сайта или покупки товара.",
            "queries": ['"' + company + '" customer case', '"' + company + '" client reference', '"' + company + '" project supplied', '"' + company + '" поставка заказчик'],
        },
        {
            "task_type": "ownership",
            "title": "Проверить собственников и связанные юридические лица",
            "instructions": "Используй доступные официальные реестры и раскрытия бенефициарного владения. Учитывай ограничения доступа и дату актуальности; не подменяй бенефициара директором.",
            "queries": ['"' + company + '" beneficial owner', '"' + company + '" shareholders', '"' + company + '" director company register'],
        },
    ])
    hints.extend([
        {
            "task_type": "products_brands",
            "title": "Проверить продукты, бренды и собственные торговые марки",
            "instructions": "Сверь продуктовые страницы, каталоги, сертификаты и товарные знаки. Отделяй собственный бренд компании от брендов компонентов и от независимого партнёрского договора.",
            "queries": ['"' + company + '" products brands', '"' + company + '" product catalogue', '"' + company + '" trademark brand'],
        },
        {
            "task_type": "projects",
            "title": "Проверить проекты и внедрения",
            "instructions": "Ищи публичные кейсы, пресс-релизы заказчиков, описание внедрений и совместные проектные страницы. Фиксируй роль каждой стороны и дату проекта.",
            "queries": ['"' + company + '" project case study', '"' + company + '" deployment installation', '"' + company + '" project references'],
        },
        {
            "task_type": "locations",
            "title": "Проверить филиалы и географию деятельности",
            "instructions": "Проверяй адреса офисов и филиалов по официальным контактным страницам и национальным реестрам. Не считай адрес доставки или разовое мероприятие филиалом.",
            "queries": ['"' + company + '" offices branches locations', '"' + company + '" contact address'],
        },
        {
            "task_type": "reputation",
            "title": "Проверить публичные заявления и репутационный контекст",
            "instructions": "Сверяй даты и первоисточники новостей, официальные заявления, отраслевые публикации и регуляторные сообщения. Разделяй факт публикации, утверждение автора и подтверждённое событие.",
            "queries": ['"' + company + '" press release', '"' + company + '" official statement', '"' + company + '" news'],
        },
    ])
    hints.extend([
        {
            "task_type": "partners",
            "title": "Проверить партнёрства и официальные представительские статусы",
            "instructions": "Проверяй официальные списки партнёров, дилеров и дистрибьюторов на стороне производителя, совместные объявления и действующие сертификаты. Зафиксируй территорию, продуктовую линейку и срок действия. Каталог или собственное заявление компании не доказывают авторизацию.",
            "queries": ['"' + company + '" official partner OR authorized distributor', '"' + company + '" manufacturer dealer locator', '"' + company + '" partnership announcement'],
        },
        {
            "task_type": "certifications",
            "title": "Проверить сертификаты, лицензии и аккредитации",
            "instructions": "Сверь номер и срок действия сертификата с органом выдачи, областью действия и юридическим лицом. Упоминание стандарта в маркетинговом тексте не является сертификатом.",
            "queries": ['"' + company + '" certificate OR certification OR ISO', '"' + company + '" license OR licence OR accreditation'],
        },
        {
            "task_type": "procurement",
            "title": "Проверить публичные закупки и контракты",
            "instructions": "Ищи официальные карточки закупок и результаты присуждения контрактов. Отличай участника, победителя, субподрядчика и поставщика; проверяй заказчика, сумму, предмет и дату в первоисточнике.",
            "queries": ['"' + company + '" public tender contract award', '"' + company + '" TED procurement supplier'],
        },
        {
            "task_type": "risk_compliance",
            "title": "Проверить регуляторные и судебные упоминания",
            "instructions": "Проверяй официальные сообщения регуляторов и судов, санкционные списки и реестры несостоятельности. Новостное упоминание — только зацепка; совпадение названия требует сверки юридического лица и юрисдикции.",
            "queries": ['"' + company + '" sanctions OR enforcement OR litigation', '"' + company + '" insolvency OR bankruptcy OR regulator'],
        },
        {
            "task_type": "digital_presence",
            "title": "Проверить цифровое присутствие и официальные каналы",
            "instructions": "Сопоставь домены, корпоративные страницы и официальные профили по взаимным ссылкам, контактам и юридическим реквизитам. Не приписывай компании одноимённые аккаунты без подтверждения.",
            "queries": ['"' + company + '" official website domain', '"' + company + '" LinkedIn official', '"' + company + '" contact social media'],
        },
        {
            "task_type": "management",
            "title": "Проверить публично раскрытые руководящие роли",
            "instructions": "Учитывай только официально опубликованные профессиональные должности и записи корпоративных реестров. Разделяй директора, представителя, участника и конечного бенефициара; не делай вывод о владении только по должности.",
            "queries": ['"' + company + '" board of directors OR executive team', '"' + company + '" managing director company register'],
        },
    ])
    if failed:
        hints.append({
            "task_type": "source_retry",
            "title": "Повторить поиск по недоступным источникам",
            "instructions": "Следующие источники не ответили в последнем запуске: " + ", ".join(failed[:12]) + ". Проверь сетевой доступ, лимиты API и доступность провайдера; повторный запуск не должен стирать уже сохранённые результаты.",
            "queries": [company + " " + name for name in failed[:8]],
        })
    if result_count == 0:
        hints.append({
            "task_type": "name_variants",
            "title": "Расширить поиск по вариантам названия",
            "instructions": "Проверь короткое название, полное юридическое название, прежние названия, транслитерацию, местный алфавит и варианты с/без организационно-правовой формы.",
            "queries": [company, '"' + company.replace("MB ", "").replace("UAB ", "").replace("AS ", "") + '"', '"' + company + '" partner OR supplier OR customer'],
        })
    selected = {str(value).strip().lower() for value in (selected_categories or []) if str(value).strip()}
    if selected:
        category_by_task = {
            "partners": "partners", "suppliers": "suppliers", "customers": "customers",
            "ownership": "ownership", "products_brands": "products_brands", "projects": "projects",
            "locations": "locations", "reputation": "reputation", "certifications": "certifications",
            "procurement": "procurement", "risk_compliance": "risk_compliance",
            "digital_presence": "digital_presence", "management": "management",
        }
        if selected.issubset({"partners", "suppliers"}):
            # Partner-network assignments do not need generic identity, registry,
            # ownership, customer or profile follow-ups. Keep only relevant checks
            # and retries for sources that actually failed.
            hints = [hint for hint in hints
                     if hint.get("task_type") in selected or hint.get("task_type") == "source_retry"]
        else:
            hints = [hint for hint in hints if hint.get("task_type") not in category_by_task or
                     category_by_task[hint.get("task_type")] in selected]
    return hints


def save_research_report(report):
    """Persist a complete research run, per-source responses, normalized findings and manual follow-ups."""
    company_name = str(report.get("company") or "").strip()
    if not company_name:
        raise ValueError("Название компании обязательно.")
    now = _now()
    run_id = str(report.get("run_id") or uuid.uuid4().hex[:24])
    base_name = re.sub(r"^(?:MB|UAB|AB|AS|SIA|OÜ|OU|SA|BV|NV|GmbH|Ltd\.?|Limited|Inc\.?|LLC|PLC)\s+", "", company_name, flags=re.IGNORECASE).strip() or company_name
    normalized = _normal(base_name)
    company_id = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
    domain = str(report.get("discovered_domain") or "").strip() or None
    sources = report.get("sources") if isinstance(report.get("sources"), list) else []
    identity = report.get("identity") if isinstance(report.get("identity"), dict) else {}
    legal_name = str(identity.get("legal_name") or "").strip() or None
    brand_name = str(identity.get("brand_name") or base_name).strip()
    aliases = report.get("name_variants") if isinstance(report.get("name_variants"), list) else [company_name]
    aliases = list(dict.fromkeys([*(str(x).strip() for x in aliases if str(x).strip()), company_name, base_name]))[:20]
    registration = str(identity.get("registration_number") or identity.get("company_number") or "").strip() or None
    jurisdiction = str(identity.get("jurisdiction") or identity.get("jurisdiction_code") or "").strip() or None
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    all_rows = []
    with get_db() as conn:
        existing = conn.execute("SELECT aliases_json FROM ci_companies WHERE id=?", (company_id,)).fetchone()
        if existing:
            try:
                previous_aliases = json.loads(existing["aliases_json"] or "[]")
            except ValueError:
                previous_aliases = []
            aliases = list(dict.fromkeys([*(str(x).strip() for x in previous_aliases if str(x).strip()), *aliases]))[:30]
        conn.execute("""
            INSERT INTO ci_companies
              (id, canonical_name, brand_name, legal_name, registration_number, jurisdiction, website, aliases_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              canonical_name=COALESCE(excluded.legal_name, ci_companies.canonical_name),
              brand_name=excluded.brand_name,
              legal_name=COALESCE(excluded.legal_name, ci_companies.legal_name),
              registration_number=COALESCE(excluded.registration_number, ci_companies.registration_number),
              jurisdiction=COALESCE(excluded.jurisdiction, ci_companies.jurisdiction),
              website=COALESCE(excluded.website, ci_companies.website),
              aliases_json=excluded.aliases_json,
              updated_at=excluded.updated_at
        """, (company_id, legal_name or brand_name, brand_name, legal_name, registration, jurisdiction, domain, _json(aliases or [company_name]), now, now))
        conn.execute("""
            INSERT INTO ci_research_runs
              (id, company_id, query, discovered_domain, status, started_at, completed_at, summary_json, report_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (run_id, company_id, company_name, domain, str(report.get("status") or "completed"), report.get("started_at"), now, _json(summary), _json(report)))
        for source in sources:
            if not isinstance(source, dict):
                continue
            source_name = str(source.get("name") or "Unknown source")[:200]
            rows = source.get("results") if isinstance(source.get("results"), list) else []
            ok = bool(source.get("ok"))
            conn.execute("""
                INSERT INTO ci_source_results
                  (run_id, source_name, status, result_count, error_text, payload_json, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (run_id, source_name, "success" if ok else "error", len(rows), str(source.get("error") or "")[:1000] or None, _json(source), now))
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = str(row.get("name") or row.get("title") or row.get("company") or row.get("legal_name") or row.get("domain") or "").strip()
                if not name:
                    continue
                # Keep the most specific direct evidence URL. If a result has no
                # item-level URL, fall back to the source record's own canonical URL.
                url = str(
                    row.get("url") or row.get("source_url") or row.get("canonical_url")
                    or row.get("api_url") or row.get("wikidata_url") or row.get("sec_url")
                    or source.get("url") or source.get("source_url") or source.get("canonical_url") or ""
                ).strip()
                if url and not re.match(r"^https?://", url, re.IGNORECASE):
                    url = ""
                role = str(row.get("role") or row.get("lead_label") or source_name).strip()[:160]
                entity_type = str(row.get("entity_type") or row.get("lead_type") or row.get("kind") or row.get("type") or "organization").strip()[:80]
                entity_key = hashlib.sha256((_normal(name) + "|" + _normal(entity_type)).encode("utf-8")).hexdigest()[:32]
                confidence = str(row.get("confidence") or "unassessed")[:40]
                verification_status = str(row.get("verification_status") or "unverified")[:80]
                conn.execute("""
                    INSERT INTO ci_findings
                      (company_id, entity_key, entity_type, name, role, confidence, verification_status, first_seen, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(company_id, entity_key) DO UPDATE SET
                      role=COALESCE(excluded.role, ci_findings.role),
                      confidence=CASE WHEN excluded.confidence != 'unassessed' THEN excluded.confidence ELSE ci_findings.confidence END,
                      verification_status=CASE
                        WHEN excluded.verification_status IN ('verified','confirmed','manufacturer_listed','official_registry','manufacturer_verified','registry_verified')
                          THEN excluded.verification_status
                        WHEN ci_findings.verification_status IN ('verified','confirmed','manufacturer_listed','official_registry','manufacturer_verified','registry_verified')
                          THEN ci_findings.verification_status
                        WHEN excluded.verification_status != 'unverified'
                          THEN excluded.verification_status
                        ELSE ci_findings.verification_status
                      END,
                      last_seen=excluded.last_seen
                """, (company_id, entity_key, entity_type, name[:500], role, confidence, verification_status, now, now))
                finding = conn.execute("SELECT id FROM ci_findings WHERE company_id=? AND entity_key=?", (company_id, entity_key)).fetchone()
                if finding:
                    evidence_text = str(row.get("description") or row.get("excerpt") or row.get("snippet") or row.get("evidence") or "")[:4000]
                    # One evidence record per finding and canonical source URL.
                    # Repeated scans do not clutter the dossier with identical links.
                    existing_evidence = None
                    if url:
                        existing_evidence = conn.execute(
                            """SELECT id FROM ci_evidence
                               WHERE finding_id=? AND source_url=? AND source_name=?
                               ORDER BY captured_at DESC LIMIT 1""",
                            (finding["id"], url, source_name),
                        ).fetchone()
                    if not existing_evidence:
                        conn.execute("""
                            INSERT INTO ci_evidence
                              (finding_id, run_id, source_name, source_url, evidence_text, payload_json, captured_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (finding["id"], run_id, source_name, url or None, evidence_text, _json(row), now))
                    all_rows.append(row)
        if str(report.get("scope") or "").lower() == "profile_enrichment":
            hints = []
        elif str(report.get("scope") or "").lower() == "partners":
            partner_name = base_name or company_name
            quoted_name = '"' + partner_name.replace('"', ' ') + '"'
            hints = [{
                "task_type": "partner_verification",
                "title": "Проверить территорию и юридический статус партнёрств: " + partner_name,
                "instructions": "Для каждого предполагаемого партнёра найди подтверждение на официальном сайте производителя или запроси его напрямую: запись в дилерском локаторе, письмо об авторизации, сертификат, территория полномочий и срок действия. Разделяй действующие и исторические отношения. Ассортимент, компонент в спецификации или упоминание на выставке сами по себе не доказывают партнёрский договор или эксклюзивность.",
                "queries": [
                    quoted_name + ' authorized distributor OR official partner',
                    quoted_name + ' manufacturer dealer locator OR reseller',
                    quoted_name + ' partnership authorization territory validity',
                    quoted_name + ' partner announcement official manufacturer'
                ]
            }]
            failed = [str(s.get("name") or "Источник") for s in sources if not s.get("ok")]
            if failed:
                hints.append({
                    "task_type": "source_retry",
                    "title": "Повторить поиск по недоступным источникам",
                    "instructions": "Не ответили источники: " + ", ".join(failed[:12]),
                    "queries": [partner_name + " " + name for name in failed[:8]]
                })
        else:
            hints = _manual_hints(company_name, domain, sources, len(all_rows), report.get("selected_categories"))
        for hint in hints:
            cur = conn.execute("""
                INSERT INTO ci_manual_tasks
                  (company_id, run_id, task_type, title, instructions, query_suggestions_json, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?)
            """, (company_id, run_id, hint["task_type"], hint["title"], hint["instructions"], _json(hint["queries"]), now, now))
            hint["id"] = cur.lastrowid
            hint["status"] = "open"
    return {"run_id": run_id, "company_id": company_id, "saved_at": now, "findings_saved": len(all_rows), "manual_tasks": hints}


def list_research_runs(limit=30, query=None):
    limit = max(1, min(int(limit or 30), 100))
    sql = """SELECT r.id, r.query, r.discovered_domain, r.status, r.completed_at,
                    r.summary_json, c.canonical_name
             FROM ci_research_runs r JOIN ci_companies c ON c.id=r.company_id"""
    params = []
    if query:
        sql += " WHERE r.query LIKE ? OR c.canonical_name LIKE ?"
        params.extend(["%" + str(query)[:120] + "%"] * 2)
    sql += " ORDER BY r.completed_at DESC LIMIT ?"
    params.append(limit)
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    result = []
    for row in rows:
        try:
            summary = json.loads(row["summary_json"] or "{}")
        except ValueError:
            summary = {}
        result.append({"run_id": row["id"], "company": row["canonical_name"], "query": row["query"],
                       "domain": row["discovered_domain"], "status": row["status"],
                       "completed_at": row["completed_at"], "summary": summary})
    return result


def get_research_run(run_id):
    with get_db() as conn:
        row = conn.execute("SELECT report_json FROM ci_research_runs WHERE id=?", (str(run_id),)).fetchone()
        tasks = conn.execute("""SELECT id, task_type, title, instructions, query_suggestions_json, status
                                FROM ci_manual_tasks WHERE run_id=? ORDER BY id""", (str(run_id),)).fetchall()
    if not row:
        return None
    try:
        report = json.loads(row["report_json"])
    except ValueError:
        report = {}
    report["manual_tasks"] = []
    for task in tasks:
        try:
            queries = json.loads(task["query_suggestions_json"] or "[]")
        except ValueError:
            queries = []
        report["manual_tasks"].append({"id": task["id"], "task_type": task["task_type"], "title": task["title"],
                                       "instructions": task["instructions"], "queries": queries, "status": task["status"]})
    return report




def list_corporate_companies(query=None, limit=200):
    """List corporate dossiers for the shared Data Center without copying records."""
    limit = max(1, min(int(limit or 200), 500))
    sql = """SELECT c.id, c.canonical_name, c.brand_name, c.legal_name,
                    c.registration_number, c.jurisdiction, c.website, c.updated_at,
                    COUNT(DISTINCT r.id) AS run_count,
                    COUNT(DISTINCT f.id) AS finding_count,
                    COUNT(DISTINCT t.id) AS open_task_count,
                    MAX(r.completed_at) AS last_researched_at
             FROM ci_companies c
             LEFT JOIN ci_research_runs r ON r.company_id=c.id
             LEFT JOIN ci_findings f ON f.company_id=c.id
             LEFT JOIN ci_manual_tasks t ON t.company_id=c.id AND t.status IN ('open','in_progress')
    """
    params = []
    if query:
        sql += " WHERE c.canonical_name LIKE ? OR c.brand_name LIKE ? OR COALESCE(c.legal_name,'') LIKE ? OR COALESCE(c.registration_number,'') LIKE ? OR COALESCE(c.website,'') LIKE ?"
        pattern = "%" + str(query)[:120] + "%"
        params.extend([pattern] * 5)
    sql += " GROUP BY c.id ORDER BY COALESCE(MAX(r.completed_at), c.updated_at) DESC LIMIT ?"
    params.append(limit)
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def get_corporate_company_dossier(company_id):
    """Return one normalized corporate dossier with its findings, evidence and research history."""
    with get_db() as conn:
        company = conn.execute("SELECT * FROM ci_companies WHERE id=?", (str(company_id),)).fetchone()
        if not company:
            return None
        runs = conn.execute(
            """SELECT id AS run_id, query, discovered_domain, status, started_at, completed_at,
                      summary_json, report_json
               FROM ci_research_runs WHERE company_id=? ORDER BY completed_at DESC""",
            (str(company_id),),
        ).fetchall()
        findings = conn.execute(
            """SELECT f.id, f.entity_key, f.entity_type, f.name, f.role, f.confidence,
                      f.verification_status, f.first_seen, f.last_seen
               FROM ci_findings f WHERE f.company_id=?
               ORDER BY f.name COLLATE NOCASE""",
            (str(company_id),),
        ).fetchall()
        evidence = conn.execute(
            """SELECT e.id, e.finding_id, e.run_id, e.source_name, e.source_url,
                      e.evidence_text, e.payload_json, e.captured_at
               FROM ci_evidence e JOIN ci_findings f ON f.id=e.finding_id
               WHERE f.company_id=? ORDER BY e.captured_at DESC""",
            (str(company_id),),
        ).fetchall()
        tasks = conn.execute(
            """SELECT id, run_id, task_type, title, instructions, query_suggestions_json,
                      status, created_at, updated_at
               FROM ci_manual_tasks WHERE company_id=? ORDER BY
               CASE status WHEN 'open' THEN 0 WHEN 'in_progress' THEN 1 ELSE 2 END, id""",
            (str(company_id),),
        ).fetchall()
    evidence_by_finding = {}
    for row in evidence:
        item = dict(row)
        try:
            payload = json.loads(item.pop("payload_json") or "{}")
        except (TypeError, ValueError):
            payload = {}
        item["source_page"] = payload.get("page") or payload.get("page_number") or payload.get("pdf_page")
        item["source_section"] = str(payload.get("section") or payload.get("section_title") or "")
        item["source_title"] = str(payload.get("title") or payload.get("name") or "")
        # Preserve the status and relationship metadata that belonged to this
        # individual source result. The finding row stores only one current status,
        # while its evidence history may contain stronger or conflicting evidence.
        basis = str(payload.get("verification_basis") or "").strip().lower()
        basis_status = {"manufacturer": "manufacturer_verified", "official_registry": "registry_verified"}.get(basis, "")
        item["verification_status"] = str(payload.get("verification_status") or basis_status or "")
        item["role"] = str(payload.get("role") or payload.get("lead_label") or "")
        item["territory"] = str(payload.get("territory") or payload.get("territory_scope") or "")
        item["period"] = str(payload.get("period") or payload.get("validity_period") or "")
        item["source_type"] = str(payload.get("source_type") or payload.get("evidence_type") or "")
        item["verification_basis"] = str(payload.get("verification_basis") or "")
        item["relationship_type"] = str(payload.get("relationship_type") or "")
        item["company_claim_status"] = str(payload.get("company_claim_status") or "")
        item["manufacturer_verification_status"] = str(payload.get("manufacturer_verification_status") or "")
        item["observation_method"] = str(payload.get("observation_method") or "")
        item["confidence"] = str(payload.get("confidence") or "")
        evidence_by_finding.setdefault(item["finding_id"], []).append(item)
    normalized_findings = []
    for row in findings:
        item = dict(row)
        item["evidence"] = evidence_by_finding.get(item["id"], [])
        normalized_findings.append(item)
    normalized_runs = []
    source_catalog = []
    latest_profile = {}
    latest_methodology = ""
    for row in runs:
        item = dict(row)
        try:
            item["summary"] = json.loads(item.pop("summary_json") or "{}")
        except (TypeError, ValueError):
            item["summary"] = {}
        try:
            report = json.loads(item.pop("report_json") or "{}")
        except (TypeError, ValueError):
            report = {}
        item["selected_categories"] = report.get("selected_categories") or []
        identity = report.get("identity") if isinstance(report.get("identity"), dict) else {}
        if not latest_profile and identity:
            latest_profile = identity
            latest_methodology = str(report.get("methodology") or "")
        for source in report.get("sources") or []:
            if not isinstance(source, dict):
                continue
            source_entry = {
                "run_id": item["run_id"],
                "run_date": item.get("completed_at"),
                "name": str(source.get("name") or "Источник"),
                "ok": bool(source.get("ok")),
                "error": str(source.get("error") or ""),
                "count": len(source.get("results") or []),
                "results": []
            }
            for result in source.get("results") or []:
                if not isinstance(result, dict):
                    continue
                source_entry["results"].append({
                    "title": str(result.get("title") or result.get("name") or result.get("company") or result.get("legal_name") or ""),
                    "url": str(result.get("url") or result.get("source_url") or result.get("canonical_url") or result.get("api_url") or result.get("wikidata_url") or result.get("sec_url") or ""),
                    "excerpt": str(result.get("excerpt") or result.get("snippet") or result.get("description") or result.get("evidence") or result.get("lead_label") or ""),
                    "published_at": str(result.get("published_at") or result.get("date") or ""),
                    "page": result.get("page") or result.get("page_number") or result.get("pdf_page"),
                    "anchor": str(result.get("anchor") or result.get("fragment") or result.get("url_fragment") or ""),
                    "section": str(result.get("section") or result.get("section_title") or "")
                })
            source_catalog.append(source_entry)
        normalized_runs.append(item)
    normalized_tasks = []
    for row in tasks:
        item = dict(row)
        try:
            item["queries"] = json.loads(item.pop("query_suggestions_json") or "[]")
        except (TypeError, ValueError):
            item["queries"] = []
        normalized_tasks.append(item)
    result = dict(company)
    try:
        result["aliases"] = json.loads(result.pop("aliases_json") or "[]")
    except (TypeError, ValueError):
        result["aliases"] = []
    result["runs"] = normalized_runs
    result["findings"] = normalized_findings
    result["manual_tasks"] = normalized_tasks
    result["profile"] = latest_profile
    result["source_catalog"] = source_catalog
    result["methodology"] = latest_methodology
    result["counts"] = {
        "runs": len(normalized_runs),
        "findings": len(normalized_findings),
        "evidence": sum(len(item["evidence"]) for item in normalized_findings),
        "manual_tasks": len(normalized_tasks),
    }
    return result



def verify_corporate_finding(finding_id, verification_basis, source_name, source_url, evidence_text):
    """Manually verify a relationship only with an explicit primary-source citation."""
    basis = str(verification_basis or "").strip().lower()
    status_map = {"manufacturer": "manufacturer_verified", "official_registry": "registry_verified"}
    if basis not in status_map:
        raise ValueError("Подтверждение допускается только по источнику производителя или официальному реестру.")
    source_name = str(source_name or "").strip()[:180]
    source_url = str(source_url or "").strip()[:2048]
    evidence_text = str(evidence_text or "").strip()[:4000]
    if not source_name or not evidence_text or not re.match(r"^https?://[^\s]+$", source_url, re.IGNORECASE):
        raise ValueError("Укажи название первоисточника, прямую HTTP(S)-ссылку и фрагмент, подтверждающий связь.")
    now = _now()
    with get_db() as conn:
        finding = conn.execute("SELECT id, company_id FROM ci_findings WHERE id=?", (int(finding_id),)).fetchone()
        if not finding:
            return False
        run = conn.execute(
            "SELECT id FROM ci_research_runs WHERE company_id=? ORDER BY completed_at DESC LIMIT 1",
            (finding["company_id"],),
        ).fetchone()
        if not run:
            raise ValueError("Нельзя подтвердить связь без сохранённого исследования компании.")
        conn.execute(
            "UPDATE ci_findings SET verification_status=?, confidence='high', last_seen=? WHERE id=?",
            (status_map[basis], now, int(finding_id)),
        )
        conn.execute("""
            INSERT INTO ci_evidence (finding_id, run_id, source_name, source_url, evidence_text, payload_json, captured_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (int(finding_id), run["id"], source_name, source_url, evidence_text,
              _json({"verification_basis": basis, "manually_verified": True}), now))
    return True


def get_verified_findings_for_run(run_id):
    """Return only manually or independently verified findings with cited primary evidence."""
    allowed = ("verified", "confirmed", "manufacturer_listed", "official_registry",
               "manufacturer_verified", "registry_verified")
    with get_db() as conn:
        rows = conn.execute("""
            SELECT f.id AS finding_id, f.name, f.entity_type, f.role, f.confidence,
                   f.verification_status, e.source_name, e.source_url, e.evidence_text, e.captured_at
            FROM ci_research_runs r
            JOIN ci_findings f ON f.company_id=r.company_id
            JOIN ci_evidence e ON e.finding_id=f.id
            WHERE r.id=? AND LOWER(f.verification_status) IN (?, ?, ?, ?, ?, ?)
              AND TRIM(COALESCE(e.source_url,''))!=''
              AND TRIM(COALESCE(e.evidence_text,''))!=''
            ORDER BY f.name COLLATE NOCASE, e.captured_at DESC
        """, (str(run_id), *allowed)).fetchall()
    grouped = {}
    for row in rows:
        item = dict(row)
        key = item.pop("finding_id")
        grouped.setdefault(key, {"id": key, "name": item["name"], "entity_type": item["entity_type"],
                                 "role": item["role"], "confidence": item["confidence"],
                                 "verification_status": item["verification_status"], "evidence": []})
        grouped[key]["evidence"].append({k: item[k] for k in ("source_name", "source_url", "evidence_text", "captured_at")})
    return list(grouped.values())


def update_manual_task_status(task_id, status):
    if status not in {"open", "in_progress", "completed", "dismissed"}:
        raise ValueError("Недопустимый статус задачи.")
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE ci_manual_tasks SET status=?, updated_at=? WHERE id=?",
            (status, _now(), int(task_id)),
        )
        return cur.rowcount > 0

def delete_corporate_company_by_name(company_name):
    """Permanently remove one corporate dossier and every dependent record."""
    name = re.sub(r"^(?:MB|UAB|AB|AS|SIA|OÜ|OU|SA|BV|NV|GmbH|Ltd\.?|Limited|Inc\.?|LLC|PLC)\s+", "", str(company_name or ""), flags=re.IGNORECASE).strip()
    normalized = _normal(name)
    if not normalized:
        raise ValueError("Название компании обязательно.")
    company_id = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
    deleted = {"company": 0, "runs": 0, "findings": 0, "evidence": 0, "source_results": 0, "tasks": 0}
    with get_db() as conn:
        run_ids = [row["id"] for row in conn.execute("SELECT id FROM ci_research_runs WHERE company_id=?", (company_id,)).fetchall()]
        finding_ids = [row["id"] for row in conn.execute("SELECT id FROM ci_findings WHERE company_id=?", (company_id,)).fetchall()]
        if run_ids:
            marks = ",".join("?" for _ in run_ids)
            deleted["source_results"] = conn.execute(f"DELETE FROM ci_source_results WHERE run_id IN ({marks})", run_ids).rowcount
            deleted["tasks"] += conn.execute(f"DELETE FROM ci_manual_tasks WHERE run_id IN ({marks})", run_ids).rowcount
            deleted["evidence"] = conn.execute(f"DELETE FROM ci_evidence WHERE run_id IN ({marks})", run_ids).rowcount
        if finding_ids:
            marks = ",".join("?" for _ in finding_ids)
            deleted["evidence"] += conn.execute(f"DELETE FROM ci_evidence WHERE finding_id IN ({marks})", finding_ids).rowcount
        deleted["tasks"] += conn.execute("DELETE FROM ci_manual_tasks WHERE company_id=?", (company_id,)).rowcount
        deleted["findings"] = conn.execute("DELETE FROM ci_findings WHERE company_id=?", (company_id,)).rowcount
        deleted["runs"] = conn.execute("DELETE FROM ci_research_runs WHERE company_id=?", (company_id,)).rowcount
        deleted["company"] = conn.execute("DELETE FROM ci_companies WHERE id=?", (company_id,)).rowcount
        state_row = conn.execute("SELECT state_json FROM corporate_intelligence_state WHERE id=1").fetchone()
        if state_row:
            try:
                state = json.loads(state_row["state_json"] or "{}")
            except (TypeError, ValueError):
                state = {}
            def mentions_company(value):
                if isinstance(value, dict):
                    return any(mentions_company(v) for v in value.values())
                if isinstance(value, (list, tuple)):
                    return any(mentions_company(v) for v in value)
                return isinstance(value, str) and "kamiteka" in value.casefold()
            if isinstance(state, dict):
                for key in ("companies", "relations"):
                    if isinstance(state.get(key), list):
                        state[key] = [item for item in state[key] if not mentions_company(item)]
                conn.execute("UPDATE corporate_intelligence_state SET state_json=?, updated_at=? WHERE id=1", (_json(state), _now()))
    return {"status": "deleted" if deleted["company"] or any(deleted[k] for k in deleted if k != "company") else "not_found", "company_id": company_id, "deleted": deleted}
