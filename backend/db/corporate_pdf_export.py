"""PDF export for normalized Corporate Intelligence dossiers."""
from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path
import os
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak
)


def _register_unicode_fonts():
    """Register an embedded Unicode font with Cyrillic coverage."""
    regular_candidates = [
        os.environ.get("OSINT_PDF_FONT"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    bold_candidates = [
        os.environ.get("OSINT_PDF_FONT_BOLD"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    regular = next((Path(p) for p in regular_candidates if p and Path(p).is_file()), None)
    if regular is None:
        raise RuntimeError(
            "Не найден Unicode-шрифт с поддержкой кириллицы. "
            "Установите fonts-dejavu-core или задайте OSINT_PDF_FONT."
        )
    bold = next((Path(p) for p in bold_candidates if p and Path(p).is_file()), None)
    regular_name, bold_name = "OSINTUnicode", "OSINTUnicode-Bold"
    pdfmetrics.registerFont(TTFont(regular_name, str(regular)))
    if bold:
        pdfmetrics.registerFont(TTFont(bold_name, str(bold)))
    else:
        bold_name = regular_name
    pdfmetrics.registerFontFamily(
        "OSINTUnicode", normal=regular_name, bold=bold_name,
        italic=regular_name, boldItalic=bold_name
    )
    return regular_name, bold_name


def _text(value, limit=12000):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = str(value)
    return escape(str(value)[:limit]).replace("\n", "<br/>")


def _link(url):
    value = str(url or "").strip()
    if not value.startswith(("https://", "http://")):
        return _text(value, 2048)
    safe = escape(value, {'"': "&quot;"})
    return '<link href="' + safe + '" color="#145b9a">' + _text(value, 2048) + '</link>'


def _date(value):
    return _text(value or "Дата не указана", 100)


def build_corporate_dossier_pdf(dossier):
    """Render the complete dossier returned by get_corporate_company_dossier()."""
    if not isinstance(dossier, dict) or not dossier.get("id"):
        raise ValueError("Некорректное корпоративное досье.")

    output = BytesIO()
    font_regular, font_bold = _register_unicode_fonts()
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = font_regular
    styles.add(ParagraphStyle(
        name="CoverTitleX", parent=styles["Title"], fontName=font_bold,
        fontSize=21, leading=26, textColor=colors.HexColor("#15365b"),
        alignment=TA_CENTER, spaceAfter=8
    ))
    styles.add(ParagraphStyle(
        name="SubX", parent=styles["Normal"], fontSize=9, leading=13,
        textColor=colors.HexColor("#526174"), alignment=TA_CENTER, spaceAfter=5
    ))
    styles.add(ParagraphStyle(
        name="H1X", parent=styles["Heading1"], fontSize=15, leading=19,
        textColor=colors.HexColor("#15365b"), spaceBefore=12, spaceAfter=7
    ))
    styles.add(ParagraphStyle(
        name="H2X", parent=styles["Heading2"], fontSize=10.5, leading=14,
        textColor=colors.HexColor("#1c456f"), spaceBefore=8, spaceAfter=4
    ))
    styles.add(ParagraphStyle(
        name="BodyX", parent=styles["BodyText"], fontSize=8.3, leading=12,
        spaceAfter=4, wordWrap="CJK"
    ))
    styles.add(ParagraphStyle(
        name="SmallX", parent=styles["BodyText"], fontSize=7.1, leading=9.5,
        textColor=colors.HexColor("#435368"), spaceAfter=3, wordWrap="CJK"
    ))
    styles.add(ParagraphStyle(
        name="CellX", parent=styles["BodyText"], fontSize=7, leading=9,
        wordWrap="CJK"
    ))

    def p(value, style="BodyX"):
        return Paragraph(_text(value), styles[style])

    story = []
    title = dossier.get("brand_name") or dossier.get("canonical_name") or "Corporate dossier"
    legal = dossier.get("legal_name") or dossier.get("canonical_name") or title
    profile = dossier.get("profile") if isinstance(dossier.get("profile"), dict) else {}
    counts = dossier.get("counts") if isinstance(dossier.get("counts"), dict) else {}
    findings = dossier.get("findings") if isinstance(dossier.get("findings"), list) else []
    runs = dossier.get("runs") if isinstance(dossier.get("runs"), list) else []
    sources = dossier.get("source_catalog") if isinstance(dossier.get("source_catalog"), list) else []
    tasks = dossier.get("manual_tasks") if isinstance(dossier.get("manual_tasks"), list) else []
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story += [
        Spacer(1, 24 * mm),
        Paragraph(_text(title), styles["CoverTitleX"]),
        Paragraph("Полное корпоративное досье · доказательства и источники", styles["SubX"]),
        Paragraph("Юридическое лицо: " + _text(legal), styles["SubX"]),
        Paragraph("Сформировано: " + generated, styles["SubX"]),
        Spacer(1, 12 * mm),
        p("Документ сформирован непосредственно из корпоративного досье активной SQLite-базы OSINT Panel. Включает нормализованные находки, связанные доказательства, историю исследовательских запусков, исходные результаты источников и незавершённые задачи."),
        Spacer(1, 5 * mm),
        p("Важно: наличие коммерческой, проектной или каталоговой связи само по себе не подтверждает авторизованное партнёрство. Статус каждой находки и формулировки источников следует читать с учётом даты и типа доказательства."),
        PageBreak(),
    ]

    story.append(Paragraph("1. Идентификация компании", styles["H1X"]))
    identity_rows = [
        [p("Поле", "CellX"), p("Значение", "CellX")],
        [p("Юридическое наименование", "CellX"), p(legal, "CellX")],
        [p("Бренд", "CellX"), p(title, "CellX")],
        [p("Регистрационный номер", "CellX"), p(dossier.get("registration_number") or profile.get("registration_number"), "CellX")],
        [p("Юрисдикция", "CellX"), p(dossier.get("jurisdiction") or profile.get("jurisdiction"), "CellX")],
        [p("Сайт", "CellX"), p(dossier.get("website") or profile.get("website"), "CellX")],
        [p("Псевдонимы", "CellX"), p(", ".join(dossier.get("aliases") or []), "CellX")],
    ]
    table = Table(identity_rows, colWidths=[48 * mm, 122 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dce7f2")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b7c4d2")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(table)
    story.append(Spacer(1, 7))
    story.append(p("Сводные показатели: " + ", ".join(
        f"{key} — {counts.get(key, 0)}" for key in ("runs", "findings", "evidence", "manual_tasks")
    )))
    if dossier.get("methodology"):
        story.append(Paragraph("Методика последнего исследования", styles["H2X"]))
        story.append(p(dossier.get("methodology")))

    story.append(Paragraph("2. Все нормализованные находки", styles["H1X"]))
    if not findings:
        story.append(p("В локальной базе не найдено нормализованных находок для этого досье."))
    for index, finding in enumerate(findings, 1):
        block = [
            Paragraph(f"{index}. {_text(finding.get('name') or 'Без названия')}", styles["H2X"]),
            p("Тип: " + str(finding.get("entity_type") or "не указан") +
              " · Статус: " + str(finding.get("verification_status") or "не проверен") +
              " · Уверенность: " + str(finding.get("confidence") or "не оценена")),
        ]
        if finding.get("role"):
            block.append(p("Роль/вывод: " + str(finding.get("role"))))
        evidence = finding.get("evidence") if isinstance(finding.get("evidence"), list) else []
        if evidence:
            for ev_no, ev in enumerate(evidence, 1):
                block.append(p(f"Доказательство {ev_no}: " + str(ev.get("evidence_text") or "Текст доказательства отсутствует")))
                meta = "Источник: " + str(ev.get("source_name") or "не указан") + " · Дата фиксации: " + str(ev.get("captured_at") or "не указана")
                if ev.get("verification_basis"):
                    meta += " · Основание: " + str(ev.get("verification_basis"))
                if ev.get("relationship_type"):
                    meta += " · Тип связи: " + str(ev.get("relationship_type"))
                block.append(p(meta, "SmallX"))
                if ev.get("source_url"):
                    block.append(Paragraph("URL: " + _link(ev.get("source_url")), styles["SmallX"]))
        else:
            block.append(p("Связанные записи доказательств в нормализованном представлении отсутствуют.", "SmallX"))
        story.extend(block)

    story.append(PageBreak())
    story.append(Paragraph("3. Полный каталог исходных результатов источников", styles["H1X"]))
    source_counter = 0
    for source in sources:
        results = source.get("results") if isinstance(source.get("results"), list) else []
        story.append(Paragraph(
            _text(source.get("name") or "Источник") + " · запуск " + _text(source.get("run_id") or "") +
            " · " + ("успешно" if source.get("ok") else "ошибка/неполный ответ"),
            styles["H2X"]
        ))
        if source.get("error"):
            story.append(p("Ошибка источника: " + str(source.get("error")), "SmallX"))
        if not results:
            story.append(p("Результаты не возвращены.", "SmallX"))
        for item in results:
            source_counter += 1
            story.append(p(str(source_counter) + ". " + str(item.get("title") or "Результат без заголовка")))
            if item.get("excerpt"):
                story.append(p(item.get("excerpt")))
            details = []
            if item.get("published_at"):
                details.append("Дата публикации: " + str(item.get("published_at")))
            if item.get("page"):
                details.append("Страница: " + str(item.get("page")))
            if item.get("section"):
                details.append("Раздел: " + str(item.get("section")))
            if details:
                story.append(p(" · ".join(details), "SmallX"))
            if item.get("url"):
                story.append(Paragraph("Источник: " + _link(item.get("url")), styles["SmallX"]))

    story.append(Paragraph("4. История исследовательских запусков", styles["H1X"]))
    for run in runs:
        summary = run.get("summary") if isinstance(run.get("summary"), dict) else {}
        story.append(Paragraph(_text(run.get("query") or run.get("run_id") or "Исследование"), styles["H2X"]))
        story.append(p("ID: " + str(run.get("run_id") or "") + " · Статус: " + str(run.get("status") or "") +
                       " · Завершено: " + str(run.get("completed_at") or "не указано"), "SmallX"))
        for key, value in summary.items():
            story.append(p(str(key) + ": " + str(value), "SmallX"))

    story.append(Paragraph("5. Незавершённые и контрольные задачи", styles["H1X"]))
    if not tasks:
        story.append(p("Незавершённые задачи отсутствуют."))
    for task in tasks:
        story.append(Paragraph(_text(task.get("title") or "Задача"), styles["H2X"]))
        story.append(p("Статус: " + str(task.get("status") or "не указан") + " · Тип: " + str(task.get("task_type") or ""), "SmallX"))
        if task.get("instructions"):
            story.append(p(task.get("instructions")))
        if task.get("queries"):
            story.append(p("Поисковые запросы: " + " | ".join(str(x) for x in task.get("queries")[:20]), "SmallX"))

    def footer(canvas, doc):
        canvas.saveState()
        width, height = A4
        canvas.setStrokeColor(colors.HexColor("#c8d3df"))
        canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
        canvas.setFont(font_regular, 7)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawString(18 * mm, 9 * mm, "OSINT Panel · " + str(title)[:70])
        canvas.drawRightString(width - 18 * mm, 9 * mm, f"Страница {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        output, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=17 * mm, bottomMargin=20 * mm,
        title=str(title) + " — полное корпоративное досье",
        author="Система аналитики"
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    output.seek(0)
    return output


def _kamiteka_classification(finding):
    """Conservative partner-status classification for the client-facing report."""
    status = str(finding.get("verification_status") or "").lower()
    role = str(finding.get("role") or "").lower()
    evidence = finding.get("evidence") if isinstance(finding.get("evidence"), list) else []
    bases = " ".join(str(item.get("verification_basis") or "") for item in evidence).lower()
    types = " ".join(str(item.get("relationship_type") or "") for item in evidence).lower()
    haystack = " ".join((status, role, bases, types))
    if any(token in haystack for token in ("own_brand", "own brand", "oem")):
        return "Собственная марка / контрактное производство", "own"
    if any(token in haystack for token in ("historical", "historical_authorized", "истор")):
        return "Исторически подтверждённая связь", "historical"
    if "manufacturer" in bases or "manufacturer_listed" in types or "manufacturer_verified" in status:
        return "Подтверждение на стороне производителя", "verified"
    if any(token in haystack for token in ("company_claim", "homepage_claim", "company_claimed")):
        return "Заявление KAMITEKA; независимо не подтверждено", "claim"
    if any(token in haystack for token in ("catalog", "catalogue", "project", "portfolio", "installation", "product")):
        return "Коммерческая / проектная связь; авторизация не доказана", "indirect"
    return "Кандидат — требуется дополнительная проверка", "candidate"



def _contains_cyrillic(value):
    return any(0x0400 <= ord(char) <= 0x04ff for char in str(value or ""))


def _ru_confidence(value):
    raw=str(value or "").strip().lower()
    return {"high":"высокий","medium":"средний","low":"низкий","не оценена":"не оценён"}.get(raw, raw if _contains_cyrillic(raw) else "не оценён")


def _ru_role(role, group):
    # Не выводим в русскоязычный отчёт машинные англоязычные формулировки.
    if _contains_cyrillic(role):
        return role
    defaults={
        "verified":"Производитель указывает KAMITEKA как контакт или участника регионального канала. Точный объём полномочий ограничен формулировкой первоисточника.",
        "historical":"Независимый источник подтверждает такую связь в прошлом. Её актуальность на дату отчёта отдельно не установлена.",
        "own":"Связь относится к собственному бренду или модели производства по заказу. Это не равнозначно внешнему партнёрству.",
        "claim":"Партнёрство заявлено самой KAMITEKA. Независимое подтверждение в проверенных материалах не установлено.",
        "indirect":"Найдены каталог, продажа, поставка, установка или проектное упоминание. Авторизованный статус этим не доказывается.",
        "candidate":"Обнаружено упоминание компании. Характер отношений требует дополнительной проверки."
    }
    return defaults.get(group,"Характер отношений требует дополнительной проверки.")


def build_kamiteka_executive_pdf(dossier):
    """Build a strict, Russian, client-facing KAMITEKA partner report."""
    from reportlab.graphics.shapes import Drawing, Line, Circle, String, Rect
    from reportlab.lib.colors import HexColor

    if not isinstance(dossier, dict) or not dossier.get("id"):
        raise ValueError("Некорректное корпоративное досье.")

    output = BytesIO()
    font_regular, font_bold = _register_unicode_fonts()
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = font_regular
    styles.add(ParagraphStyle(name="KTitle", parent=styles["Title"], fontName=font_bold,
        fontSize=21, leading=26, textColor=HexColor("#17365d"), alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="KSub", parent=styles["Normal"], fontSize=9, leading=13,
        textColor=HexColor("#526174"), alignment=TA_CENTER, spaceAfter=4))
    styles.add(ParagraphStyle(name="KH1", parent=styles["Heading1"], fontName=font_bold,
        fontSize=13, leading=17, textColor=HexColor("#17365d"), spaceBefore=8, spaceAfter=5))
    styles.add(ParagraphStyle(name="KH2", parent=styles["Heading2"], fontName=font_bold,
        fontSize=10, leading=13, textColor=HexColor("#24527a"), spaceBefore=6, spaceAfter=3))
    styles.add(ParagraphStyle(name="KBody", parent=styles["BodyText"], fontSize=8.5, leading=12,
        spaceAfter=4, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="KSmall", parent=styles["BodyText"], fontSize=7.2, leading=9.5,
        textColor=HexColor("#46576b"), spaceAfter=3, wordWrap="CJK"))

    def para(value, style="KBody"):
        return Paragraph(_text(value, 3500), styles[style])

    raw_findings = dossier.get("findings") if isinstance(dossier.get("findings"), list) else []
    # Strict allow-list: only the four brands visibly presented by KAMITEKA as external partners.
    brands = [
        {
            "key": "thunder laser", "name": "Thunder Laser", "status": "Канал производителя подтверждён",
            "detail": "Официальная европейская страница Thunder Laser указывает MB KAMITEKA как контакт по Литве. Это подтверждает региональный контакт/канал производителя, но само по себе не доказывает эксклюзивность, срок договора или статус авторизованного дилера за пределами Литвы.",
            "kind": "manufacturer", "url": "https://eu.thunderlaser.com/contact-us/",
            "source": "Thunder Laser Europe — официальный список контактов",
            "evidence": "На официальной странице производителя в разделе Литвы указана MB KAMITEKA. Вывод ограничен опубликованным статусом контакта по Литве."
        },
        {
            "key": "tigemma", "name": "TIGEMMA", "status": "Заявление KAMITEKA; назначение не подтверждено",
            "detail": "TIGEMMA показана в блоке партнёров KAMITEKA; каталог KAMITEKA содержит оборудование TIGEMMA. В проверенных открытых материалах производителя не найдено прямого подтверждения назначения KAMITEKA. Каталог подтверждает коммерческое предложение продукции, а не авторизованное дилерство.",
            "kind": "claim", "url": "https://kamiteka.eu/filters/tigemma-tfd-filtration-units",
            "source": "Каталог KAMITEKA; официальный сайт производителя",
            "evidence": "В каталоге KAMITEKA представлены фильтрационные установки TIGEMMA. Публичное назначение KAMITEKA дилером в проверенных материалах производителя не установлено."
        },
        {
            "key": "özgenç", "name": "Özgenç Makina", "status": "Заявление KAMITEKA; дилерский статус не установлен",
            "detail": "Özgenç Makina показана в блоке партнёров KAMITEKA. Реестр проектов KAMITEKA содержит упоминание оборудования/установки Özgenç. Официальная страница производителя содержит карту дилеров, однако доступные данные не позволяют подтвердить, что KAMITEKA указана в ней.",
            "kind": "claim", "url": "https://ozgencmachine.com/contact",
            "source": "Официальная страница Özgenç Makina; реестр проектов KAMITEKA",
            "evidence": "У производителя опубликован раздел поиска дилеров. В доступном для проверки содержимом совпадение с KAMITEKA не установлено; это не доказывает отсутствия назначения."
        },
        {
            "key": "kimla", "name": "KIMLA", "status": "Историческое подтверждение; текущий статус неизвестен",
            "detail": "Независимая публикация JUMSINFO за 2019 год называла MB KAMITEKA уполномоченным представителем KIMLA в странах Балтии. Публичного подтверждения, что назначение продолжает действовать на дату отчёта, не установлено.",
            "kind": "historical", "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "source": "JUMSINFO — независимая публикация, 2019 год",
            "evidence": "Публикация 2019 года прямо описывает MB KAMITEKA как уполномоченного представителя KIMLA (Польша) в странах Балтии. Это историческое, а не актуальное подтверждение."
        },
    ]

    # Keep only matching records as supporting context; never count repeated rows as separate partners.
    for brand in brands:
        brand["matched"] = [
            item for item in raw_findings
            if brand["key"] in str(item.get("name") or "").casefold()
        ]

    # LeMans is deliberately excluded from the external partner list.
    own_brand_present = any("lemans" in str(item.get("name") or "").casefold() for item in raw_findings)
    title = "MB KAMITEKA"
    generated = datetime.now(timezone.utc).strftime("%d.%m.%Y")
    palette = {
        "manufacturer": HexColor("#16845b"),
        "historical": HexColor("#4779b8"),
        "claim": HexColor("#bd8427"),
    }
    status_counts = {
        "manufacturer": sum(1 for b in brands if b["kind"] == "manufacturer"),
        "historical": sum(1 for b in brands if b["kind"] == "historical"),
        "claim": sum(1 for b in brands if b["kind"] == "claim"),
    }

    story = [
        Spacer(1, 12*mm),
        para("MB KAMITEKA", "KTitle"),
        para("АНАЛИТИЧЕСКИЙ ОТЧЁТ О ВНЕШНИХ ПАРТНЁРСКИХ СВЯЗЯХ", "KSub"),
        para("Литва · Дата среза: " + generated, "KSub"),
        Spacer(1, 6*mm),
        para("1. ЦЕЛЬ ИССЛЕДОВАНИЯ", "KH1"),
        para("Установить, какие внешние компании связаны с MB KAMITEKA как партнёры, определить характер каждой связи и проверить публичные заявления компании по независимым источникам."),
        para("2. КРАТКИЙ ВЫВОД", "KH1"),
        para("На главной странице KAMITEKA заявлены четыре внешних бренда: Thunder Laser, TIGEMMA, Özgenç Makina и KIMLA. По имеющимся материалам только Thunder Laser непосредственно указывает KAMITEKA на официальном ресурсе производителя — как контакт по Литве. Для KIMLA найдено независимое историческое подтверждение 2019 года. Для TIGEMMA и Özgenç Makina подтверждено заявление KAMITEKA и коммерческое/проектное упоминание, но не авторизованное дилерское назначение."),
        para("Важно: контакт производителя, историческое представительство, заявление самой компании и продажа оборудования — разные виды отношений. В отчёте они не объединяются в одну категорию «подтверждённый партнёр»."),
        para("3. СТРУКТУРА ДОКАЗАТЕЛЬСТВ", "KH1"),
    ]

    rows = [[para("Категория", "KSmall"), para("Компаний", "KSmall"), para("Что означает", "KSmall")],
        [para("Официальный источник производителя", "KSmall"), para(str(status_counts["manufacturer"]), "KSmall"), para("Производитель сам указывает KAMITEKA как контакт по конкретной территории.", "KSmall")],
        [para("Независимое историческое свидетельство", "KSmall"), para(str(status_counts["historical"]), "KSmall"), para("Подтверждение относится к прошлому; текущая действительность не установлена.", "KSmall")],
        [para("Заявление KAMITEKA", "KSmall"), para(str(status_counts["claim"]), "KSmall"), para("Заявление компании и коммерческие/проектные следы без доказанного назначения производителем.", "KSmall")]]
    table = Table(rows, colWidths=[52*mm, 20*mm, 98*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), HexColor("#dce7f2")),
        ("GRID", (0,0), (-1,-1), 0.35, HexColor("#c5d0dc")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(table)

    story.append(para("4. ГРАФ ПАРТНЁРСКИХ ЗАЯВЛЕНИЙ И ДОКАЗАТЕЛЬСТВ", "KH1"))
    # Four clearly labelled, actual KAMITEKA-to-brand edges. No inferred links between manufacturers.
    drawing = Drawing(500, 245)
    center = (250, 122)
    drawing.add(Circle(center[0], center[1], 28, fillColor=HexColor("#17365d"), strokeColor=HexColor("#ffffff")))
    drawing.add(String(center[0], center[1]-3, "KAMITEKA", fontName=font_bold, fontSize=8,
        textAnchor="middle", fillColor=HexColor("#ffffff")))
    coords = [(125, 190), (375, 190), (125, 48), (375, 48)]
    short_status = {
        "manufacturer": "Контакт производителя",
        "historical": "Историческая связь",
        "claim": "Заявление компании",
    }
    for brand, (x, y) in zip(brands, coords):
        color = palette[brand["kind"]]
        drawing.add(Line(center[0], center[1], x, y, strokeColor=color, strokeWidth=2))
        drawing.add(Rect(x-58, y-17, 116, 34, rx=5, ry=5,
            fillColor=color, strokeColor=HexColor("#ffffff"), strokeWidth=1))
        drawing.add(String(x, y+2, brand["name"], fontName=font_bold, fontSize=7.4,
            textAnchor="middle", fillColor=HexColor("#ffffff")))
        drawing.add(String(x, y-9, short_status[brand["kind"]], fontName=font_regular, fontSize=6.1,
            textAnchor="middle", fillColor=HexColor("#ffffff")))
    story.append(drawing)
    story.append(para("Легенда: зелёный — официальный ресурс производителя; синий — историческое независимое свидетельство; охристый — заявление KAMITEKA без подтверждённого назначения производителя.", "KSmall"))
    story.append(para("Граф показывает только четыре связи, относящиеся к заявленному на главной странице списку. Он не утверждает, что все четыре компании являются авторизованными дилерами.", "KSmall"))

    story.append(para("5. КАРТОЧКИ ВНЕШНИХ КОМПАНИЙ", "KH1"))
    for number, brand in enumerate(brands, 1):
        story.append(para(str(number) + ". " + brand["name"], "KH2"))
        story.append(para("Оценка связи: " + brand["status"], "KSmall"))
        story.append(para(brand["detail"]))
        story.append(para("Что подтверждает источник: " + brand["evidence"], "KSmall"))
        story.append(para("Источник: " + brand["source"], "KSmall"))
        story.append(Paragraph("Первоисточник: " + _link(brand["url"]), styles["KSmall"]))

    story.append(para("6. ОТДЕЛЬНО: СОБСТВЕННАЯ МАРКА", "KH1"))
    if own_brand_present:
        story.append(para("LeMans не включён в перечень внешних партнёров. По материалам KAMITEKA это собственная марка компании; опубликованные контакты LeMans показывают региональный коммерческий канал KAMITEKA, но не превращают LeMans во внешнего производителя-партнёра."))
        story.append(Paragraph("Материал: " + _link("https://lemans-cnc.com/contact/"), styles["KSmall"]))
    else:
        story.append(para("LeMans исключён из списка внешних партнёров как собственная марка KAMITEKA."))

    story += [
        para("7. ГРАНИЦЫ ИССЛЕДОВАНИЯ", "KH1"),
        para("В отчёт включены только сведения, непосредственно относящиеся к установлению внешних партнёрских связей, характеру отношений и проверке доказательств. Технические спецификации оборудования, общие товарные категории и прочие сведения вне предмета задания не рассматриваются."),
        para("Не найденное в открытых источниках подтверждение не доказывает отсутствия договора. Для TIGEMMA и Özgenç Makina текущий статус остаётся неустановленным; для KIMLA требуется подтвердить, действует ли историческое назначение сейчас."),
        para("8. ИТОГ", "KH1"),
        para("Подтверждённый вывод ограничен тем, что Thunder Laser публикует KAMITEKA как контакт по Литве, KIMLA имеет независимое историческое подтверждение представительства в 2019 году, а TIGEMMA и Özgenç Makina присутствуют в заявлении KAMITEKA без найденного в проверенных материалах независимого подтверждения дилерского назначения. LeMans рассматривается отдельно как собственная марка."),
    ]

    # Live database appendix: the four headline brands above are a curated
    # executive shortlist, not the complete company dossier. Include all other
    # normalized findings from the current SQLite dossier so the PDF cannot
    # silently omit newer discoveries.
    story.append(para("9. ДОПОЛНИТЕЛЬНЫЕ НАХОДКИ ИЗ АКТУАЛЬНОЙ БАЗЫ", "KH1"))
    story.append(para(
        "Следующий раздел формируется из текущих записей корпоративного досье при экспорте. "
        "Он дополняет краткий обзор четырёх приоритетных брендов и не означает, что каждая "
        "упомянутая организация является партнёром или авторизованным дилером.",
        "KSmall"
    ))
    excluded_shortlist = ("thunder laser", "tigemma", "özgenç", "kimla")
    grouped_findings = {}
    for item in raw_findings:
        name = str(item.get("name") or "").strip()
        if not name or any(key in name.casefold() for key in excluded_shortlist):
            continue
        # Ignore test/fixture artefacts and generic catalogue noise; the
        # appendix is for researched corporate relationship leads only.
        if str(item.get("role") or "").casefold() == "fixture":
            continue
        evidence_rows = item.get("evidence") if isinstance(item.get("evidence"), list) else []
        if evidence_rows and all(
            str(ev.get("source_name") or "").casefold() == "fixture"
            for ev in evidence_rows if isinstance(ev, dict)
        ):
            continue
        key = " ".join(name.casefold().split())
        entry = grouped_findings.setdefault(key, {
            "name": name, "types": set(), "items": [], "evidence": []
        })
        if item.get("entity_type"):
            entry["types"].add(str(item.get("entity_type")))
        entry["items"].append(item)
        for ev in item.get("evidence") or []:
            if isinstance(ev, dict):
                ev_key = (str(ev.get("source_url") or "").strip(), str(ev.get("source_name") or "").strip())
                evidence_keys = entry.setdefault("evidence_keys", set())
                if ev_key not in evidence_keys:
                    evidence_keys.add(ev_key)
                    entry["evidence"].append(ev)
    if not grouped_findings:
        story.append(para("Дополнительных нормализованных находок, помимо четырёх приоритетных брендов, в текущем досье нет."))
    else:
        story.append(para(
            "Уникальных дополнительных наименований: " + str(len(grouped_findings)) +
            ". Повторяющиеся записи с одинаковым названием объединены только для отображения; "
            "исходные записи и доказательства в базе не изменяются.",
            "KSmall"
        ))
        for index, entry in enumerate(sorted(grouped_findings.values(), key=lambda x: x["name"].casefold()), 1):
            items = entry["items"]
            representative = max(items, key=lambda x: len(x.get("evidence") or []))
            status_label, status_group = _kamiteka_classification(representative)
            story.append(para(str(index) + ". " + entry["name"], "KH2"))
            story.append(para(
                "Классификация: " + status_label +
                " · Типы записей: " + ", ".join(sorted(entry["types"])) +
                " · Уверенность: " + _ru_confidence(representative.get("confidence")),
                "KSmall"
            ))
            role_text = _ru_role(representative.get("role"), status_group)
            if role_text:
                story.append(para("Содержание: " + role_text))
            evidence_items = entry["evidence"][:3]
            if not evidence_items:
                story.append(para("Источник/доказательство в нормализованной карточке не привязаны; запись требует проверки.", "KSmall"))
            for ev in evidence_items:
                excerpt = str(ev.get("evidence_text") or "").strip()
                if excerpt:
                    story.append(para("Доказательство: " + excerpt[:900], "KSmall"))
                source_label = str(ev.get("source_name") or "Источник не указан")
                captured = str(ev.get("captured_at") or "дата фиксации не указана")
                story.append(para("Источник: " + source_label + " · Зафиксировано: " + captured, "KSmall"))
                if ev.get("source_url"):
                    story.append(Paragraph("Ссылка: " + _link(ev.get("source_url")), styles["KSmall"]))

    story += [
        para("10. ПОЛНОТА И ОГРАНИЧЕНИЯ БАЗЫ", "KH1"),
        para(
            "Отчёт отражает содержимое корпоративного досье на момент экспорта. "
            "Число записей не равно числу уникальных партнёров: одна организация может "
            "иметь несколько типов упоминаний и несколько источников. Статус «не подтверждено» "
            "означает отсутствие достаточного подтверждения в проверенных материалах, а не "
            "доказанное отсутствие отношений. Перед коммерческим использованием проверяйте "
            "дату источника, территорию, продуктовый охват и срок действия полномочий."
        ),
    ]

    def footer(canvas, doc):
        canvas.saveState()
        width, height = A4
        canvas.setStrokeColor(HexColor("#c8d3df"))
        canvas.line(18*mm, 14*mm, width-18*mm, 14*mm)
        canvas.setFont(font_regular, 7)
        canvas.setFillColor(HexColor("#64748b"))
        canvas.drawString(18*mm, 9*mm, "MB KAMITEKA · Аналитический отчёт")
        canvas.drawRightString(width-18*mm, 9*mm, "Страница " + str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(output, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=15*mm, bottomMargin=20*mm,
        title="MB KAMITEKA — отчёт о партнёрских связях", author="OSINT Panel")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    output.seek(0)
    return output
