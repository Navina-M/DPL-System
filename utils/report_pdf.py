from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT


RISK_COLORS = {
    "Low": colors.HexColor("#28a745"),
    "Medium": colors.HexColor("#ffc107"),
    "High": colors.HexColor("#fd7e14"),
    "Critical": colors.HexColor("#dc3545"),
}


def generate_pdf_report(
    filename: str,
    file_type: str,
    detections: dict,
    categories: dict,
    total_score: int,
    risk_level: str,
    ner_results: dict,
) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        "Title",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#1a1a2e"),
        spaceAfter=4,
        alignment=TA_CENTER,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#666666"),
        alignment=TA_CENTER,
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "Heading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1a1a2e"),
        spaceBefore=14,
        spaceAfter=6,
    )
    normal_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#333333"),
        spaceAfter=4,
    )

    story.append(Paragraph("Sensitive Information Detection Report", title_style))
    story.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 12))

    meta_data = [
        ["Field", "Value"],
        ["Filename", filename],
        ["File Type", file_type],
        ["Scan Timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        ["Total Risk Score", str(total_score)],
        ["Risk Level", risk_level],
    ]
    meta_table = Table(meta_data, colWidths=[2.5 * inch, 4.5 * inch])
    risk_color = RISK_COLORS.get(risk_level, colors.black)
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("BACKGROUND", (1, 4), (1, 4), risk_color),
        ("TEXTCOLOR", (1, 4), (1, 4), colors.white),
        ("FONTNAME", (1, 4), (1, 4), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Detection Summary by Category", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 6))

    if categories:
        for cat_name, items in categories.items():
            story.append(Paragraph(f"<b>{cat_name}</b>", normal_style))
            for item in items:
                story.append(Paragraph(
                    f"&nbsp;&nbsp;&nbsp;• {item['label']}: <b>{item['count']}</b> occurrence(s) — Risk Score: +{item['risk_score']}",
                    normal_style
                ))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No sensitive information detected.", normal_style))

    if ner_results and "error" not in ner_results:
        story.append(Spacer(1, 8))
        story.append(Paragraph("Named Entity Recognition (NER) Results", heading_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 6))
        for entity_type, entities in ner_results.items():
            if entities:
                story.append(Paragraph(
                    f"<b>{entity_type}:</b> {', '.join(entities[:10])}",
                    normal_style
                ))

    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
    story.append(Paragraph(
        "This report was generated automatically by the Sensitive Information Detection System. "
        "Handle findings with appropriate data privacy and security measures.",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#999999"), alignment=TA_CENTER)
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer
