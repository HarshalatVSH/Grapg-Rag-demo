"""Shared FastAPI dependency injectors."""

from neo4j import AsyncDriver
from src.graph.connection import get_driver
from src.core.config import settings
from src.api.middleware.auth import get_current_user, CurrentUser  # noqa: F401 — re-exported


async def get_neo4j() -> AsyncDriver:
    return await get_driver()


def get_database() -> str:
    return settings.neo4j_database
