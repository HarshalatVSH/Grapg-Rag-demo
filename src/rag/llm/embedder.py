"""OpenAI text-embedding-3-small client — 1536 dimensions.

Used to embed claim/denial text for vector similarity search in Neo4j.
Batch API is used for seeding; single embed for query-time retrieval.
"""

from openai import AsyncOpenAI
from src.core.config import settings

EMBED_MODEL = "text-embedding-3-small"
EMBED_DIMS = 1536

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


async def embed_text(text: str) -> list[float]:
    """Embed a single string. Returns a 1536-dim vector."""
    resp = await _get_client().embeddings.create(
        model=EMBED_MODEL,
        input=text.strip()[:8000],  # token safety limit
    )
    return resp.data[0].embedding


async def embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed multiple strings in one API call (max 2048 inputs per call)."""
    cleaned = [t.strip()[:8000] for t in texts]
    resp = await _get_client().embeddings.create(
        model=EMBED_MODEL,
        input=cleaned,
    )
    # API returns embeddings in same order as input
    return [item.embedding for item in sorted(resp.data, key=lambda x: x.index)]


def claim_text(claim: dict) -> str:
    """Canonical text representation of a claim node for embedding."""
    codes = " ".join(claim.get("procedure_codes", []))
    return (
        f"Claim {claim.get('claim_id', '')} "
        f"procedures {codes} "
        f"status {claim.get('status', '')} "
        f"payer {claim.get('payer_id', '')} "
        f"billed {claim.get('billed_amount', 0)}"
    ).strip()


def denial_text(denial: dict) -> str:
    """Canonical text representation of a DenialCode node for embedding."""
    return (
        f"Denial code {denial.get('code', '')} "
        f"{denial.get('description', '')} "
        f"{denial.get('resolution_notes') or ''}"
    ).strip()
