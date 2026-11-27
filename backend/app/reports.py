"""PDF inspection report."""

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .config import CATEGORIES, IMAGES_DIR, SETTINGS

DECISION_COLORS = {"PASS": colors.HexColor("#15803d"), "REJECT": colors.HexColor("#b91c1c")}
DARK = colors.HexColor("#0f172a")
MUTED = colors.HexColor("#64748b")
LINE = colors.HexColor("#e2e8f0")


def _image(filename, width=80 * mm):
    path = IMAGES_DIR / filename if filename else None
    if not path or not path.exists():
        return Paragraph("Image not available", getSampleStyleSheet()["Normal"])
    img = Image(str(path))
    img.drawHeight = width * img.imageHeight / img.imageWidth
    img.drawWidth = width
    return img


def build_report(inspection: dict) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"VisionGuard inspection {inspection['code']}")
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], textColor=DARK, alignment=0, fontSize=20, spaceAfter=2)
    muted = ParagraphStyle("muted", parent=styles["Normal"], textColor=MUTED, fontSize=9)
    heading = ParagraphStyle("heading", parent=styles["Heading3"], textColor=DARK, spaceBefore=10)

    decision = inspection["decision"]
    decision_style = ParagraphStyle("decision", parent=styles["Title"], fontSize=26, alignment=0,
                                    textColor=DECISION_COLORS.get(decision, DARK))

    story = [
        Paragraph("VisionGuard — Inspection Report", title),
        Paragraph(f"{inspection['code']} &nbsp;·&nbsp; {inspection['created_at'].replace('T', ' ')}", muted),
        Spacer(1, 8 * mm),
        Paragraph(decision, decision_style),
        Paragraph(f"Severity: <b>{inspection['severity']}</b>", styles["Normal"]),
        Spacer(1, 6 * mm),
        Paragraph("Results", heading),
    ]

    rows = [
        ["Product", CATEGORIES.get(inspection["category"], inspection["category"])],
        ["Classifier check", f"{CATEGORIES.get(inspection['predicted_category'], '-')} "
                             f"({inspection['product_confidence'] or 0:.1f}% confidence)"],
        ["Defect regions", str(inspection["defect_regions"])],
        ["Highest defect confidence", f"{inspection['max_confidence']:.1f}%"],
        ["Affected area", f"{inspection['affected_area']:.2f}% of the product"],
        ["Defect / product pixels", f"{inspection['defect_pixels']:,} / {inspection['inspection_pixels']:,}"],
        ["Image size", f"{inspection['image_width']} × {inspection['image_height']} px"],
        ["Decision rules", f"defect confidence ≥ {SETTINGS['conf_threshold'] * 100:.1f}% → REJECT; "
                           f"affected area ≥ {SETTINGS['severity_threshold']:.0f}% → Severe"],
    ]
    table = Table(rows, colWidths=[55 * mm, 119 * mm])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [table, Paragraph("Images", heading)]

    images = Table(
        [[_image(inspection["original_image"]), _image(inspection["result_image"])],
         [Paragraph("Original", muted), Paragraph("Detected defects (red), area outside product dimmed", muted)]],
        colWidths=[87 * mm, 87 * mm],
    )
    images.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(images)

    doc.build(story)
    buffer.seek(0)
    return buffer
