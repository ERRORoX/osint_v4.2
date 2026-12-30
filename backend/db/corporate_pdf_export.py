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
        author="OSINT Panel"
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
        return "Собственный бренд / OEM", "own"
    if any(token in haystack for token in ("historical", "historical_authorized", "истор")):
        return "Исторически подтверждённая связь", "historical"
    if "manufacturer" in bases or "manufacturer_listed" in types or "manufacturer_verified" in status:
        return "Подтверждение на стороне производителя", "verified"
    if any(token in haystack for token in ("company_claim", "homepage_claim", "company_claimed")):
        return "Заявление KAMITEKA; независимо не подтверждено", "claim"
    if any(token in haystack for token in ("catalog", "catalogue", "project", "portfolio", "installation", "product")):
        return "Коммерческая / проектная связь; авторизация не доказана", "indirect"
    return "Кандидат — требуется дополнительная проверка", "candidate"


def build_kamiteka_executive_pdf(dossier):
    """Create a concise client-ready partner intelligence report, not a raw database dump."""
    from reportlab.graphics.shapes import Drawing, Line, Circle, String
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import KeepTogether

    if not isinstance(dossier, dict) or not dossier.get("id"):
        raise ValueError("Некорректное корпоративное досье.")
    output = BytesIO()
    font_regular, font_bold = _register_unicode_fonts()
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = font_regular
    styles.add(ParagraphStyle(name="KTitle", parent=styles["Title"], fontName=font_bold,
        fontSize=22, leading=27, textColor=HexColor("#17365d"), alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="KSub", parent=styles["Normal"], fontSize=9, leading=13,
        textColor=HexColor("#526174"), alignment=TA_CENTER, spaceAfter=4))
    styles.add(ParagraphStyle(name="KH1", parent=styles["Heading1"], fontName=font_bold,
        fontSize=14, leading=18, textColor=HexColor("#17365d"), spaceBefore=9, spaceAfter=6))
    styles.add(ParagraphStyle(name="KH2", parent=styles["Heading2"], fontName=font_bold,
        fontSize=10.5, leading=14, textColor=HexColor("#24527a"), spaceBefore=7, spaceAfter=3))
    styles.add(ParagraphStyle(name="KBody", parent=styles["BodyText"], fontSize=8.5, leading=12, spaceAfter=4, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="KSmall", parent=styles["BodyText"], fontSize=7.1, leading=9.5,
        textColor=HexColor("#46576b"), spaceAfter=3, wordWrap="CJK"))
    def para(value, style="KBody"):
        return Paragraph(_text(value, 4000), styles[style])

    findings = dossier.get("findings") if isinstance(dossier.get("findings"), list) else []
    counts = dossier.get("counts") if isinstance(dossier.get("counts"), dict) else {}
    title = dossier.get("brand_name") or dossier.get("canonical_name") or "KAMITEKA"
    legal = dossier.get("legal_name") or dossier.get("canonical_name") or title
    generated = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
    classified = []
    for item in findings:
        label, group = _kamiteka_classification(item)
        classified.append((item, label, group))
    priority = {"verified": 0, "historical": 1, "own": 2, "claim": 3, "indirect": 4, "candidate": 5}
    classified.sort(key=lambda row: (priority[row[2]], str(row[0].get("name") or "").casefold()))
    groups = {}
    for item, label, group in classified:
        groups.setdefault(group, []).append(item)

    story = [Spacer(1, 17*mm), para(title, "KTitle"),
        para("CORPORATE PARTNER INTELLIGENCE REPORT", "KSub"),
        para("Юридическое лицо: " + legal, "KSub"),
        para("Дата среза: " + generated, "KSub"), Spacer(1, 10*mm),
        para("ЦЕЛЬ ИССЛЕДОВАНИЯ", "KH1"),
        para("Установить публично подтверждаемую партнёрскую сеть MB KAMITEKA, определить характер каждой коммерческой или представительской связи и отделить подтверждения производителей от заявлений самой компании, исторических сведений и обычных продаж оборудования."),
        para("КРАТКИЙ ВЫВОД", "KH1"),
        para("Отчёт не считает логотип, позицию в каталоге, поставку, установку или сервисное обслуживание достаточным доказательством авторизованного дилерства. Каждая связь классифицируется отдельно; неизвестный текущий статус прямо обозначается как неизвестный."),
        para(f"В локальном досье: {len(findings)} нормализованных сущностей/связей, {counts.get('evidence', 0)} записей доказательств, {counts.get('runs', 0)} исследовательских запусков. В этот краткий отчёт включены выводы и релевантные доказательства; сырые результаты поиска и история запусков остаются в интерактивном досье и базе."),
        para("СТАТУСЫ В ЭТОМ ОТЧЁТЕ", "KH1")]
    status_rows = [[para("Категория","KSmall"),para("Количество","KSmall")]]
    for key,label in [("verified","Подтверждение производителя"),("historical","Историческая связь"),("own","Собственный бренд / OEM"),("claim","Заявление KAMITEKA"),("indirect","Каталог / проект / продажа"),("candidate","Кандидат / требует проверки")]:
        status_rows.append([para(label,"KSmall"),para(str(len(groups.get(key,[]))),"KSmall")])
    tbl=Table(status_rows,colWidths=[135*mm,35*mm],repeatRows=1)
    tbl.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor("#dce7f2")),("GRID",(0,0),(-1,-1),0.35,HexColor("#c5d0dc")),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
    story += [tbl, Spacer(1,5), para("ГРАФ СВЯЗЕЙ", "KH1")]

    graph = Drawing(500, 300)
    cx, cy = 250, 145
    graph.add(Circle(cx,cy,35,fillColor=HexColor("#17365d"),strokeColor=HexColor("#17365d")))
    graph.add(String(cx,cy-3,"KAMITEKA",fontName=font_bold,fontSize=9,textAnchor="middle",fillColor=colors.white))
    nodes = classified[:12]
    palette={"verified":HexColor("#25845b"),"historical":HexColor("#5479a8"),"own":HexColor("#8b63aa"),"claim":HexColor("#c28b32"),"indirect":HexColor("#7b8794"),"candidate":HexColor("#b75a5a")}
    import math
    for idx,(item,label,group) in enumerate(nodes):
        angle=(-math.pi/2)+(2*math.pi*idx/max(1,len(nodes)))
        x=cx+175*math.cos(angle); y=cy+105*math.sin(angle)
        graph.add(Line(cx,cy,x,y,strokeColor=palette[group],strokeWidth=1.2))
        graph.add(Circle(x,y,19,fillColor=palette[group],strokeColor=palette[group]))
        name=str(item.get("name") or "Без названия")
        short=name if len(name)<=19 else name[:17]+"…"
        graph.add(String(x,y-31,short,fontName=font_regular,fontSize=6.5,textAnchor="middle",fillColor=HexColor("#24364b")))
    story += [graph, para("Цвета узлов обозначают категорию доказательности; граф показывает связи, зафиксированные в досье, а не утверждает, что все узлы — официальные партнёры.", "KSmall"),
        para("ОСНОВНЫЕ РЕЗУЛЬТАТЫ", "KH1")]
    if not classified:
        story.append(para("В текущей локальной базе не обнаружено нормализованных связей. Перед передачей отчёта требуется синхронизировать исследовательские данные."))
    for item,label,group in classified:
        evs=item.get("evidence") if isinstance(item.get("evidence"),list) else []
        block=[para(str(item.get("name") or "Без названия"),"KH2"),
            para("Классификация: "+label+" · Уверенность: "+str(item.get("confidence") or "не оценена"),"KSmall")]
        if item.get("role"): block.append(para("Вывод: "+str(item.get("role"))))
        if not evs: block.append(para("Прямое доказательство в нормализованной базе не прикреплено.","KSmall"))
        for ev in evs[:2]:
            if ev.get("evidence_text"): block.append(para("Доказательство: "+str(ev.get("evidence_text"))))
            meta="Источник: "+str(ev.get("source_name") or "не указан")+" · Дата: "+str(ev.get("captured_at") or "не указана")
            if ev.get("territory"): meta+=" · Территория: "+str(ev.get("territory"))
            if ev.get("period"): meta+=" · Период: "+str(ev.get("period"))
            block.append(para(meta,"KSmall"))
            if ev.get("source_url"): block.append(Paragraph("Первоисточник: "+_link(ev.get("source_url")),styles["KSmall"]))
        story.append(KeepTogether(block))
    story += [para("МЕТОДОЛОГИЯ И ОГРАНИЧЕНИЯ", "KH1"),
        para("Приоритет отдаётся официальным страницам производителей, официальным дилерским каталогам и независимым публикациям. Заявления KAMITEKA, каталоги, проекты и коммерческие предложения учитываются как отдельные типы свидетельств, но не повышаются автоматически до статуса авторизованного партнёрства."),
        para("Отчёт отражает только данные, фактически присутствующие в локальной SQLite на момент формирования. Отсутствие найденного подтверждения не доказывает отсутствия партнёрских отношений. Текущий статус считается установленным только при наличии актуального источника."),
        para("ПОЛНЫЕ МАТЕРИАЛЫ", "KH1"),
        para("Подробные результаты поиска, все исходные выдержки, история запусков и открытые задачи доступны в интерактивном HTML-досье и в корпоративной базе OSINT Panel. Они намеренно не дублируются в этом кратком отчёте.")]
    def footer(canvas, doc):
        canvas.saveState(); w,h=A4
        canvas.setStrokeColor(HexColor("#c8d3df")); canvas.line(18*mm,14*mm,w-18*mm,14*mm)
        canvas.setFont(font_regular,7); canvas.setFillColor(HexColor("#64748b"))
        canvas.drawString(18*mm,9*mm,"OSINT Panel · KAMITEKA Partner Intelligence")
        canvas.drawRightString(w-18*mm,9*mm,f"Страница {doc.page}"); canvas.restoreState()
    doc=SimpleDocTemplate(output,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=20*mm,
        title="KAMITEKA — Partner Intelligence Report",author="OSINT Panel")
    doc.build(story,onFirstPage=footer,onLaterPages=footer); output.seek(0); return output


def build_kamiteka_html_report(dossier):
    """Render a compact, searchable HTML intelligence report from the same SQLite dossier."""
    import json
    from html import escape as html_escape
    findings=dossier.get("findings") if isinstance(dossier.get("findings"),list) else []
    title=html_escape(str(dossier.get("brand_name") or dossier.get("canonical_name") or "KAMITEKA"))
    rows=[]
    nodes=[]
    for item in findings:
        label,group=_kamiteka_classification(item)
        name=str(item.get("name") or "Без названия")
        evs=item.get("evidence") if isinstance(item.get("evidence"),list) else []
        links="".join('<li><a href="'+html_escape(str(e.get("source_url") or ""),quote=True)+'" target="_blank" rel="noopener">'+html_escape(str(e.get("source_name") or "Источник"))+'</a><p>'+html_escape(str(e.get("evidence_text") or ""))+'</p></li>' for e in evs[:3] if e.get("source_url"))
        rows.append('<article class="item" data-status="'+group+'"><h3>'+html_escape(name)+'</h3><b>'+html_escape(label)+'</b><p>'+html_escape(str(item.get("role") or ""))+'</p><ul>'+links+'</ul></article>')
        nodes.append({"name":name,"status":group,"label":label})
    node_json=json.dumps(nodes,ensure_ascii=False).replace("</","<\\/")
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>"""+title+""" — Partner Intelligence</title><style>
body{font:15px/1.55 system-ui,sans-serif;background:#f3f6fa;color:#17283d;margin:0}main{max-width:1100px;margin:auto;padding:28px}header,.item{background:white;border:1px solid #dce4ee;border-radius:12px;padding:20px;margin:14px 0}h1{margin:0;color:#17365d}.muted{color:#607086}.tools{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}button,input{padding:10px;border:1px solid #b9c7d8;border-radius:8px;background:white}button{cursor:pointer}.item h3{margin:0 0 5px}.item a{color:#145b9a;overflow-wrap:anywhere}svg{width:100%;height:auto;background:white;border-radius:12px;border:1px solid #dce4ee}.legend{display:flex;gap:12px;flex-wrap:wrap}.dot{display:inline-block;width:10px;height:10px;border-radius:50%}
</style><main><header><h1>"""+title+"""</h1><b>Corporate Partner Intelligence Report</b><p class="muted">Цель: установить партнёрскую сеть, характер отношений и доказательность каждой связи. Коммерческая поставка или логотип сами по себе не доказывают авторизованное партнёрство.</p></header><h2>Граф связей</h2><svg id="graph" viewBox="0 0 900 440" role="img" aria-label="Граф отношений KAMITEKA"></svg><div class="legend"><span>🟢 Производитель</span><span>🔵 Историческая связь</span><span>🟣 Собственный бренд/OEM</span><span>🟠 Заявление компании</span><span>⚪ Косвенная связь</span><span>🔴 Кандидат</span></div><div class="tools"><input id="q" placeholder="Поиск компании"><select id="filter"><option value="">Все статусы</option><option value="verified">Подтверждение производителя</option><option value="historical">Историческая связь</option><option value="own">Собственный бренд / OEM</option><option value="claim">Заявление KAMITEKA</option><option value="indirect">Косвенная связь</option><option value="candidate">Кандидат</option></select><button onclick="window.print()">Печать / сохранить PDF</button></div><h2>Компании и доказательства</h2>"""+ "".join(rows)+"""</main><script>
const nodes="""+node_json+""";const colors={verified:'#25845b',historical:'#5479a8',own:'#8b63aa',claim:'#c28b32',indirect:'#7b8794',candidate:'#b75a5a'};const svg=document.getElementById('graph'),ns='http://www.w3.org/2000/svg';function el(tag,attrs,text){const e=document.createElementNS(ns,tag);Object.entries(attrs||{}).forEach(([k,v])=>e.setAttribute(k,v));if(text)e.textContent=text;svg.appendChild(e);return e}const cx=450,cy=210;nodes.slice(0,18).forEach((n,i)=>{const a=-Math.PI/2+2*Math.PI*i/Math.min(nodes.length,18),x=cx+330*Math.cos(a),y=cy+160*Math.sin(a);el('line',{x1:cx,y1:cy,x2:x,y2:y,stroke:colors[n.status]||'#888','stroke-width':2});el('circle',{cx:x,cy:y,r:27,fill:colors[n.status]||'#888'});el('text',{x,y:y+4,'text-anchor':'middle',fill:'#fff','font-size':n.name.length>12?8:10},n.name.slice(0,15));});el('circle',{cx,cy,r:43,fill:'#17365d'});el('text',{x:cx,y:cy+4,'text-anchor':'middle',fill:'#fff','font-weight':'bold','font-size':15},'KAMITEKA');const q=document.getElementById('q'),f=document.getElementById('filter');function apply(){document.querySelectorAll('.item').forEach(e=>{e.hidden=!(e.textContent.toLowerCase().includes(q.value.toLowerCase())&&(!f.value||e.dataset.status===f.value))})}q.addEventListener('input',apply);f.addEventListener('change',apply);
</script></html>"""
