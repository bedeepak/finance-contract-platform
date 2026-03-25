"""
Export service - generates DOCX reports from contract analysis results.
"""
import io
import os
from datetime import datetime
from typing import List
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from app.models.contract import Contract
from app.models.clause import Clause, RiskLevel
from app.models.gap_analysis import GapAnalysis


RISK_COLORS = {
    "high": RGBColor(0xDC, 0x26, 0x26),    # red
    "medium": RGBColor(0xD9, 0x77, 0x06),   # amber
    "low": RGBColor(0x05, 0x96, 0x69),      # green
}


def _add_colored_heading(doc, text: str, level: int, color: RGBColor = None):
    heading = doc.add_heading(text, level=level)
    if color:
        for run in heading.runs:
            run.font.color.rgb = color
    return heading


def _add_risk_badge(paragraph, risk_level: str):
    run = paragraph.add_run(f" [{risk_level.upper()} RISK] ")
    run.bold = True
    color = RISK_COLORS.get(risk_level, RGBColor(0x64, 0x74, 0x8B))
    run.font.color.rgb = color


def generate_contract_report(
    contract: Contract,
    clauses: List[Clause],
    gap_analysis: GapAnalysis,
) -> bytes:
    """
    Generate a comprehensive DOCX report for a contract analysis.
    Returns the DOCX file as bytes.
    """
    doc = Document()

    # ─── Page Setup ───────────────────────────────────────────────────────────
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)

    # ─── Title Page ───────────────────────────────────────────────────────────
    title = doc.add_heading("Contract Analysis Report", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("Finance Contract Clause Extraction & Risk Analysis Platform")
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)

    doc.add_paragraph()

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(f"Contract: {contract.original_filename}\n").bold = True
    meta.add_run(f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M UTC')}\n")
    meta.add_run(f"Status: {contract.status.value.upper()}")

    doc.add_page_break()

    # ─── Executive Summary ────────────────────────────────────────────────────
    doc.add_heading("Executive Summary", 1)

    if gap_analysis:
        risk_score = gap_analysis.overall_risk_score or 0
        risk_summary = gap_analysis.risk_summary or {}

        summary_para = doc.add_paragraph()
        summary_para.add_run("Overall Risk Score: ").bold = True
        score_run = summary_para.add_run(f"{risk_score}/100")
        score_run.bold = True
        if risk_score >= 70:
            score_run.font.color.rgb = RISK_COLORS["high"]
        elif risk_score >= 40:
            score_run.font.color.rgb = RISK_COLORS["medium"]
        else:
            score_run.font.color.rgb = RISK_COLORS["low"]

        stats = doc.add_paragraph()
        stats.add_run(f"Total Clauses Analyzed: {len(clauses)}\n").bold = False
        stats.add_run(f"High Risk Clauses: {risk_summary.get('high', 0)}\n")
        stats.add_run(f"Medium Risk Clauses: {risk_summary.get('medium', 0)}\n")
        stats.add_run(f"Low Risk Clauses: {risk_summary.get('low', 0)}")

        # Recommendations
        if gap_analysis.recommendations:
            doc.add_heading("Key Recommendations", 2)
            for rec in gap_analysis.recommendations[:5]:
                p = doc.add_paragraph(rec, style="List Bullet")

        # Missing clauses
        if gap_analysis.missing_clauses:
            doc.add_heading("Missing Clauses", 2)
            for mc in gap_analysis.missing_clauses:
                doc.add_paragraph(mc, style="List Bullet")

    doc.add_page_break()

    # ─── Clause Analysis ──────────────────────────────────────────────────────
    doc.add_heading("Detailed Clause Analysis", 1)

    if not clauses:
        doc.add_paragraph("No clauses were extracted from this contract.")
    else:
        # Group by risk level
        high_clauses = [c for c in clauses if c.risk_level == RiskLevel.HIGH]
        medium_clauses = [c for c in clauses if c.risk_level == RiskLevel.MEDIUM]
        low_clauses = [c for c in clauses if c.risk_level == RiskLevel.LOW]

        for group_name, group_clauses, color in [
            ("High Risk Clauses", high_clauses, RISK_COLORS["high"]),
            ("Medium Risk Clauses", medium_clauses, RISK_COLORS["medium"]),
            ("Low Risk Clauses", low_clauses, RISK_COLORS["low"]),
        ]:
            if not group_clauses:
                continue

            _add_colored_heading(doc, group_name, 2, color)

            for i, clause in enumerate(group_clauses, 1):
                # Clause header
                p = doc.add_paragraph()
                p.add_run(f"{i}. {clause.clause_type.value.replace('_', ' ').title()}").bold = True
                _add_risk_badge(p, clause.risk_level.value)

                # Metadata
                meta_p = doc.add_paragraph()
                meta_p.add_run(f"Confidence: {clause.confidence_score:.0%}  |  ")
                if clause.similarity_score is not None:
                    meta_p.add_run(f"Similarity to Standard: {clause.similarity_score:.0%}  |  ")
                meta_p.add_run(f"Review: {clause.review_status.value.upper()}")
                meta_p.runs[-1].font.size = Pt(9)
                meta_p.runs[-1].font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

                # Original text
                doc.add_heading("Clause Text:", 4)
                text_p = doc.add_paragraph(clause.original_text)
                text_p.style.font.size = Pt(9)

                # Risk factors
                if clause.risk_factors:
                    doc.add_heading("Risk Factors:", 4)
                    for rf in clause.risk_factors:
                        doc.add_paragraph(rf, style="List Bullet")

                # AI explanation
                if clause.ai_explanation:
                    doc.add_heading("Analysis:", 4)
                    doc.add_paragraph(clause.ai_explanation)

                # AI suggestion
                if clause.ai_suggestion:
                    doc.add_heading("Recommended Improvement:", 4)
                    suggest_p = doc.add_paragraph(clause.ai_suggestion)
                    for run in suggest_p.runs:
                        run.font.color.rgb = RGBColor(0x05, 0x96, 0x69)

                # Reviewer comment
                if clause.reviewer_comment:
                    doc.add_heading("Reviewer Comment:", 4)
                    doc.add_paragraph(f'"{clause.reviewer_comment}"')

                doc.add_paragraph()  # spacing

    doc.add_page_break()

    # ─── Gap Analysis Detail ──────────────────────────────────────────────────
    if gap_analysis and gap_analysis.non_standard_clauses:
        doc.add_heading("Non-Standard Clause Details", 1)
        for ns in gap_analysis.non_standard_clauses:
            p = doc.add_paragraph()
            p.add_run(f"Clause Type: {ns.get('clause_type', 'Unknown').replace('_', ' ').title()}").bold = True
            doc.add_paragraph(ns.get("issue", ""))

    # ─── Footer ───────────────────────────────────────────────────────────────
    doc.add_page_break()
    footer_p = doc.add_paragraph()
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer_p.add_run(
        "Generated by Finance Contract Clause Extraction & Risk Analysis Platform\n"
        "This report is for informational purposes only and does not constitute legal advice."
    )
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    # Save to bytes
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
