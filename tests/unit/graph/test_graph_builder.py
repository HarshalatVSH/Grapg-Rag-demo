"""Unit tests for graph_builder orchestration."""

import pytest
from datetime import date
from unittest.mock import AsyncMock, patch
from src.graph import graph_builder
from src.core.models.claim import Claim
from src.core.constants import ClaimStatus


@pytest.mark.asyncio
async def test_ingest_claim_calls_upsert(mock_driver):
    driver, session = mock_driver
    claim = Claim(
        claim_id="C001",
        procedure_codes=["D4341"],
        billed_amount=250.0,
        submission_date=date.today(),
        status=ClaimStatus.SUBMITTED,
        payer_id="P001",
    )
    with (
        patch("src.graph.graph_builder.nodes.claim.upsert", new_callable=AsyncMock) as mock_claim,
        patch("src.graph.graph_builder.nodes.payer.upsert_stub", new_callable=AsyncMock),
    ):
        await graph_builder.ingest_claim(driver, "billing", claim)
        mock_claim.assert_awaited_once_with(driver, "billing", claim)
