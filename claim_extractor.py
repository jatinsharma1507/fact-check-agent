"""
claim_extractor.py
Gemini-powered agent that reads document text and extracts checkable
factual claims, then classifies each into High / Medium / Low priority
so the verification stage can spend its API budget on what matters most.
"""

import json

from google import genai
from google.genai import types

import config
from pdf_processor import truncate_for_llm
from utils import Claim, safe_parse_json


def _assign_priority(claim_type: str) -> str:
    t = (claim_type or "").strip().lower()
    if t in config.HIGH_PRIORITY_TYPES:
        return "High"
    if t in config.MEDIUM_PRIORITY_TYPES:
        return "Medium"
    return "Low"


def _deduplicate(claims: list[Claim]) -> list[Claim]:
    seen = set()
    unique = []
    for c in claims:
        key = c.text.strip().lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(c)
    return unique


def extract_claims(client: genai.Client, document_text: str, max_claims: int = config.MAX_CLAIMS_DEFAULT) -> list[Claim]:
    """
    Calls Gemini once with the full (truncated) document text and asks it to
    return a JSON array of {claim, type} objects. Returns a deduplicated,
    priority-tagged list of Claim objects, sorted High -> Medium -> Low.
    """
    prompt = config.CLAIM_EXTRACTION_PROMPT.format(
        document_text=truncate_for_llm(document_text)
    )

    response = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,           # low temperature: this is extraction, not creative writing
            response_mime_type="application/json",
        ),
    )

    try:
        raw_claims = safe_parse_json(response.text)
    except (json.JSONDecodeError, ValueError):
        raw_claims = []

    if not isinstance(raw_claims, list):
        raw_claims = []

    claims = []
    for item in raw_claims:
        if not isinstance(item, dict):
            continue
        text = str(item.get("claim", "")).strip()
        claim_type = str(item.get("type", "general_fact")).strip().lower()
        if not text:
            continue
        claims.append(Claim(text=text, type=claim_type, priority=_assign_priority(claim_type)))

    claims = _deduplicate(claims)
    claims.sort(key=lambda c: config.PRIORITY_ORDER.get(c.priority, 9))

    if len(claims) > max_claims:
        claims = claims[:max_claims]

    return claims
