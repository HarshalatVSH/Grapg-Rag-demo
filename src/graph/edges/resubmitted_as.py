"""Claim -[RESUBMITTED_AS]-> Resubmission edge."""

from neo4j import AsyncDriver
from src.core.models.resubmission import Resubmission


async def create(driver: AsyncDriver, database: str, resubmission: Resubmission) -> None:
    async with driver.session(database=database) as session:
        await session.run(
            """
            MATCH (c:Claim {claim_id: $original_claim_id})
            MATCH (r:Resubmission {resubmission_id: $resubmission_id})
            MERGE (c)-[:RESUBMITTED_AS]->(r)
            """,
            original_claim_id=resubmission.original_claim_id,
            resubmission_id=resubmission.resubmission_id,
        )
