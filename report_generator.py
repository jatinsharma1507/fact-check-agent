"""
report_generator.py
Premium feature: turns the verification results into a polished,
downloadable PDF report (and a raw JSON export) - so the output of
TruthLayer AI can leave the browser and land in someone's inbox.
"""

import json
import textwrap
from datetime import datetime

from fpdf import FPDF

from utils import VerificationResult

STATUS_COLORS = {
    "Verified": (34, 153, 84),
    "Inaccurate": (230, 162, 60),
    "False": (220, 76, 76),
}


class _ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(20, 20, 30)
        self.cell(0, 10, "TruthLayer AI - Fact-Check Report", new_x="LMARGIN", new_y="NEXT")

        self.set_font("Helvetica", "", 9)
        self.set_text_color(110, 110, 120)
        self.cell(
            0,
            6,
            datetime.now().strftime("Generated %Y-%m-%d %H:%M"),
            new_x="LMARGIN",
            new_y="NEXT",
        )

        self.ln(2)
        self.set_draw_color(220, 220, 225)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _safe(text):
    if text is None:
        return ""
    return str(text).encode("latin-1", "replace").decode("latin-1")


def _wrap_long_text(text, width=80):
    """
    Prevent FPDF from crashing on long URLs or long strings without spaces.
    """
    if not text:
        return ""

    text = _safe(text)

    lines = []
    for line in text.splitlines():
        if len(line) > width:
            lines.extend(textwrap.wrap(line, width=width))
        else:
            lines.append(line)

    return "\n".join(lines)


def build_pdf_report(
    results: list[VerificationResult],
    executive_summary: str,
    source_filename: str = "document.pdf",
) -> bytes:
    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    verified = sum(1 for r in results if r.status == "Verified")
    inaccurate = sum(1 for r in results if r.status == "Inaccurate")
    false_ct = sum(1 for r in results if r.status == "False")

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        f"Source document: {_safe(source_filename)}",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(
        0,
        7,
        f"Total claims checked: {len(results)}",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_text_color(*STATUS_COLORS["Verified"])
    pdf.cell(
        0,
        7,
        f"Verified: {verified}",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_text_color(*STATUS_COLORS["Inaccurate"])
    pdf.cell(
        0,
        7,
        f"Inaccurate / outdated: {inaccurate}",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_text_color(*STATUS_COLORS["False"])
    pdf.cell(
        0,
        7,
        f"False: {false_ct}",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_text_color(20, 20, 30)

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        "Executive Summary",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(190, 6, _wrap_long_text(executive_summary))
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        "Detailed Findings",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.ln(1)

    for i, r in enumerate(results, 1):
        if pdf.get_y() > 255:
            pdf.add_page()

        color = STATUS_COLORS.get(r.status, (90, 90, 90))

        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*color)
        pdf.cell(
            0,
            6,
            f"{i}. [{r.status}] - confidence {r.confidence}%",
            new_x="LMARGIN",
            new_y="NEXT",
        )

        pdf.set_text_color(20, 20, 30)

        pdf.set_font("Helvetica", "B", 9.5)
        pdf.multi_cell(
            190,
            5.5,
            _wrap_long_text(f"Claim: {_safe(r.claim.text)}"),
        )

        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(
            190,
            5.5,
            _wrap_long_text(f"Corrected fact: {_safe(r.correct_fact)}"),
        )

        pdf.multi_cell(
            190,
            5.5,
            _wrap_long_text(f"Reasoning: {_safe(r.reason)}"),
        )

        if r.key_source_urls:
            pdf.set_font("Helvetica", "I", 8.5)
            pdf.set_text_color(90, 90, 150)

            for url in r.key_source_urls[:3]:
                pdf.multi_cell(
                    190,
                    5,
                    _wrap_long_text(url),
                )

            pdf.set_text_color(20, 20, 30)

        pdf.ln(2)
        pdf.set_draw_color(235, 235, 238)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

    return bytes(pdf.output())


def build_json_report(results: list[VerificationResult], executive_summary: str) -> str:
    payload = {
        "generated_at": datetime.now().isoformat(),
        "executive_summary": executive_summary,
        "total_claims": len(results),
        "results": [
            {
                "claim": r.claim.text,
                "type": r.claim.type,
                "priority": r.claim.priority,
                "status": r.status,
                "confidence": r.confidence,
                "correct_fact": r.correct_fact,
                "reason": r.reason,
                "sources": [
                    {
                        "title": e.title,
                        "url": e.url,
                        "credibility": e.credibility,
                    }
                    for e in r.evidence
                ],
            }
            for r in results
        ],
    }

    return json.dumps(payload, indent=2)