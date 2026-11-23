"""API: экспорт контактов в CSV или Excel."""
from __future__ import annotations
import csv
import io
from datetime import datetime
from flask import Response, jsonify, request
from modules.db.get_export_rows import get_export_rows
from modules.web.export_headers import EXPORT_HEADERS, HEADER_RU

def api_export():
    fmt = request.args.get("format", "csv").lower()
    tag = request.args.get("tag")
    tag_id = int(tag) if tag and str(tag).isdigit() else None
    rows = get_export_rows(tag_id)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if fmt == "xlsx":
        try:
            from openpyxl import Workbook
        except ImportError:
            return jsonify({"error": "Для Excel установите openpyxl: pip install openpyxl"}), 500
        wb = Workbook()
        ws = wb.active
        ws.title = "Контакты"
        ws.append([HEADER_RU[h] for h in EXPORT_HEADERS])
        for row in rows:
            ws.append([row.get(h, "") for h in EXPORT_HEADERS])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return Response(
            buf.getvalue(),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=peopledb_{stamp}.xlsx"},
        )

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=EXPORT_HEADERS, extrasaction="ignore")
    writer.writerow(HEADER_RU)
    for row in rows:
        writer.writerow(row)
    data = "\ufeff" + output.getvalue()
    return Response(
        data.encode("utf-8"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=peopledb_{stamp}.csv"},
    )
