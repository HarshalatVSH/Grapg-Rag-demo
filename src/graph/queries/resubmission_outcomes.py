"""Resubmission success rate and turnaround queries."""

from neo4j import AsyncDriver


async def success_rate_by_payer(driver: AsyncDriver, database: str) -> list[dict]:
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            MATCH (c:Claim)-[:RESUBMITTED_AS]->(r:Resubmission)
            RETURN c.payer_id AS payer_id,
                   count(*) AS total_resubmissions,
                   sum(CASE WHEN r.outcome = 'paid' THEN 1 ELSE 0 END) AS paid_count
            ORDER BY paid_count DESC
            """
        )
        return [record.data() async for record in result]
