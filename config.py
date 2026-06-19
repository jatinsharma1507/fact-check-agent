"""
config.py
Central place for every constant, prompt template, and tunable knob.
Keeping this separate means the rest of the codebase never hardcodes
"magic" prompts or thresholds - one file to tune the whole product.
"""

# ----------------------------------------------------------------------
# App identity
# ----------------------------------------------------------------------
APP_NAME = "TruthLayer AI"
APP_TAGLINE = "Verify every claim before the world does."

# ----------------------------------------------------------------------
# Models
# ----------------------------------------------------------------------
GEMINI_MODEL = "gemini-2.5-flash"

# ----------------------------------------------------------------------
# Claim priority weights (used for sort order + scoring)
# ----------------------------------------------------------------------
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

HIGH_PRIORITY_TYPES = {"statistic", "percentage", "revenue", "user_count", "financial", "growth_figure"}
MEDIUM_PRIORITY_TYPES = {"date", "company_fact", "technical_metric"}
LOW_PRIORITY_TYPES = {"general_fact"}

# ----------------------------------------------------------------------
# Source credibility
# ----------------------------------------------------------------------
# Domains we trust highly out of the box. This list is intentionally
# short and editable - extend it for your own domain (finance, health, etc).
HIGH_CREDIBILITY_DOMAINS = [
    ".gov", ".gov.in", ".edu", "who.int", "worldbank.org", "imf.org",
    "un.org", "reuters.com", "apnews.com", "bloomberg.com", "ft.com",
    "wsj.com", "nature.com", "sec.gov", "rbi.org.in", "nasa.gov",
    "statista.com", "oecd.org",
]

MEDIUM_CREDIBILITY_DOMAINS = [
    "wikipedia.org", "forbes.com", "techcrunch.com", "businessinsider.com",
    "cnbc.com", "bbc.com", "theguardian.com", "nytimes.com", "economictimes.indiatimes.com",
]

# Anything not in either list above defaults to "Low" credibility.

# ----------------------------------------------------------------------
# Confidence scoring bands (mirrors the assignment spec)
# ----------------------------------------------------------------------
CONFIDENCE_BANDS = [
    (95, 100, "Multiple authoritative sources agree."),
    (70, 94, "Evidence mostly supports the claim."),
    (50, 69, "Mixed evidence across sources."),
    (0, 49, "Weak or insufficient evidence."),
]

# ----------------------------------------------------------------------
# Pipeline limits (cost + latency guardrails - product thinking)
# ----------------------------------------------------------------------
MAX_CLAIMS_DEFAULT = 18          # hard cap so a 40-page PDF doesn't burn the whole API quota
MAX_SEARCH_RESULTS = 5
VERIFY_CONCURRENCY = 4           # parallel worker threads for verification stage
REQUEST_TIMEOUT_SECONDS = 30

# ----------------------------------------------------------------------
# Prompts
# ----------------------------------------------------------------------

CLAIM_EXTRACTION_PROMPT = """You are a precise fact-extraction engine for a fact-checking platform.

Read the document text below and extract every CHECKABLE FACTUAL CLAIM:
statistics, percentages, dates, financial figures, revenue/user-count numbers,
growth figures, technical metrics, and concrete product/business claims that
state a verifiable number, date, or fact.

STRICTLY IGNORE:
- Opinions ("this is the best product")
- Marketing slogans / vague superlatives ("industry-leading", "world-class")
- Generic statements with no checkable number, date, or named fact
- Claims about the future / predictions ("will reach $1B by 2030") unless they
  cite a specific past data point worth checking

For every claim assign a "type" from this exact set:
statistic, percentage, date, financial, revenue, user_count, growth_figure,
technical_metric, company_fact, general_fact

Respond with ONLY a JSON array, no markdown fences, no commentary, in this
exact shape:
[
  {{"claim": "the exact claim restated as one self-contained sentence", "type": "statistic"}}
]

If there are no checkable claims, respond with [].

DOCUMENT TEXT:
---
{document_text}
---
"""

VERIFICATION_PROMPT = """You are a rigorous fact-verification analyst. You will be given a CLAIM
extracted from a document, plus EVIDENCE gathered from live web search.

Your job: decide if the evidence supports, contradicts, or only partially
supports the claim. Be skeptical - a claim is only "Verified" if the evidence
clearly and directly supports it.

Definitions:
- "Verified": the evidence clearly confirms the claim as stated (numbers/dates match).
- "Inaccurate": the claim is partially true, outdated, or close-but-wrong
  (e.g. right metric but stale figure, rounding way off, mismatched year).
- "False": the evidence directly contradicts the claim, or no credible
  evidence supports it at all (including fabricated-sounding claims).

CLAIM:
"{claim}"

EVIDENCE (from live web search):
{evidence_block}

Respond with ONLY a JSON object, no markdown fences, in this exact shape:
{{
  "status": "Verified",
  "confidence": 95,
  "correct_fact": "the accurate, up-to-date fact, stated plainly",
  "reason": "one or two sentence explanation citing what the evidence shows",
  "key_sources": [0, 1]
}}

Rules:
- "confidence" is an integer 0-100 reflecting how strongly the evidence supports your verdict.
- "correct_fact" must NEVER be empty - if the claim is correct, restate it as the correct fact.
- "reason" must NEVER be empty.
- "key_sources" is a list of the evidence index numbers (as given below) that most influenced your verdict.
"""

EXECUTIVE_SUMMARY_PROMPT = """You are writing a one-paragraph executive summary for a fact-checking
report, for a busy reader who will not read the full results table.

Results:
{results_block}

Write 2-3 sentences, plain English, no markdown, that names the headline
number of claims checked, how many were verified vs inaccurate vs false, and
calls out the single most important or alarming finding by name if there is one.
"""
