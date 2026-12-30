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
    """Create a concise client-ready partner intelligence report, not a raw database dump."""
    from reportlab.graphics.shapes import Drawing, Line, Circle, String
    from reportlab.lib.colors import HexColor
    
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
    generated = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M") + " (всемирное координированное время)"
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
        para("АНАЛИТИЧЕСКИЙ ОТЧЁТ О ПАРТНЁРСКИХ СВЯЗЯХ", "KSub"),
        para("Юридическое лицо: " + legal, "KSub"),
        para("Дата среза: " + generated, "KSub"), Spacer(1, 10*mm),
        para("ЦЕЛЬ ИССЛЕДОВАНИЯ", "KH1"),
        para("Установить публично подтверждаемую партнёрскую сеть MB KAMITEKA, определить характер каждой коммерческой или представительской связи и отделить подтверждения производителей от заявлений самой компании, исторических сведений и обычных продаж оборудования."),
        para("КРАТКИЙ ВЫВОД", "KH1"),
        para("Отчёт не считает логотип, позицию в каталоге, поставку, установку или сервисное обслуживание достаточным доказательством авторизованного дилерства. Каждая связь классифицируется отдельно; неизвестный текущий статус прямо обозначается как неизвестный."),
        para(f"В локальном досье: {len(findings)} нормализованных сущностей/связей, {counts.get('evidence', 0)} записей доказательств, {counts.get('runs', 0)} исследовательских запусков. В этот краткий отчёт включены выводы и релевантные доказательства; сырые результаты поиска и история запусков остаются в интерактивном досье и базе."),
        para("СТАТУСЫ В ЭТОМ ОТЧЁТЕ", "KH1")]
    status_rows = [[para("Категория","KSmall"),para("Количество","KSmall")]]
    for key,label in [("verified","Подтверждение производителя"),("historical","Историческая связь"),("own","Собственная марка / контрактное производство"),("claim","Заявление KAMITEKA"),("indirect","Каталог / проект / продажа"),("candidate","Кандидат / требует проверки")]:
        status_rows.append([para(label,"KSmall"),para(str(len(groups.get(key,[]))),"KSmall")])
    tbl=Table(status_rows,colWidths=[135*mm,35*mm],repeatRows=1)
    tbl.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor("#dce7f2")),("GRID",(0,0),(-1,-1),0.35,HexColor("#c5d0dc")),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
    story += [tbl, Spacer(1,5), para("ГРАФ СВЯЗЕЙ", "KH1")]

    # Реальный граф отношений: узлы — компании, рёбра — только сохранённые в БД связи.
    # Позиции рассчитываются силовой моделью (отталкивание узлов + притяжение по рёбрам),
    # а не размещаются декоративным кругом.
    graph = Drawing(480, 315)
    palette={"verified":HexColor("#16845b"),"historical":HexColor("#4779b8"),"own":HexColor("#8655a6"),"claim":HexColor("#c18a2c"),"indirect":HexColor("#68798b"),"candidate":HexColor("#b94d58")}
    graph_items = classified[:24]
    graph_nodes = [{"id":"kamiteka","label":"KAMITEKA","group":"root"}]
    graph_edges = []
    for idx,(item,label,group) in enumerate(graph_items):
        node_id = "n"+str(idx)
        graph_nodes.append({"id":node_id,"label":str(item.get("name") or "Без названия")[:24],"group":group})
        graph_edges.append(("kamiteka",node_id,label))
    import math, random
    rng = random.Random(20261230)
    positions = {node["id"]:[rng.uniform(70,410),rng.uniform(55,260)] for node in graph_nodes}
    positions["kamiteka"]=[240.0,157.0]
    # Fruchterman-Reingold-подобная модель: отталкивание всех узлов,
    # пружины по существующим рёбрам и ограничение области графа.
    area_w,area_h=430.0,270.0
    k=math.sqrt((area_w*area_h)/max(1,len(graph_nodes)))
    for iteration in range(180):
        disp={node["id"]:[0.0,0.0] for node in graph_nodes}
        for i,left in enumerate(graph_nodes):
            for right in graph_nodes[i+1:]:
                dx=positions[left["id"]][0]-positions[right["id"]][0]
                dy=positions[left["id"]][1]-positions[right["id"]][1]
                dist=max(0.5,math.hypot(dx,dy))
                force=(k*k)/dist
                fx=dx/dist*force; fy=dy/dist*force
                disp[left["id"]][0]+=fx; disp[left["id"]][1]+=fy
                disp[right["id"]][0]-=fx; disp[right["id"]][1]-=fy
        for source,target,_ in graph_edges:
            dx=positions[source][0]-positions[target][0]
            dy=positions[source][1]-positions[target][1]
            dist=max(0.5,math.hypot(dx,dy))
            force=(dist*dist)/max(1.0,k)
            fx=dx/dist*force; fy=dy/dist*force
            disp[source][0]-=fx; disp[source][1]-=fy
            disp[target][0]+=fx; disp[target][1]+=fy
        temperature=max(1.2,18.0*(1.0-iteration/180.0))
        for node in graph_nodes:
            nid=node["id"]
            if nid=="kamiteka": continue
            dx,dy=disp[nid]; dist=max(0.5,math.hypot(dx,dy))
            step=min(dist,temperature)
            positions[nid][0]=min(455,max(25,positions[nid][0]+dx/dist*step))
            positions[nid][1]=min(285,max(25,positions[nid][1]+dy/dist*step))
    by_id={node["id"]:node for node in graph_nodes}
    for source,target,edge_label in graph_edges:
        x1,y1=positions[source]; x2,y2=positions[target]
        group=by_id[target]["group"]
        graph.add(Line(x1,y1,x2,y2,strokeColor=palette[group],strokeWidth=1.5))
        mx,my=(x1+x2)/2,(y1+y2)/2
        graph.add(String(mx,my+4,edge_label[:24],fontName=font_regular,fontSize=5.2,textAnchor="middle",fillColor=HexColor("#526174")))
    for node in graph_nodes:
        x,y=positions[node["id"]]
        is_root=node["id"]=="kamiteka"
        radius=23 if is_root else 13
        fill=HexColor("#17365d") if is_root else palette[node["group"]]
        graph.add(Circle(x,y,radius,fillColor=fill,strokeColor=HexColor("#ffffff"),strokeWidth=0.7))
        label=node["label"]
        graph.add(String(x,y-radius-8,label[:20],fontName=font_bold if is_root else font_regular,
            fontSize=6.5 if is_root else 5.8,textAnchor="middle",fillColor=HexColor("#24364b")))
    story += [graph, para("Граф построен по фактическим связям, сохранённым в базе. Цвет рёбер показывает тип подтверждения. Если источник подтверждает только контакт, проект или заявление компании, граф не превращает это в дилерское назначение.", "KSmall"),
        para("ОСНОВНЫЕ РЕЗУЛЬТАТЫ", "KH1")]
    if not classified:
        story.append(para("В текущей локальной базе не обнаружено нормализованных связей. Перед передачей отчёта требуется синхронизировать исследовательские данные."))
    for item,label,group in classified:
        evs=item.get("evidence") if isinstance(item.get("evidence"),list) else []
        block=[para(str(item.get("name") or "Без названия"),"KH2"),
            para("Статус связи: "+label+" · Уровень уверенности: "+_ru_confidence(item.get("confidence")),"KSmall")]
        if item.get("role"): block.append(para("Вывод: "+_ru_role(str(item.get("role")), group)))
        if not evs: block.append(para("Прямое доказательство в нормализованной базе не прикреплено.","KSmall"))
        for ev in evs[:2]:
            if ev.get("evidence_text") and _contains_cyrillic(str(ev.get("evidence_text"))): block.append(para("Фрагмент доказательства: "+str(ev.get("evidence_text"))))
            elif ev.get("evidence_text"): block.append(para("Содержание первоисточника учтено при классификации; оригинальная формулировка доступна по ссылке.","KSmall"))
            meta="Первоисточник: официальный или независимый материал · Дата фиксации: "+str(ev.get("captured_at") or "не указана")
            if ev.get("territory") and _contains_cyrillic(str(ev.get("territory"))): meta+=" · Территория: "+str(ev.get("territory"))
            if ev.get("period") and _contains_cyrillic(str(ev.get("period"))): meta+=" · Период: "+str(ev.get("period"))
            block.append(para(meta,"KSmall"))
            if ev.get("source_url"): block.append(Paragraph("Первоисточник: "+_link(ev.get("source_url")),styles["KSmall"]))
        story.extend(block)
    story += [para("МЕТОДОЛОГИЯ И ОГРАНИЧЕНИЯ", "KH1"),
        para("Приоритет отдаётся официальным страницам производителей, официальным дилерским каталогам и независимым публикациям. Заявления KAMITEKA, каталоги, проекты и коммерческие предложения учитываются как отдельные типы свидетельств, но не повышаются автоматически до статуса авторизованного партнёрства."),
        para("Отчёт отражает только данные, фактически присутствующие в локальной SQLite на момент формирования. Отсутствие найденного подтверждения не доказывает отсутствия партнёрских отношений. Текущий статус считается установленным только при наличии актуального источника."),
        para("ПОЛНЫЕ МАТЕРИАЛЫ", "KH1"),
        para("Подробные результаты поиска, все исходные выдержки, история запусков и открытые задачи доступны в интерактивном HTML-досье и в корпоративной базе OSINT Panel. Они намеренно не дублируются в этом кратком отчёте.")]
    def footer(canvas, doc):
        canvas.saveState(); w,h=A4
        canvas.setStrokeColor(HexColor("#c8d3df")); canvas.line(18*mm,14*mm,w-18*mm,14*mm)
        canvas.setFont(font_regular,7); canvas.setFillColor(HexColor("#64748b"))
        canvas.drawString(18*mm,9*mm,"Панель аналитики · Досье KAMITEKA")
        canvas.drawRightString(w-18*mm,9*mm,f"Страница {doc.page}"); canvas.restoreState()
    doc=SimpleDocTemplate(output,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=20*mm,
        title="KAMITEKA — аналитический отчёт о партнёрских связях",author="OSINT Panel")
    doc.build(story,onFirstPage=footer,onLaterPages=footer); output.seek(0); return output
