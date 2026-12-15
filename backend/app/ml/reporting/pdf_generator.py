import io
from typing import Any

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_report_pdf_bytes(report_data: dict[str, Any]) -> bytes:
    """Render a polished multi-section PDF interview performance report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=40, bottomMargin=40, leftMargin=45, rightMargin=45)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=10,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = styles["BodyText"]

    candidate = report_data.get("candidate", {})
    scores = report_data.get("scores", {})
    filler_stats = report_data.get("filler_word_stats", {})

    elements: list[Any] = [
        Paragraph("PrepMate — Performance Report", title_style),
        Paragraph(
            f"<b>Candidate:</b> {candidate.get('name', 'Candidate')} ({candidate.get('email', '')})<br/>"
            f"<b>Category:</b> {str(report_data.get('interview_category', '')).title()} | "
            f"<b>Domain:</b> {report_data.get('domain', '')} | "
            f"<b>Difficulty:</b> {str(report_data.get('difficulty', '')).title()}<br/>"
            f"<b>Date:</b> {report_data.get('interview_date', '')} | "
            f"<b>Duration:</b> {report_data.get('duration_minutes', 0)} min | "
            f"<b>Overall Score:</b> {report_data.get('overall_score', 0)} / 100",
            body_style,
        ),
        Spacer(1, 12),
    ]

    # Score Summary Table
    elements.append(Paragraph("Score Breakdown", heading_style))
    score_rows = [
        ["Dimension", "Score (0-100)"],
        ["Overall Performance", f"{report_data.get('overall_score', 0)}"],
        ["Technical Correctness", f"{scores.get('technical', 0)}"],
        ["Communication", f"{scores.get('communication', 0)}"],
        ["Relevance", f"{scores.get('relevance', 0)}"],
        ["Answer Structure", f"{scores.get('structure', 0)}"],
        ["Behavioral (STAR)", f"{scores.get('behavioral', 0)}"],
    ]
    score_table = Table(score_rows, colWidths=[240, 140])
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(score_table)
    elements.append(Spacer(1, 12))

    # Vector Score Bar Chart
    drawing = Drawing(420, 150)
    chart = VerticalBarChart()
    chart.x = 40
    chart.y = 25
    chart.height = 105
    chart.width = 340
    chart.data = [[
        float(scores.get("technical", 0)),
        float(scores.get("communication", 0)),
        float(scores.get("relevance", 0)),
        float(scores.get("structure", 0)),
        float(scores.get("behavioral", 0)),
    ]]
    chart.categoryAxis.categoryNames = ["Technical", "Comm.", "Relevance", "Structure", "Behavioral"]
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 100
    chart.valueAxis.valueStep = 20
    chart.bars[0].fillColor = colors.HexColor("#2563eb")
    drawing.add(chart)
    elements.append(drawing)
    elements.append(Spacer(1, 8))

    # Speech & Filler Statistics
    elements.append(Paragraph("Observable Speech & Language Metrics", heading_style))
    elements.append(
        Paragraph(
            f"Total Words: {filler_stats.get('total_words', 0)} | "
            f"Filler Words: {filler_stats.get('total_fillers', 0)} | "
            f"Filler Rate: {filler_stats.get('filler_rate_percent', 0)}%",
            body_style,
        )
    )

    # Question-by-Question Evaluation
    elements.append(Paragraph("Question-Wise Evaluation", heading_style))
    for qe in report_data.get("question_evaluations", []):
        elements.append(
            Paragraph(
                f"<b>Q{qe.get('sequence_number')}: [{qe.get('topic')}] "
                f"(Score: {qe.get('overall_score')}/100)</b><br/>"
                f"<i>Question:</i> {qe.get('question_text')}<br/>"
                f"<i>Feedback:</i> {qe.get('feedback')}<br/>"
                f"<i>Suggested Answer:</i> {qe.get('suggested_answer')}",
                body_style,
            )
        )
        elements.append(Spacer(1, 8))

    # Improvement Plan
    elements.append(Paragraph("Recommended Topics & Improvement Plan", heading_style))
    topics = ", ".join(report_data.get("recommended_topics", [])) or "N/A"
    elements.append(Paragraph(f"<b>Recommended Topics:</b> {topics}", body_style))
    for idx, step in enumerate(report_data.get("improvement_plan", []), start=1):
        elements.append(Paragraph(f"{idx}. {step}", body_style))

    doc.build(elements)
    return buffer.getvalue()
