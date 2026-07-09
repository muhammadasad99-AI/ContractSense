"""
report_generator.py
Generates downloadable risk assessment reports in PDF and DOCX formats,
combining extracted fields, AI summary, and risk findings.
"""

import io
import json
import datetime as dt

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

import docx
from docx.shared import Pt, RGBColor


def _safe_json_list(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return [value] if value else []
    return value or []


def build_pdf_report(filename: str, analysis: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER, topMargin=0.7 * inch, bottomMargin=0.7 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], fontSize=18, spaceAfter=6)
    heading_style = ParagraphStyle("HeadingStyle", parent=styles["Heading2"], spaceBefore=14, spaceAfter=6)
    body_style = styles["BodyText"]

    story = []
    story.append(Paragraph("AI Contract Risk Assessment Report", title_style))
    story.append(Paragraph(f"Document: {filename}", body_style))
    story.append(Paragraph(f"Generated: {dt.datetime.now().strftime('%d %B %Y, %H:%M')}", body_style))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Overall Risk Score", heading_style))
    score = analysis.get("overall_risk_score", 0)
    story.append(Paragraph(f"<b>{score} / 100</b>", body_style))

    story.append(Paragraph("Contract Overview", heading_style))
    overview_rows = [
        ["Contract Type", analysis.get("contract_type", "-")],
        ["Parties", ", ".join(_safe_json_list(analysis.get("parties", "")))],
        ["Effective Date", analysis.get("effective_date", "-")],
        ["Expiry Date", analysis.get("expiry_date", "-")],
        ["Payment Terms", analysis.get("payment_terms", "-")],
        ["Renewal Clause", analysis.get("renewal_clause", "-")],
        ["Confidentiality Clause", analysis.get("confidentiality_clause", "-")],
        ["Termination Clause", analysis.get("termination_clause", "-")],
    ]
    table = Table(overview_rows, colWidths=[1.8 * inch, 4.2 * inch])
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    story.append(table)

    story.append(Paragraph("Executive Summary", heading_style))
    story.append(Paragraph(analysis.get("executive_summary", "-"), body_style))

    story.append(Paragraph("Key Obligations", heading_style))
    for item in _safe_json_list(analysis.get("key_obligations", "")):
        story.append(Paragraph(f"• {item}", body_style))

    story.append(Paragraph("Recommended Actions", heading_style))
    for item in _safe_json_list(analysis.get("recommended_actions", "")):
        story.append(Paragraph(f"• {item}", body_style))

    story.append(Paragraph("Risk Findings", heading_style))
    findings = analysis.get("findings", [])
    if findings:
        finding_rows = [["Type", "Severity", "Confidence", "Description"]]
        for f in findings:
            finding_rows.append([
                f.get("risk_type", "-"),
                f.get("severity", "-"),
                f"{float(f.get('confidence', 0)) * 100:.0f}%",
                f.get("description", "-"),
            ])
        ftable = Table(finding_rows, colWidths=[1.3 * inch, 0.8 * inch, 0.8 * inch, 3.1 * inch])
        ftable.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(ftable)

        story.append(Spacer(1, 8))
        for f in findings:
            story.append(Paragraph(
                f"<b>{f.get('risk_type', '')} ({f.get('severity', '')})</b>: {f.get('explanation', '')}",
                body_style
            ))
    else:
        story.append(Paragraph("No significant risks detected.", body_style))

    doc.build(story)
    return buffer.getvalue()


def build_docx_report(filename: str, analysis: dict) -> bytes:
    document = docx.Document()

    title = document.add_heading("AI Contract Risk Assessment Report", level=0)

    document.add_paragraph(f"Document: {filename}")
    document.add_paragraph(f"Generated: {dt.datetime.now().strftime('%d %B %Y, %H:%M')}")

    document.add_heading("Overall Risk Score", level=1)
    document.add_paragraph(f"{analysis.get('overall_risk_score', 0)} / 100")

    document.add_heading("Contract Overview", level=1)
    overview = {
        "Contract Type": analysis.get("contract_type", "-"),
        "Parties": ", ".join(_safe_json_list(analysis.get("parties", ""))),
        "Effective Date": analysis.get("effective_date", "-"),
        "Expiry Date": analysis.get("expiry_date", "-"),
        "Payment Terms": analysis.get("payment_terms", "-"),
        "Renewal Clause": analysis.get("renewal_clause", "-"),
        "Confidentiality Clause": analysis.get("confidentiality_clause", "-"),
        "Termination Clause": analysis.get("termination_clause", "-"),
    }
    table = document.add_table(rows=0, cols=2)
    table.style = "Light Grid Accent 1"
    for key, value in overview.items():
        row = table.add_row().cells
        row[0].text = key
        row[1].text = str(value) if value else "-"

    document.add_heading("Executive Summary", level=1)
    document.add_paragraph(analysis.get("executive_summary", "-"))

    document.add_heading("Key Obligations", level=1)
    for item in _safe_json_list(analysis.get("key_obligations", "")):
        document.add_paragraph(item, style="List Bullet")

    document.add_heading("Recommended Actions", level=1)
    for item in _safe_json_list(analysis.get("recommended_actions", "")):
        document.add_paragraph(item, style="List Bullet")

    document.add_heading("Risk Findings", level=1)
    findings = analysis.get("findings", [])
    if findings:
        ftable = document.add_table(rows=1, cols=4)
        ftable.style = "Light Grid Accent 1"
        hdr = ftable.rows[0].cells
        hdr[0].text, hdr[1].text, hdr[2].text, hdr[3].text = "Type", "Severity", "Confidence", "Description"
        for f in findings:
            row = ftable.add_row().cells
            row[0].text = f.get("risk_type", "-")
            row[1].text = f.get("severity", "-")
            row[2].text = f"{float(f.get('confidence', 0)) * 100:.0f}%"
            row[3].text = f.get("description", "-")

        document.add_paragraph("")
        for f in findings:
            p = document.add_paragraph()
            run = p.add_run(f"{f.get('risk_type', '')} ({f.get('severity', '')}): ")
            run.bold = True
            p.add_run(f.get("explanation", ""))
    else:
        document.add_paragraph("No significant risks detected.")

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()