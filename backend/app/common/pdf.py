import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_styles = getSampleStyleSheet()
TITLE = ParagraphStyle("MF_Title", parent=_styles["Title"], fontSize=16, spaceAfter=2)
ORG = ParagraphStyle("MF_Org", parent=_styles["Heading2"], fontSize=13, spaceAfter=1)
SMALL = ParagraphStyle("MF_Small", parent=_styles["Normal"], fontSize=8, textColor=colors.grey)
BODY = ParagraphStyle("MF_Body", parent=_styles["Normal"], fontSize=9, leading=12)
SECTION = ParagraphStyle("MF_Section", parent=_styles["Heading3"], fontSize=10.5, spaceBefore=8, spaceAfter=3)


def build_pdf(
    *,
    title: str,
    organization: str,
    subtitle: str | None = None,
    meta_rows: list[tuple[str, str]] | None = None,
    story: list | None = None,
    footer_text: str = "Computer generated document.",
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=20 * mm, title=title,
    )
    elements: list = [Paragraph(organization, ORG)]
    if subtitle:
        elements.append(Paragraph(subtitle, SMALL))
    elements += [Spacer(1, 4), Paragraph(title, TITLE), Spacer(1, 6)]
    if meta_rows:
        data = [[Paragraph(f"<b>{label}</b>", BODY), Paragraph(str(value), BODY)] for label, value in meta_rows]
        table = Table(data, colWidths=[38 * mm, 135 * mm])
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]))
        elements += [table, Spacer(1, 8)]
    if story:
        elements += story
    elements += [Spacer(1, 16), Paragraph(footer_text, SMALL)]

    def on_page(canvas, doc_):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#0f766e"))
        canvas.setLineWidth(0.8)
        canvas.line(18 * mm, 16 * mm, A4[0] - 18 * mm, 16 * mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.grey)
        canvas.drawString(18 * mm, 11 * mm, "MediFlow HMS")
        canvas.drawRightString(A4[0] - 18 * mm, 11 * mm, f"Page {doc_.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=on_page, onLaterPages=on_page)
    return buffer.getvalue()


def data_table(rows: list[list], col_widths: list[float] | None = None) -> Table:
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table
