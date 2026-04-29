"""Orchestrates writing parsed domain models into the graph as nodes and edges."""

from neo4j import AsyncDriver
from src.core.models.claim import Claim
from src.core.models.denial import Denial, DenialCode
from src.core.models.eob import EOB
from src.core.models.resubmission import Resubmission
from src.graph import nodes, edges
from src.rag.llm.embedder import embed_text, claim_text, denial_text


async def ingest_claim(driver: AsyncDriver, database: str, claim: Claim) -> None:
    """Write a Claim node (with embedding) and link it to its Payer."""
    text = claim_text(claim.model_dump())
    embedding = await embed_text(text)
    await nodes.claim.upsert(driver, database, claim, embedding=embedding)
    await nodes.payer.upsert_stub(driver, database, claim.payer_id)


async def ingest_denial(driver: AsyncDriver, database: str, denial: Denial) -> None:
    """Write a DenialCode node and CLAIM->DENIED_WITH->CODE edge."""
    await nodes.denial_code.upsert_stub(driver, database, denial.denial_code)
    await edges.denied_with.create(driver, database, denial)


async def ingest_denial_code(driver: AsyncDriver, database: str, dc: DenialCode) -> None:
    """Write a fully described DenialCode node with embedding."""
    text = denial_text(dc.model_dump())
    embedding = await embed_text(text)
    await nodes.denial_code.upsert(driver, database, dc, embedding=embedding)


async def ingest_eob(driver: AsyncDriver, database: str, eob: EOB) -> None:
    """Write an EOB node linked to its Claim."""
    await nodes.eob.upsert(driver, database, eob)


async def ingest_resubmission(
    driver: AsyncDriver, database: str, resubmission: Resubmission
) -> None:
    """Write a Resubmission node and CLAIM->RESUBMITTED_AS chain."""
    await nodes.resubmission.upsert(driver, database, resubmission)
    await edges.resubmitted_as.create(driver, database, resubmission)
