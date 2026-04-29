"""Health and readiness probe endpoints."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> dict:
    # TODO: add Neo4j connectivity check
    return {"status": "ready"}
