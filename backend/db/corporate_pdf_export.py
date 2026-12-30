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
