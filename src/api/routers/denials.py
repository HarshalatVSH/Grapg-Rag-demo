"""Denial lookup and pattern query endpoints."""

from fastapi import APIRouter, Depends, Query
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.graph.queries import denial_patterns

router = APIRouter()


@router.get("/patterns")
async def denial_pattern_summary(
    payer_id: str | None = Query(default=None),
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> list:
    return await denial_patterns.denial_counts_by_code(driver, database, payer_id)


@router.get("/at-risk")
async def at_risk_claims(
    procedure_code: str = Query(...),
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> list:
    return await denial_patterns.at_risk_claims(driver, database, procedure_code)
