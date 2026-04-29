"""HIPAA-oriented audit log — every API action is written to Neo4j AuditLog nodes."""

from datetime import datetime, timezone
from neo4j import AsyncDriver


async def log_action(
    driver: AsyncDriver,
    database: str,
    *,
    user_id: str,
    user_email: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    ip_address: str | None = None,
    outcome: str = "success",
) -> None:
    async with driver.session(database=database) as session:
        await session.run(
            """
            CREATE (a:AuditLog {
                timestamp:    $ts,
                user_id:      $user_id,
                user_email:   $user_email,
                action:       $action,
                resource_type: $resource_type,
                resource_id:  $resource_id,
                ip_address:   $ip_address,
                outcome:      $outcome
            })
            """,
            ts=datetime.now(timezone.utc).isoformat(),
            user_id=user_id,
            user_email=user_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id or "",
            ip_address=ip_address or "",
            outcome=outcome,
        )
