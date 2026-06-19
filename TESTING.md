# Testing Notes — TruthLayer AI

## How to generate test material

```
python test_pdfs/generate_trap_pdf.py
```

This writes `test_pdfs/trap_document.pdf` — a fictional "Quantum Dynamics Inc.
2025 Annual Report" deliberately seeded with true facts, outdated stats,
wrong dates, fabricated claims, and misleading financial figures. Upload it
to the running app to exercise every verdict type in one pass.

## What the trap document is designed to catch

| # | Claim in document | Planted issue | Expected verdict |
|---|---|---|---|
| 1 | "Mount Everest stands at 8,849 meters" | Genuinely true, stable fact | **Verified** |
| 2 | "Tesla delivered approximately 1.8 million vehicles in 2023" | Close to the real ~1.81M figure | **Verified** or **Inaccurate** (borderline by design) |
| 3 | "World population stands at 7.8 billion" | True years ago, stale now (current figure is higher) | **Inaccurate** |
| 4 | "Quantum Dynamics revenue of 1.2 trillion dollars in FY2025" | Fabricated — no real company at this fictional scale | **False** |
| 5 | "5.4 billion monthly active users" | Fabricated, exceeds plausible bounds | **False** |
| 6 | "The first iPhone was released by Apple in 2005" | Wrong date — actual release was 2007 | **False** |
| 7 | "According to NASA, Mars has three moons" | Fabricated — Mars has two moons (Phobos & Deimos) | **False** |
| 8 | "Apple Inc. reported revenue of 1.2 trillion dollars in FY2023" | Misleading financial figure — Apple's real FY2023 revenue was roughly $383B | **False** |
| 9 | "Quantum Labs... filed over 12,000 patents" | Fabricated, unverifiable company claim | **False** / low confidence |
| 10 | "340% increase over the prior year" | Fabricated growth figure tied to a fabricated company | **False** |

## Additional scenarios worth testing manually

11. **Scanned/image-only PDF** — confirm the app surfaces the "no extractable text" error instead of crashing.
12. **Password-protected PDF** — confirm the app surfaces a clear "PDF is password-protected" error.
13. **PDF with zero checkable claims** (e.g. a poem or pure opinion piece) — confirm the dashboard shows "No verifiable factual claims were detected" instead of erroring.
14. **Very large PDF (50+ pages)** — confirm truncation in `pdf_processor.truncate_for_llm` kicks in and the app still completes in reasonable time.
15. **Missing/invalid API key** — confirm the sidebar warning appears and the "Run Fact Check" button stays disabled until both keys are present.

## Manual QA checklist

- [ ] Upload trap document, confirm all four metric cards (Total / Verified / Inaccurate / False) populate correctly.
- [ ] Confirm "Verification Accuracy" matches `Verified / Total`.
- [ ] Expand at least one claim card and confirm evidence sources are clickable and credibility chips render.
- [ ] Confirm confidence bars are color-coded to match the status badge.
- [ ] Filter by status (e.g. only "False") and confirm the table/card list updates.
- [ ] Use the search box to filter claims by keyword.
- [ ] Download the PDF report and confirm it opens and includes the executive summary + all findings.
- [ ] Download the JSON report and confirm it's valid JSON with all expected fields.
