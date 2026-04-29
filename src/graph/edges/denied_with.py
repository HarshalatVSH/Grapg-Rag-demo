"""CLAIM -[DENIED_WITH]-> DenialCode edge."""

from neo4j import AsyncDriver
from src.core.models.denial import Denial


async def create(driver: AsyncDriver, database: str, denial: Denial) -> None:
    async with driver.session(database=database) as session:
        await session.run(
            """
            MATCH (c:Claim {claim_id: $claim_id})
            MATCH (d:DenialCode {code: $denial_code})
            MERGE (c)-[r:DENIED_WITH]->(d)
            SET r.denial_date = $denial_date
            """,
            claim_id=denial.claim_id,
            denial_code=denial.denial_code,
            denial_date=denial.denial_date,
        )
