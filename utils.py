"""
utils.py
Small shared helpers used across modules: robust LLM-JSON parsing,
domain/credibility helpers, and dataclasses for the pipeline's shape.
"""

import json
import re
from dataclasses import dataclass, field


# ----------------------------------------------------------------------
# Dataclasses - give the pipeline a typed shape instead of passing raw dicts
# everywhere (easier to extend, easier to unit test).
# ----------------------------------------------------------------------

@dataclass
class Claim:
    text: str
    type: str
    priority: str = "Medium"


@dataclass
class EvidenceItem:
    title: str
    url: str
    snippet: str
    credibility: str = "Low"


@dataclass
class VerificationResult:
    claim: Claim
    status: str               # Verified | Inaccurate | False
    confidence: int
    correct_fact: str
    reason: str
    evidence: list[EvidenceItem] = field(default_factory=list)
    key_source_urls: list[str] = field(default_factory=list)


# ----------------------------------------------------------------------
# Robust JSON parsing for LLM output
# ----------------------------------------------------------------------

def safe_parse_json(raw_text: str):
    """
    LLMs occasionally wrap JSON in markdown fences or add stray commentary
    despite instructions. This strips that defensively instead of crashing
    the whole pipeline on one malformed response.
    """
    if raw_text is None:
        raise ValueError("Empty response from model.")

    text = raw_text.strip()

    # Strip ```json ... ``` or ``` ... ``` fences
    fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()

    # If there's still leading/trailing prose, grab the outermost JSON object/array
    first_brace = min(
        (i for i in [text.find("{"), text.find("[")] if i != -1),
        default=-1,
    )
    if first_brace > 0:
        text = text[first_brace:]

    last_close = max(text.rfind("}"), text.rfind("]"))
    if last_close != -1:
        text = text[: last_close + 1]

    return json.loads(text)


def domain_of(url: str) -> str:
    match = re.search(r"https?://(?:www\.)?([^/]+)", url or "")
    return match.group(1) if match else ""


def clamp(value, lo, hi):
    return max(lo, min(hi, value))
