"""EOB upload and retrieval endpoints."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.api.middleware.auth import get_current_user, CurrentUser
from src.core.audit import log_action
from src.graph import graph_builder
from src.ingestion.edi.parser_835 import parse_835_text
from src.core.exceptions import EDIParseError

router = APIRouter()


@router.post("/upload")
async def upload_eob(
    file: UploadFile = File(...),
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    content = await file.read()

    # Detect format: EDI text vs PDF
    if file.filename and file.filename.lower().endswith(".pdf"):
        return {"filename": file.filename, "status": "pdf_not_yet_supported", "ingested": 0}

    try:
        raw_text = content.decode("utf-8", errors="replace")
        eobs = parse_835_text(raw_text)
    except EDIParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    for eob in eobs:
        await graph_builder.ingest_eob(driver, database, eob)

    await log_action(
        driver, database,
        user_id=user.user_id,
        user_email=user.email,
        action="upload_eob",
        resource_type="EOB",
        resource_id=file.filename,
        outcome=f"ingested {len(eobs)} claims",
    )

    return {"filename": file.filename, "status": "ingested", "ingested": len(eobs)}
