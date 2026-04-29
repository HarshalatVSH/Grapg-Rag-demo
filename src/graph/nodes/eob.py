"""CRUD operations for EOB nodes."""

from neo4j import AsyncDriver
from src.core.models.eob import EOB


async def upsert(driver: AsyncDriver, database: str, eob: EOB) -> None:
    async with driver.session(database=database) as session:
        await session.run(
            """
            MERGE (e:EOB {eob_id: $eob_id})
            SET e += {
                claim_id: $claim_id,
                payer_id: $payer_id,
                adjudication_date: $adjudication_date,
                allowed_amount: $allowed_amount,
                paid_amount: $paid_amount,
                patient_responsibility: $patient_responsibility
            }
            WITH e
            MATCH (c:Claim {claim_id: $claim_id})
            MERGE (c)-[:HAS_EOB]->(e)
            """,
            **eob.model_dump(exclude={"raw_text", "denial_codes"}),
        )
