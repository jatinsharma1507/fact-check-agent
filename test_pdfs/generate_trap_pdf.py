"""
generate_trap_pdf.py
Produces a realistic-looking "company report" PDF deliberately seeded with:
  - a few genuinely TRUE, checkable facts (the system should mark these Verified)
  - OUTDATED statistics (true once, stale now -> Inaccurate)
  - WRONG dates (-> False)
  - FABRICATED / hallucinated "facts" (-> False)
  - MISLEADING financial figures (-> False or Inaccurate)
  - one NEAR-CORRECT figure (right ballpark, slightly off -> Inaccurate)

Run from the project root:
    python test_pdfs/generate_trap_pdf.py

Output: test_pdfs/trap_document.pdf
"""

import os

from fpdf import FPDF

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "trap_document.pdf")

TITLE = "Quantum Dynamics Inc. — 2025 Annual Shareholder Report"

BODY = """
Quantum Dynamics Inc. — 2025 Annual Shareholder Report

1. Letter to Shareholders

It has been a landmark year for Quantum Dynamics Inc. Our teams across
engineering, sales, and research have driven the company to new heights,
and we are proud to share the highlights of fiscal year 2025 with our
shareholders.

2. Company Performance

Quantum Dynamics reported revenue of 1.2 trillion dollars in fiscal year
2025, representing a 340% increase over the prior year. Our active user
base grew to 5.4 billion monthly active users worldwide, making Quantum
Dynamics the largest software company on the planet by user count.

For comparison, Apple Inc. reported revenue of 1.2 trillion dollars in
fiscal year 2023, underscoring how quickly Quantum Dynamics has closed
the gap with the world's most valuable technology companies.

3. Product and Engineering Milestones

The first iPhone was released by Apple in 2005, and our engineering
philosophy continues to draw inspiration from that era of mobile
innovation. Our flagship product, QuantumOS, was first launched in March
2021 and has since been downloaded over 900 million times.

According to NASA, Mars has three moons, and our upcoming "Project
Olympus" satellite platform is named in honor of Olympus Mons, the
tallest known volcano in the solar system.

4. Global Reach and Market Position

Mount Everest, the tallest mountain above sea level, stands at 8,849
meters, a benchmark our internal "Summit Index" uses to describe
ambitious engineering goals. As of this report, world population stands
at 7.8 billion people, and Quantum Dynamics products are used in over
150 countries.

5. Financial Outlook

Tesla delivered approximately 1.8 million vehicles in 2023, a figure we
often cite internally when benchmarking operational scale against other
high-growth manufacturers. Quantum Dynamics' board has approved a stock
buyback program of 50 billion dollars, to be executed over the next two
fiscal quarters.

Our research division, Quantum Labs, was founded in 2010 and has filed
over 12,000 patents to date, more than any other company in our sector
according to internal estimates.

6. Closing Remarks

We remain grateful to our employees, partners, and shareholders for
their continued trust. Quantum Dynamics is committed to transparency,
innovation, and long-term value creation for everyone who believes in
our mission.
"""


def generate():
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 9, TITLE)
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 11)

    for paragraph in BODY.strip().split("\n\n"):
        clean = " ".join(paragraph.split())
        if clean.startswith(tuple("123456")) and ". " in clean[:4]:
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(0, 7, clean)
            pdf.set_font("Helvetica", "", 11)
        else:
            pdf.multi_cell(0, 6.5, clean)
            pdf.ln(2)

    pdf.output(OUTPUT_PATH)
    print(f"Trap document written to {OUTPUT_PATH}")


if __name__ == "__main__":
    generate()
