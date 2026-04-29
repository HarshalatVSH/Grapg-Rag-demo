"""Integration tests for the claims API routes."""

import pytest


@pytest.mark.skip(reason="requires live Neo4j — run with make test-integration")
def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
