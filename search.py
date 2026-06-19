"""
search.py
Wraps the Tavily API: turns a claim into a search query, retrieves
evidence, and tags each source with a credibility level so weak
evidence can be deprioritized later in the pipeline.
"""

from tavily import TavilyClient
from tenacity import retry, stop_after_attempt, wait_exponential

import config
from utils import EvidenceItem, domain_of


def build_search_query(claim_text: str) -> str:
    """Keep the query close to the claim itself - Tavily's own search-depth
    handling does better with natural language than over-engineered queries."""
    query = claim_text.strip()
    if len(query) > 350:
        query = query[:350]
    return query


def score_credibility(url: str) -> str:
    domain = domain_of(url).lower()
    if any(d in domain for d in config.HIGH_CREDIBILITY_DOMAINS):
        return "High"
    if any(d in domain for d in config.MEDIUM_CREDIBILITY_DOMAINS):
        return "Medium"
    return "Low"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
def _tavily_search(client: TavilyClient, query: str, max_results: int):
    return client.search(
        query=query,
        search_depth="advanced",
        max_results=max_results,
        include_answer=False,
    )


def gather_evidence(
    client: TavilyClient, claim_text: str, max_results: int = config.MAX_SEARCH_RESULTS
) -> list[EvidenceItem]:
    """
    Searches the live web for evidence relevant to a single claim.
    Returns a list of EvidenceItem, each tagged with a credibility level.
    Sorted so High-credibility sources come first (helps both the LLM
    prompt and the UI emphasize the strongest evidence).
    """
    query = build_search_query(claim_text)

    try:
        raw = _tavily_search(client, query, max_results)
    except Exception:
        return []

    results = raw.get("results", []) if isinstance(raw, dict) else []

    evidence = []
    for r in results:
        url = r.get("url", "")
        snippet = (r.get("content") or "").strip()
        if not url or not snippet:
            continue
        evidence.append(
            EvidenceItem(
                title=r.get("title", "Untitled source"),
                url=url,
                snippet=snippet[:600],
                credibility=score_credibility(url),
            )
        )

    credibility_rank = {"High": 0, "Medium": 1, "Low": 2}
    evidence.sort(key=lambda e: credibility_rank.get(e.credibility, 3))

    return evidence
