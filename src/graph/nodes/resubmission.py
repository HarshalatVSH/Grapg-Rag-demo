"""CRUD operations for Resubmission nodes."""

from neo4j import AsyncDriver
from src.core.models.resubmission import Resubmission


async def upsert(driver: AsyncDriver, database: str, resubmission: Resubmission) -> None:
    async with driver.session(database=database) as session:
        await session.run(
            """
            MERGE (r:Resubmission {resubmission_id: $resubmission_id})
            SET r += {
                original_claim_id: $original_claim_id,
                corrected_claim_id: $corrected_claim_id,
                submission_date: $submission_date,
                outcome: $outcome,
                turnaround_days: $turnaround_days,
                changes_made: $changes_made
            }
            """,
            resubmission_id=resubmission.resubmission_id,
            original_claim_id=resubmission.original_claim_id,
            corrected_claim_id=resubmission.corrected_claim_id,
            submission_date=resubmission.submission_date,
            outcome=resubmission.outcome,
            turnaround_days=resubmission.turnaround_days,
            changes_made=resubmission.changes_made,
        )
