import os
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import Table, TableStyle
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics


def generate_report(output_path,
                    image_path,
                    disease,
                    confidence,
                    severity,
                    suggestion):

    doc = SimpleDocTemplate(output_path)
    elements = []

    styles = getSampleStyleSheet()

    title_style = styles["Heading1"]
    normal_style = styles["Normal"]

    # Title
    elements.append(Paragraph("Crop Disease Detection Report", title_style))
    elements.append(Spacer(1, 0.3 * inch))

    # Date
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    elements.append(Paragraph(f"Generated On: {now}", normal_style))
    elements.append(Spacer(1, 0.3 * inch))

    # Table for prediction results
    data = [
        ["Predicted Disease", disease],
        ["Confidence Score", f"{confidence:.2f}"],
        ["Severity Level", severity],
    ]

    table = Table(data, colWidths=[2.5 * inch, 3 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 0.4 * inch))

    # Suggestion
    elements.append(Paragraph("<b>Recommendation:</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph(suggestion, normal_style))
    elements.append(Spacer(1, 0.4 * inch))

    # Image
    if os.path.exists(image_path):
        elements.append(Paragraph("<b>Uploaded Image:</b>", styles["Heading3"]))
        elements.append(Spacer(1, 0.2 * inch))
        img = Image(image_path, width=4 * inch, height=3 * inch)
        elements.append(img)

    doc.build(elements)