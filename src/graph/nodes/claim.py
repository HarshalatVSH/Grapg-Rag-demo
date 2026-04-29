"""CRUD operations for Claim nodes."""

from neo4j import AsyncDriver
from src.core.models.claim import Claim


async def upsert(driver: AsyncDriver, database: str, claim: Claim, embedding: list[float] | None = None) -> None:
    cypher = """
    MERGE (c:Claim {claim_id: $claim_id})
    SET c += {
        procedure_codes: $procedure_codes,
        billed_amount: $billed_amount,
        submission_date: $submission_date,
        status: $status,
        payer_id: $payer_id
    }
    """
    params = claim.model_dump()
    params["submission_date"] = str(params["submission_date"])

    if embedding is not None:
        cypher += "\nSET c.embedding = $embedding"
        params["embedding"] = embedding

    async with driver.session(database=database) as session:
        await session.run(cypher, **params)


async def get_by_id(driver: AsyncDriver, database: str, claim_id: str) -> dict | None:
    async with driver.session(database=database) as session:
        result = await session.run(
            "MATCH (c:Claim {claim_id: $claim_id}) RETURN c", claim_id=claim_id
        )
        record = await result.single()
        return dict(record["c"]) if record else None


async def vector_search(
    driver: AsyncDriver,
    database: str,
    query_embedding: list[float],
    top_k: int = 5,
) -> list[dict]:
    """Find the top-K most similar Claim nodes by cosine similarity."""
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            CALL db.index.vector.queryNodes('claim_embeddings', $top_k, $embedding)
            YIELD node AS c, score
            OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
            OPTIONAL MATCH (c)-[:DENIED_WITH]->(d:DenialCode)
            RETURN c.claim_id       AS claim_id,
                   c.procedure_codes AS procedure_codes,
                   c.billed_amount   AS billed_amount,
                   c.submission_date AS submission_date,
                   c.status          AS status,
                   p.name            AS payer_name,
                   collect(DISTINCT d.code) AS denial_codes,
                   score
            ORDER BY score DESC
            """,
            embedding=query_embedding,
            top_k=top_k,
        )
        return [r.data() async for r in result]
