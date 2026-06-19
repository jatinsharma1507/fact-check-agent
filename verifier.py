"""
verifier.py
Gemini-powered verification agent. Takes one claim + its gathered evidence
and returns a structured verdict. Also orchestrates the "verify all claims"
stage in parallel (ThreadPoolExecutor) so a 15-claim document doesn't take
15x the latency of a single call.
"""

import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from google import genai
from google.genai import types
from tavily import TavilyClient

import config
from search import gather_evidence
from utils import Claim, EvidenceItem, VerificationResult, clamp, safe_parse_json


def _format_evidence_block(evidence: list[EvidenceItem]) -> str:
    if not evidence:
        return "No web evidence was found for this claim."
    lines = []
    for i, e in enumerate(evidence):
        lines.append(
            f"[{i}] ({e.credibility} credibility) {e.title}\n"
            f"    URL: {e.url}\n"
            f"    Snippet: {e.snippet}"
        )
    return "\n\n".join(lines)


def _credibility_adjustment(evidence: list[EvidenceItem]) -> int:
    """Light-touch confidence nudge: claims backed by zero High/Medium
    sources shouldn't sit at 90+ confidence even if the LLM is bullish."""
    if not evidence:
        return -25
    best = min((0 if e.credibility == "High" else 1 if e.credibility == "Medium" else 2) for e in evidence)
    return {0: 0, 1: -5, 2: -12}[best]


def verify_single_claim(
    gemini_client: genai.Client,
    tavily_client: TavilyClient,
    claim: Claim,
) -> VerificationResult:
    """End-to-end: search for evidence, then ask Gemini to verify the claim
    against that evidence. Never raises - falls back to a safe 'Inaccurate /
    needs review' result so one bad claim can't crash the whole batch."""

    evidence = gather_evidence(tavily_client, claim.text)
    evidence_block = _format_evidence_block(evidence)

    prompt = config.VERIFICATION_PROMPT.format(claim=claim.text, evidence_block=evidence_block)

    parsed = {}
    try:
        response = gemini_client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
        parsed = safe_parse_json(response.text)
    except (json.JSONDecodeError, ValueError):
        parsed = {}
    except Exception:
        parsed = {}

    status = parsed.get("status", "Inaccurate")
    if status not in ("Verified", "Inaccurate", "False"):
        status = "Inaccurate"

    confidence = parsed.get("confidence", 40)
    try:
        confidence = int(confidence)
    except (TypeError, ValueError):
        confidence = 40
    confidence = clamp(confidence + _credibility_adjustment(evidence), 0, 100)

    correct_fact = (parsed.get("correct_fact") or "").strip() or (
        "Unable to confirm a corrected fact - evidence was insufficient. Manual review recommended."
    )
    reason = (parsed.get("reason") or "").strip() or (
        "The model did not return a clear explanation; evidence was too sparse to verify confidently."
    )

    key_indices = parsed.get("key_sources", []) or []
    key_urls = []
    for idx in key_indices:
        if isinstance(idx, int) and 0 <= idx < len(evidence):
            key_urls.append(evidence[idx].url)

    return VerificationResult(
        claim=claim,
        status=status,
        confidence=confidence,
        correct_fact=correct_fact,
        reason=reason,
        evidence=evidence,
        key_source_urls=key_urls or [e.url for e in evidence[:2]],
    )


def verify_all_claims(
    gemini_client: genai.Client,
    tavily_client: TavilyClient,
    claims: list[Claim],
    progress_callback=None,
) -> list[VerificationResult]:
    """
    Runs verify_single_claim across all claims using a small thread pool.
    progress_callback(done_count, total_count, last_result) is invoked after
    each claim finishes, so the Streamlit UI can render a live progress bar
    instead of one long blocking spinner.
    """
    results: list[VerificationResult] = [None] * len(claims)
    total = len(claims)
    done = 0

    with ThreadPoolExecutor(max_workers=config.VERIFY_CONCURRENCY) as pool:
        future_to_index = {
            pool.submit(verify_single_claim, gemini_client, tavily_client, claim): i
            for i, claim in enumerate(claims)
        }
        for future in as_completed(future_to_index):
            i = future_to_index[future]
            try:
                results[i] = future.result()
            except Exception as e:
                results[i] = VerificationResult(
                    claim=claims[i],
                    status="Inaccurate",
                    confidence=0,
                    correct_fact="Verification failed due to a system error.",
                    reason=f"Internal error during verification: {e}",
                    evidence=[],
                )
            done += 1
            if progress_callback:
                progress_callback(done, total, results[i])

    return results


def generate_executive_summary(gemini_client: genai.Client, results: list[VerificationResult]) -> str:
    if not results:
        return "No claims were extracted from this document."

    lines = []
    for r in results:
        lines.append(f"- [{r.status}] {r.claim.text} (confidence {r.confidence}%)")
    results_block = "\n".join(lines)

    prompt = config.EXECUTIVE_SUMMARY_PROMPT.format(results_block=results_block)

    try:
        response = gemini_client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.3),
        )
        return (response.text or "").strip() or _fallback_summary(results)
    except Exception:
        return _fallback_summary(results)


def _fallback_summary(results: list[VerificationResult]) -> str:
    verified = sum(1 for r in results if r.status == "Verified")
    inaccurate = sum(1 for r in results if r.status == "Inaccurate")
    false_ct = sum(1 for r in results if r.status == "False")
    return (
        f"{len(results)} claims checked: {verified} verified, "
        f"{inaccurate} inaccurate or outdated, and {false_ct} false."
    )
