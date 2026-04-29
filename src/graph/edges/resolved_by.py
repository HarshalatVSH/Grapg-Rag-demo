"""DenialCode -[RESOLVED_BY]-> resolution path edge."""

from neo4j import AsyncDriver


async def create(
    driver: AsyncDriver,
    database: str,
    denial_code: str,
    resolution_action: str,
    payer_id: str,
    success_rate: float | None = None,
) -> None:
    """Record a successful resolution path for a denial code with a specific payer."""
    async with driver.session(database=database) as session:
        await session.run(
            """
            MATCH (d:DenialCode {code: $denial_code})
            MATCH (p:Payer {payer_id: $payer_id})
            MERGE (d)-[r:RESOLVED_BY {action: $resolution_action}]->(p)
            SET r.success_rate = $success_rate
            """,
            denial_code=denial_code,
            payer_id=payer_id,
            resolution_action=resolution_action,
            success_rate=success_rate,
        )
