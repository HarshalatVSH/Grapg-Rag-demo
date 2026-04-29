"""Claim CRUD and lifecycle endpoints."""

import uuid
from datetime import date
from fastapi import APIRouter, Depends, Query
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.api.schemas.claim import ClaimCreate, ClaimResponse, ClaimListResponse
from src.core.models.claim import Claim
from src.core.constants import ClaimStatus
from src.graph.nodes import claim as claim_node
from src.graph.queries import claim_lifecycle
from src.graph import graph_builder

router = APIRouter()


@router.get("", response_model=ClaimListResponse)
async def list_claims(
    status: str | None = Query(default=None),
    payer_id: str | None = Query(default=None),
    procedure_code: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> ClaimListResponse:
    async with driver.session(database=database) as session:
        count_result = await session.run(
            """
            MATCH (c:Claim)
            WHERE ($status IS NULL OR c.status = $status)
              AND ($payer_id IS NULL OR c.payer_id = $payer_id)
              AND ($procedure_code IS NULL OR $procedure_code IN c.procedure_codes)
              AND ($date_from IS NULL OR c.submission_date >= $date_from)
              AND ($date_to IS NULL OR c.submission_date <= $date_to)
            RETURN count(c) AS total
            """,
            status=status,
            payer_id=payer_id,
            procedure_code=procedure_code,
            date_from=date_from,
            date_to=date_to,
        )
        total_record = await count_result.single()
        total = total_record["total"] if total_record else 0

        result = await session.run(
            """
            MATCH (c:Claim)
            WHERE ($status IS NULL OR c.status = $status)
              AND ($payer_id IS NULL OR c.payer_id = $payer_id)
              AND ($procedure_code IS NULL OR $procedure_code IN c.procedure_codes)
              AND ($date_from IS NULL OR c.submission_date >= $date_from)
              AND ($date_to IS NULL OR c.submission_date <= $date_to)
            OPTIONAL MATCH (c)-[:DENIED_WITH]->(d:DenialCode)
            OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
            RETURN c, p.name AS payer_name, collect(DISTINCT d.code) AS denial_codes
            ORDER BY c.submission_date DESC
            SKIP $offset LIMIT $limit
            """,
            status=status,
            payer_id=payer_id,
            procedure_code=procedure_code,
            date_from=date_from,
            date_to=date_to,
            offset=offset,
            limit=limit,
        )
        records = [r async for r in result]

    claims = []
    for record in records:
        node = dict(record["c"])
        claims.append(ClaimResponse(
            claim_id=node["claim_id"],
            procedure_codes=node.get("procedure_codes", []),
            billed_amount=node.get("billed_amount", 0),
            submission_date=str(node.get("submission_date", "")),
            status=node.get("status", ""),
            payer_id=node.get("payer_id", ""),
            payer_name=record.get("payer_name"),
            denial_codes=[c for c in (record.get("denial_codes") or []) if c],
        ))

    return ClaimListResponse(claims=claims, total=total)


@router.post("", response_model=ClaimResponse, status_code=201)
async def create_claim(
    body: ClaimCreate,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> ClaimResponse:
    claim_id = body.claim_id or f"C{uuid.uuid4().hex[:6].upper()}"
    claim = Claim(
        claim_id=claim_id,
        procedure_codes=body.procedure_codes,
        billed_amount=body.billed_amount,
        submission_date=body.submission_date,
        status=ClaimStatus.SUBMITTED,
        payer_id=body.payer_id,
        patient_id=body.patient_id,
        provider_id=body.provider_id,
    )
    await graph_builder.ingest_claim(driver, database, claim)
    return ClaimResponse(
        claim_id=claim.claim_id,
        procedure_codes=claim.procedure_codes,
        billed_amount=claim.billed_amount,
        submission_date=str(claim.submission_date),
        status=claim.status,
        payer_id=claim.payer_id,
        patient_id=claim.patient_id,
        provider_id=claim.provider_id,
    )


@router.get("/{claim_id}", response_model=dict)
async def get_claim(
    claim_id: str,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> dict:
    async with driver.session(database=database) as session:
        result = await session.run(
            """
            MATCH (c:Claim {claim_id: $claim_id})
            OPTIONAL MATCH (c)-[dw:DENIED_WITH]->(d:DenialCode)
            OPTIONAL MATCH (d)-[rb:RESOLVED_BY]->(py:Payer)
            OPTIONAL MATCH (c)-[:RESUBMITTED_AS]->(r:Resubmission)
            OPTIONAL MATCH (c)-[:HAS_EOB]->(e:EOB)
            OPTIONAL MATCH (p:Payer {payer_id: c.payer_id})
            RETURN c,
                   p.name AS payer_name,
                   collect(DISTINCT {
                       code: d.code,
                       description: d.description,
                       denial_date: dw.denial_date
                   }) AS denials,
                   collect(DISTINCT {
                       action: rb.action,
                       payer: py.name,
                       success_rate: rb.success_rate
                   }) AS resolutions,
                   collect(DISTINCT {
                       resubmission_id: r.resubmission_id,
                       outcome: r.outcome,
                       turnaround_days: r.turnaround_days,
                       changes_made: r.changes_made,
                       submission_date: r.submission_date
                   }) AS resubmissions,
                   collect(DISTINCT {
                       eob_id: e.eob_id,
                       paid_amount: e.paid_amount,
                       allowed_amount: e.allowed_amount,
                       patient_responsibility: e.patient_responsibility,
                       adjudication_date: e.adjudication_date
                   }) AS eobs
            """,
            claim_id=claim_id,
        )
        record = await result.single()

    if not record:
        return {}

    node = dict(record["c"])
    denials = [d for d in (record.get("denials") or []) if d.get("code")]
    resolutions = [r for r in (record.get("resolutions") or []) if r.get("action")]
    resubmissions = [r for r in (record.get("resubmissions") or []) if r.get("resubmission_id")]
    eobs = [e for e in (record.get("eobs") or []) if e.get("eob_id")]

    return {
        **node,
        "payer_name": record.get("payer_name"),
        "submission_date": str(node.get("submission_date", "")),
        "denials": denials,
        "resolutions": resolutions,
        "resubmissions": resubmissions,
        "eobs": eobs,
    }


@router.get("/{claim_id}/lifecycle")
async def get_claim_lifecycle(
    claim_id: str,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> list:
    return await claim_lifecycle.get_lifecycle(driver, database, claim_id)
