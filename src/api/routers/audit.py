"""HIPAA audit log query endpoint — admin only."""

from fastapi import APIRouter, Depends, Query
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.api.middleware.auth import require_role, CurrentUser

router = APIRouter()


@router.get("")
async def get_audit_log(
    user_id: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0),
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
    _user: CurrentUser = Depends(require_role("admin")),
) -> list[dict]:
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            MATCH (a:AuditLog)
            WHERE ($user_id IS NULL OR a.user_id = $user_id)
              AND ($resource_type IS NULL OR a.resource_type = $resource_type)
              AND ($action IS NULL OR a.action = $action)
            RETURN a
            ORDER BY a.timestamp DESC
            SKIP $offset LIMIT $limit
            """,
            user_id=user_id,
            resource_type=resource_type,
            action=action,
            offset=offset,
            limit=limit,
        )
        records = [dict(r["a"]) async for r in result]
    return records
