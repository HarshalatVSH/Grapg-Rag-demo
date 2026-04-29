"""Neo4j range, full-text, and vector indexes."""

from neo4j import AsyncDriver

INDEXES = [
    "CREATE INDEX claim_status IF NOT EXISTS FOR (c:Claim) ON (c.status)",
    "CREATE INDEX claim_submission_date IF NOT EXISTS FOR (c:Claim) ON (c.submission_date)",
    "CREATE INDEX denial_code_type IF NOT EXISTS FOR (d:DenialCode) ON (d.code_type)",
]

# Vector indexes require Neo4j 5.11+
# dimensions=1536 matches text-embedding-3-small
VECTOR_INDEXES = [
    """
    CREATE VECTOR INDEX claim_embeddings IF NOT EXISTS
    FOR (c:Claim) ON (c.embedding)
    OPTIONS {indexConfig: {
        `vector.dimensions`: 1536,
        `vector.similarity_function`: 'cosine'
    }}
    """,
    """
    CREATE VECTOR INDEX denial_embeddings IF NOT EXISTS
    FOR (d:DenialCode) ON (d.embedding)
    OPTIONS {indexConfig: {
        `vector.dimensions`: 1536,
        `vector.similarity_function`: 'cosine'
    }}
    """,
]


async def apply_indexes(driver: AsyncDriver, database: str) -> None:
    async with driver.session(database=database) as session:
        for cypher in INDEXES:
            await session.run(cypher)
        for cypher in VECTOR_INDEXES:
            try:
                await session.run(cypher)
            except Exception:
                # Neo4j < 5.11 doesn't support vector indexes — skip silently
                pass
