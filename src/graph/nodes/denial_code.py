"""CRUD operations for DenialCode nodes (CARC/RARC)."""

from neo4j import AsyncDriver
from src.core.models.denial import DenialCode


async def upsert(driver: AsyncDriver, database: str, denial_code: DenialCode, embedding: list[float] | None = None) -> None:
    params = denial_code.model_dump()
    cypher = """
    MERGE (d:DenialCode {code: $code})
    SET d += {code_type: $code_type, description: $description}
    """
    if embedding is not None:
        cypher += "\nSET d.embedding = $embedding"
        params["embedding"] = embedding

    async with driver.session(database=database) as session:
        await session.run(cypher, **params)


async def upsert_stub(driver: AsyncDriver, database: str, code: str) -> None:
    async with driver.session(database=database) as session:
        await session.run("MERGE (d:DenialCode {code: $code})", code=code)


async def vector_search(
    driver: AsyncDriver,
    database: str,
    query_embedding: list[float],
    top_k: int = 3,
) -> list[dict]:
    """Find the top-K most similar DenialCode nodes by cosine similarity."""
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            CALL db.index.vector.queryNodes('denial_embeddings', $top_k, $embedding)
            YIELD node AS d, score
            OPTIONAL MATCH (c:Claim)-[:DENIED_WITH]->(d)
            OPTIONAL MATCH (d)-[rb:RESOLVED_BY]->(p:Payer)
            RETURN d.code           AS code,
                   d.description    AS description,
                   count(DISTINCT c) AS affected_claims,
                   collect(DISTINCT {payer: p.name, action: rb.action, success_rate: rb.success_rate}) AS resolution_paths,
                   score
            ORDER BY score DESC
            """,
            embedding=query_embedding,
            top_k=top_k,
        )
        return [r.data() async for r in result]
