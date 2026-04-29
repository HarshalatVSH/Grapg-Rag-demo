"""Apply graph schema constraints and indexes to Neo4j."""

import asyncio
from src.core.config import settings
from src.graph.connection import get_driver, close_driver
from src.graph.schema.constraints import apply_constraints
from src.graph.schema.indexes import apply_indexes


async def main() -> None:
    driver = await get_driver()
    db = settings.neo4j_database
    await apply_constraints(driver, db)
    await apply_indexes(driver, db)
    print("Schema migration complete.")
    await close_driver()


if __name__ == "__main__":
    asyncio.run(main())
