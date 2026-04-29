"""Aggregate denial pattern queries."""

from neo4j import AsyncDriver


async def denial_counts_by_code(
    driver: AsyncDriver, database: str, payer_id: str | None = None
) -> list[dict]:
    """Count denials grouped by CARC/RARC code, optionally filtered by payer."""
    async with driver.session(database=database) as session:
        if payer_id:
            result = await session.run(
                """
                MATCH (c:Claim {payer_id: $payer_id})-[:DENIED_WITH]->(d:DenialCode)
                RETURN d.code AS code, d.description AS description, count(*) AS total
                ORDER BY total DESC
                """,
                payer_id=payer_id,
            )
        else:
            result = await session.run(
                """
                MATCH (c:Claim)-[:DENIED_WITH]->(d:DenialCode)
                RETURN d.code AS code, d.description AS description, count(*) AS total
                ORDER BY total DESC
                """
            )
        return [record.data() async for record in result]


async def at_risk_claims(driver: AsyncDriver, database: str, procedure_code: str) -> list[dict]:
    """Return claims with a procedure code that has a high historical denial rate."""
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            MATCH (c:Claim)
            WHERE $procedure_code IN c.procedure_codes AND c.status = 'submitted'
            WITH c
            MATCH (hist:Claim)-[:DENIED_WITH]->(d:DenialCode)
            WHERE $procedure_code IN hist.procedure_codes
            RETURN c.claim_id AS claim_id, collect(DISTINCT d.code) AS risk_codes
            """,
            procedure_code=procedure_code,
        )
        return [record.data() async for record in result]
