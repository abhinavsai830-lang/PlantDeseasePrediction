import csv
import io
import os
import uuid
from datetime import datetime, timedelta, timezone

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def read_cases(path, read_json_file):
    return read_json_file(path, [])


def write_cases(path, cases, limit, write_json_file):
    write_json_file(path, cases[-limit:])


def read_links(path, read_json_file):
    return read_json_file(path, {})


def write_links(path, data, write_json_file):
    write_json_file(path, data)


def create_shared_history_link(
    content_bytes,
    extension,
    media_type,
    within_days,
    static_dir,
    shared_links_path,
    shared_links_lock,
    read_links_fn,
    write_links_fn,
):
    share_id = uuid.uuid4().hex
    filename = f"history_{share_id}.{extension}"
    file_path = os.path.join(static_dir, "shared_exports", filename)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(content_bytes)

    expires_at = datetime.now(timezone.utc) + timedelta(hours=72)
    with shared_links_lock:
        links = read_links_fn()
        links[share_id] = {
            "file_path": file_path,
            "filename": filename,
            "media_type": media_type,
            "expires_at": expires_at.isoformat(),
            "within_days": within_days,
        }
        cleaned = {}
        now = datetime.now(timezone.utc)
        for key, value in links.items():
            try:
                exp = datetime.fromisoformat(value.get("expires_at", ""))
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=timezone.utc)
                if exp > now:
                    cleaned[key] = value
            except (TypeError, ValueError):
                continue
        write_links_fn(cleaned)

    return share_id, expires_at.isoformat()


def log_prediction_history(case, history_path, history_lock, read_cases_fn, write_cases_fn):
    with history_lock:
        cases = read_cases_fn()
        cases.append(case)
        write_cases_fn(cases)


def get_filtered_history_cases(device_id, within_days, history_path, history_lock, read_cases_fn):
    if not device_id:
        return []

    with history_lock:
        all_cases = read_cases_fn()

    cutoff = datetime.now(timezone.utc) - timedelta(days=within_days)
    filtered = []
    for case in all_cases:
        if case.get("device_id") != device_id:
            continue
        try:
            ts = datetime.fromisoformat(case.get("timestamp"))
        except (TypeError, ValueError):
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts >= cutoff:
            current = dict(case)
            current["_ts"] = ts
            filtered.append(current)
    filtered.sort(key=lambda x: x["_ts"], reverse=True)
    return filtered


def summarize_prediction_history(device_id, within_days, get_filtered_history_cases_fn):
    filtered = get_filtered_history_cases_fn(device_id, within_days)
    if not filtered:
        return {
            "total_scans": 0,
            "last_7_days": 0,
            "severity_counts": {"High": 0, "Moderate": 0, "Low": 0, "None": 0},
            "top_diseases": [],
            "recent_scans": [],
            "repeat_alert": None,
        }

    now_utc = datetime.now(timezone.utc)
    last7_cutoff = now_utc - timedelta(days=7)
    repeat_cutoff = now_utc - timedelta(days=14)

    severity_counts = {"High": 0, "Moderate": 0, "Low": 0, "None": 0}
    disease_counts = {}
    repeat_counts = {}
    for case in filtered:
        sev = case.get("severity", "None")
        if sev not in severity_counts:
            severity_counts["None"] += 1
        else:
            severity_counts[sev] += 1

        disease = case.get("disease") or "Unknown"
        disease_counts[disease] = disease_counts.get(disease, 0) + 1
        if case["_ts"] >= repeat_cutoff:
            repeat_counts[disease] = repeat_counts.get(disease, 0) + 1

    top_diseases = [{"name": n, "count": c} for n, c in sorted(disease_counts.items(), key=lambda x: x[1], reverse=True)[:5]]
    recent_scans = [{
        "timestamp": c["_ts"].isoformat(),
        "disease": c.get("disease"),
        "severity": c.get("severity"),
        "confidence": c.get("confidence"),
        "location_name": c.get("location_name"),
        "risk_index": c.get("environmental_risk_index"),
    } for c in filtered[:8]]
    last_7_days = sum(1 for c in filtered if c["_ts"] >= last7_cutoff)

    repeat_alert = None
    for disease, count in sorted(repeat_counts.items(), key=lambda x: x[1], reverse=True):
        if disease != "Unknown" and count >= 3:
            repeat_alert = {
                "disease": disease,
                "count_14_days": count,
                "message": f"Repeat disease alert: {disease} appeared {count} times in the last 14 days.",
            }
            break

    return {
        "total_scans": len(filtered),
        "last_7_days": last_7_days,
        "severity_counts": severity_counts,
        "top_diseases": top_diseases,
        "recent_scans": recent_scans,
        "repeat_alert": repeat_alert,
    }


def build_history_csv_content(cases):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Timestamp", "Disease", "Severity", "Confidence",
        "Location", "Temperature_C", "Humidity_pct",
        "Precipitation_mm", "Environmental_Risk_Index",
    ])
    for c in cases:
        writer.writerow([
            c.get("timestamp", ""),
            c.get("disease", ""),
            c.get("severity", ""),
            c.get("confidence", ""),
            c.get("location_name", ""),
            c.get("temperature_c", ""),
            c.get("humidity_pct", ""),
            c.get("precipitation_mm", ""),
            c.get("environmental_risk_index", ""),
        ])
    return output.getvalue()


def build_history_pdf_bytes(cases, within_days):
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(buffer)
    story = []

    story.append(Paragraph("PlantAI Farmer History Report", styles["Title"]))
    story.append(Paragraph(f"Time Range: Last {within_days} days", styles["Normal"]))
    story.append(Spacer(1, 10))

    table_data = [["Time", "Disease", "Severity", "Confidence", "Location"]]
    for c in cases[:40]:
        table_data.append([
            c.get("timestamp", "")[:19].replace("T", " "),
            str(c.get("disease", ""))[:24],
            c.get("severity", ""),
            str(c.get("confidence", "")),
            str(c.get("location_name", ""))[:26],
        ])

    if len(table_data) == 1:
        table_data.append(["-", "No records", "-", "-", "-"])

    table = Table(table_data, colWidths=[95, 120, 65, 70, 140])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(table)

    doc.build(story)
    return buffer.getvalue()
