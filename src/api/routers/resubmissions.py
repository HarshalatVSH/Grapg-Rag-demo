"""Resubmission recommendation and outcome endpoints."""

from fastapi import APIRouter, Depends
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.graph.queries import resubmission_outcomes

router = APIRouter()


@router.get("/outcomes")
async def resubmission_success_rates(
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> list:
    return await resubmission_outcomes.success_rate_by_payer(driver, database)
