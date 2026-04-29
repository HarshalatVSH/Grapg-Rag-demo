"""Dashboard KPI statistics endpoint."""

from fastapi import APIRouter, Depends
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database

router = APIRouter()


@router.get("")
async def get_stats(
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> dict:
    async with driver.session(database=database) as session:
        # Status breakdown
        status_result = await session.run(
            "MATCH (c:Claim) RETURN c.status AS status, count(*) AS cnt",
            database_=database,
        )
        status_breakdown: dict = {}
        total_claims = 0
        async for record in status_result:
            status_breakdown[record["status"]] = record["cnt"]
            total_claims += record["cnt"]

        denied_count = status_breakdown.get("denied", 0)
        denial_rate = round(denied_count / total_claims, 4) if total_claims else 0.0

        # Financial totals
        fin_result = await session.run(
            """
            MATCH (c:Claim)
            OPTIONAL MATCH (c)-[:HAS_EOB]->(e:EOB)
            RETURN sum(c.billed_amount) AS total_billed,
                   sum(e.paid_amount) AS total_paid
            """,
            database_=database,
        )
        fin = await fin_result.single()
        total_billed = float(fin["total_billed"] or 0) if fin else 0.0
        total_paid = float(fin["total_paid"] or 0) if fin else 0.0

        # Top denial codes
        denial_result = await session.run(
            """
            MATCH (c:Claim)-[:DENIED_WITH]->(d:DenialCode)
            RETURN d.code AS code, d.description AS description,
                   count(c) AS occurrences
            ORDER BY occurrences DESC LIMIT 5
            """,
            database_=database,
        )
        top_denial_codes = [r.data() async for r in denial_result]

        # Resubmission success rate
        resub_result = await session.run(
            """
            MATCH (c:Claim)-[:RESUBMITTED_AS]->(r:Resubmission)
            RETURN count(r) AS total,
                   sum(CASE WHEN r.outcome = 'paid' THEN 1 ELSE 0 END) AS successful
            """,
            database_=database,
        )
        resub = await resub_result.single()
        resub_total = resub["total"] if resub else 0
        resub_success = resub["successful"] if resub else 0
        resub_rate = round(resub_success / resub_total, 4) if resub_total else 0.0

        # Avg days to pay by payer
        payer_result = await session.run(
            """
            MATCH (p:Payer)
            WHERE p.average_days_to_pay IS NOT NULL
            RETURN p.name AS payer_name, p.average_days_to_pay AS avg_days
            ORDER BY avg_days ASC
            """,
            database_=database,
        )
        avg_days_by_payer = [r.data() async for r in payer_result]

        # At-risk claims (submitted, matching procedure codes that historically get denied)
        at_risk_result = await session.run(
            """
            MATCH (c:Claim)
            WHERE c.status = 'submitted'
            WITH c
            MATCH (hist:Claim)-[:DENIED_WITH]->(d:DenialCode)
            WHERE any(code IN c.procedure_codes WHERE code IN hist.procedure_codes)
              AND hist.claim_id <> c.claim_id
            RETURN count(DISTINCT c) AS at_risk_count
            """,
            database_=database,
        )
        at_risk_record = await at_risk_result.single()
        at_risk_count = at_risk_record["at_risk_count"] if at_risk_record else 0

    return {
        "total_claims": total_claims,
        "status_breakdown": status_breakdown,
        "total_billed": total_billed,
        "total_paid": total_paid,
        "denial_rate": denial_rate,
        "denied_count": denied_count,
        "top_denial_codes": top_denial_codes,
        "resubmission_success_rate": resub_rate,
        "resubmission_total": resub_total,
        "avg_days_to_pay_by_payer": avg_days_by_payer,
        "at_risk_count": at_risk_count,
    }
