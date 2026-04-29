"""Unit tests for the 835 EDI parser."""

import pytest
from pathlib import Path
from src.ingestion.edi.parser_835 import parse_835_file
from src.core.exceptions import EDIParseError


@pytest.mark.skip(reason="parser_835 not yet implemented")
def test_parse_valid_835():
    fixture = Path("tests/fixtures/sample_835.edi")
    eobs = parse_835_file(fixture)
    assert len(eobs) > 0
    assert eobs[0].claim_id


@pytest.mark.skip(reason="parser_835 not yet implemented")
def test_parse_missing_clp_raises():
    with pytest.raises(EDIParseError):
        parse_835_file(Path("tests/fixtures/sample_835.edi"))
