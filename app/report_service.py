import uuid

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate


def generate_report(
    image_path,
    disease,
    confidence,
    severity,
    cause,
    treatment,
    prevention,
    resolve_static_path_fn,
    public_static_path_fn,
    location_name=None,
    temperature_c=None,
    humidity_pct=None,
    precipitation_mm=None,
    risk_note=None,
    risk_score=None,
):
    report_filename = f"report_{uuid.uuid4()}.pdf"
    report_path = resolve_static_path_fn(report_filename)

    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("AI Crop Disease Diagnosis Report", styles["Title"]))
    story.append(Paragraph(f"<b>Disease:</b> {disease}", styles["Normal"]))
    story.append(Paragraph(f"<b>Confidence:</b> {confidence}", styles["Normal"]))
    story.append(Paragraph(f"<b>Severity:</b> {severity}", styles["Normal"]))
    story.append(Paragraph(f"<b>Cause:</b> {cause}", styles["Normal"]))
    story.append(Paragraph(f"<b>Treatment:</b> {treatment}", styles["Normal"]))
    story.append(Paragraph(f"<b>Prevention:</b> {prevention}", styles["Normal"]))
    if location_name:
        story.append(Paragraph(f"<b>Location:</b> {location_name}", styles["Normal"]))
    if temperature_c is not None:
        story.append(Paragraph(f"<b>Temperature:</b> {temperature_c:.1f} C", styles["Normal"]))
    if humidity_pct is not None:
        story.append(Paragraph(f"<b>Humidity:</b> {humidity_pct:.0f}%", styles["Normal"]))
    if precipitation_mm is not None:
        story.append(Paragraph(f"<b>Precipitation:</b> {precipitation_mm:.1f} mm", styles["Normal"]))
    if risk_score is not None:
        story.append(Paragraph(f"<b>Environmental Risk Index:</b> {risk_score:.0f}/100", styles["Normal"]))
    if risk_note:
        story.append(Paragraph(f"<b>Environmental Note:</b> {risk_note}", styles["Normal"]))

    story.append(Image(image_path, width=400, height=300))

    pdf = SimpleDocTemplate(report_path)
    pdf.build(story)
    return public_static_path_fn(report_filename)
