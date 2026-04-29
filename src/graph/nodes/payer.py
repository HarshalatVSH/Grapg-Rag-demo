"""CRUD operations for Payer nodes."""

from neo4j import AsyncDriver
from src.core.models.payer import Payer


async def upsert(driver: AsyncDriver, database: str, payer: Payer) -> None:
    async with driver.session(database=database) as session:
        await session.run(
            "MERGE (p:Payer {payer_id: $payer_id}) SET p += {name: $name}",
            **payer.model_dump(),
        )


async def upsert_stub(driver: AsyncDriver, database: str, payer_id: str) -> None:
    """Create a minimal Payer node if it doesn't exist yet."""
    async with driver.session(database=database) as session:
        await session.run(
            "MERGE (p:Payer {payer_id: $payer_id})", payer_id=payer_id
        )
