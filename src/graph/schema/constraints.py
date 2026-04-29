"""Neo4j uniqueness and existence constraints."""

from neo4j import AsyncDriver

CONSTRAINTS = [
    "CREATE CONSTRAINT claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.claim_id IS UNIQUE",
    "CREATE CONSTRAINT payer_id IF NOT EXISTS FOR (p:Payer) REQUIRE p.payer_id IS UNIQUE",
    "CREATE CONSTRAINT denial_code IF NOT EXISTS FOR (d:DenialCode) REQUIRE d.code IS UNIQUE",
    "CREATE CONSTRAINT eob_id IF NOT EXISTS FOR (e:EOB) REQUIRE e.eob_id IS UNIQUE",
    "CREATE CONSTRAINT resubmission_id IF NOT EXISTS FOR (r:Resubmission) REQUIRE r.resubmission_id IS UNIQUE",
]


async def apply_constraints(driver: AsyncDriver, database: str) -> None:
    async with driver.session(database=database) as session:
        for cypher in CONSTRAINTS:
            await session.run(cypher)
