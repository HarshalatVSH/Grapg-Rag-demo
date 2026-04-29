"""Integration test: 835 EDI file → parsed EOBs → graph nodes."""

import pytest


@pytest.mark.skip(reason="requires live Neo4j and sample 835 fixture")
async def test_ingest_sample_835():
    # TODO: parse tests/fixtures/sample_835.edi and assert nodes exist in Neo4j
    pass
