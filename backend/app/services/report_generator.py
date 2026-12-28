"""Commercial-grade downloadable PDF Verification Report generator (ReportLab)."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.verification import VerificationResult

NAVY = colors.HexColor("#0f294a")
LIGHT_BG = colors.HexColor("#f3f7fc")
GREEN = colors.HexColor("#047857")
RED = colors.HexColor("#b91c1c")
AMBER = colors.HexColor("#b45309")


def generate_verification_report_pdf(result: VerificationResult, reports_dir: Path) -> Path:
    """Create a polished PDF verification report saved under `reports_dir`."""
    reports_dir.resolve().mkdir(parents=True, exist_ok=True)
    filename = f"{result.verification_code}_report.pdf"
    output_path = (reports_dir / filename).resolve()
    if output_path.parent != reports_dir.resolve():
        raise ValueError("Unsafe report path detected.")

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title=f"Campus Seal Verification Report — {result.verification_code}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CSTitle", parent=styles["Heading1"], textColor=colors.white, fontSize=16, leading=20)
    sub_style = ParagraphStyle("CSSub", parent=styles["Normal"], textColor=colors.HexColor("#dce7f5"), fontSize=9.5)
    h2_style = ParagraphStyle("CSH2", parent=styles["Heading2"], textColor=NAVY, fontSize=11.5, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("CSBody", parent=styles["Normal"], fontSize=9.2, leading=13, textColor=colors.HexColor("#1e293b"))
    small_style = ParagraphStyle("CSSmall", parent=styles["Normal"], fontSize=8, leading=11, textColor=colors.HexColor("#475569"))

    status_color = (
        GREEN if result.status in ("VERIFIED", "VERIFIED OFFICIAL")
        else RED if result.status == "NOT VERIFIED"
        else AMBER
    )

    story = []

    # Branded Navy Banner
    banner = Table(
        [
            [
                Paragraph("<b>CAMPUS SEAL</b> — Document Authenticity Report", title_style),
            ],
            [
                Paragraph(
                    f"Verify Before You Trust  |  Verification ID: <b>{escape(result.verification_code)}</b>",
                    sub_style,
                )
            ],
        ],
        colWidths=[178 * mm],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 8))

    # Verdict Box
    verdict_tbl = Table(
        [
            [
                Paragraph(f"<b>STATUS: {escape(result.status)}</b>", ParagraphStyle("V", fontSize=13, textColor=colors.white)),
                Paragraph(
                    f"<b>Confidence: {result.confidence_score:.1f}%</b>"
                    if result.status in ("VERIFIED", "VERIFIED OFFICIAL")
                    else f"<b>Result: {escape(result.status)}</b>",
                    ParagraphStyle("C", fontSize=10, textColor=colors.white, alignment=2),
                ),
            ]
        ],
        colWidths=[110 * mm, 68 * mm],
    )
    verdict_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), status_color),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(verdict_tbl)
    story.append(Spacer(1, 8))

    # Summary table
    filename_display = result.document.original_filename if result.document else "N/A"
    sha_display = result.document.sha256_hash if result.document else "N/A"
    ext_info = result.document.extracted if result.document else None
    ocr_status = (
        "Not needed (embedded text extracted)"
        if not (ext_info and ext_info.ocr_used)
        else (f"Used — {ext_info.ocr_notes}" if ext_info.ocr_available else f"Unavailable — {ext_info.ocr_notes}")
    )
    info_rows = [
        ["Uploaded Filename", escape(filename_display)],
        ["Claimed University", escape(result.claimed_university)],
        ["Identified University", escape(result.identified_university or "Not identified")],
        ["Document Category", escape(result.document_type)],
        ["OCR Extraction Status", escape(ocr_status[:160])],
        ["Verification Timestamp", result.verified_at.strftime("%Y-%m-%d %H:%M:%S UTC")],
        ["SHA-256 File Hash", f"<font size='7'>{escape(sha_display)}</font>"],
    ]
    tbl = Table([[Paragraph(f"<b>{k}</b>", body_style), Paragraph(v, body_style)] for k, v in info_rows], colWidths=[52 * mm, 126 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl)

    # Conclusion
    story.append(Paragraph("Conclusion & Assessment", h2_style))
    story.append(Paragraph(escape(result.explanation), body_style))

    def add_bullet_section(heading: str, items: list[str], empty_text: str) -> None:
        story.append(Paragraph(heading, h2_style))
        if not items:
            story.append(Paragraph(escape(empty_text), small_style))
            return
        for item in items[:15]:
            story.append(Paragraph(f"• {escape(str(item))}", body_style))

    add_bullet_section("Matched Information", result.matched_items or [], "No authoritative matches recorded.")
    add_bullet_section("Mismatched Information", result.mismatched_items or [], "No direct contradictions detected.")
    add_bullet_section("Suspicious Findings", result.suspicious_findings or [], "No suspicious anomalies flagged.")

    # Evidence Summary Table
    story.append(Paragraph("Evidence Breakdown", h2_style))
    ev_rows = [["Category", "Check", "Outcome", "Details"]]
    for ev in (result.evidence_items or [])[:20]:
        ev_rows.append([
            Paragraph(escape(ev.check_category.upper()), small_style),
            Paragraph(escape(ev.check_name), small_style),
            Paragraph(f"<b>{escape(ev.outcome.upper())}</b>", small_style),
            Paragraph(escape(ev.details[:180]), small_style),
        ])
    ev_tbl = Table(ev_rows, colWidths=[28 * mm, 44 * mm, 20 * mm, 86 * mm], repeatRows=1)
    ev_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(ev_tbl)

    # Official sources
    source_lines = [f"{r.get('title', '')} — {r.get('url', '')}" for r in (result.official_source_refs or [])]
    add_bullet_section("Official Source References", source_lines, "No external source reference matched during check.")

    # Signature note
    story.append(Paragraph("Digital Signature Validation", h2_style))
    sig_note = result.signature_result.notes if result.signature_result else "No signature validation record."
    story.append(Paragraph(escape(sig_note), body_style))

    # Legal disclaimer
    story.append(Spacer(1, 10))
    disclaimer = Table(
        [
            [
                Paragraph(
                    "<b>IMPORTANT DISCLAIMER:</b> This report is an <b>automated evidence-based assessment</b> "
                    "generated locally by Campus Seal without external paid AI APIs. It is <b>NOT an official "
                    "university certificate</b> and does not guarantee 100% fraud detection. When critical, "
                    "always confirm directly with the university's Office of the Controller of Examinations or Registrar.",
                    small_style,
                )
            ]
        ],
        colWidths=[178 * mm],
    )
    disclaimer.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disclaimer)

    doc.build(story)
    return output_path
