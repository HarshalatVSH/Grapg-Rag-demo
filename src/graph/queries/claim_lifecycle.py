"""Full claim lifecycle path traversal queries."""

from neo4j import AsyncDriver


async def get_lifecycle(driver: AsyncDriver, database: str, claim_id: str) -> list[dict]:
    """Return the full lifecycle chain for a claim including denials and resubmissions."""
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            MATCH path = (c:Claim {claim_id: $claim_id})
                -[:DENIED_WITH|RESUBMITTED_AS|HAS_EOB*0..10]->()
            RETURN path
            """,
            claim_id=claim_id,
        )
        return [record.data() async for record in result]
