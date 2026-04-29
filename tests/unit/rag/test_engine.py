"""Unit tests for the RAG engine."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.rag.engine import RAGEngine


@pytest.mark.asyncio
async def test_query_calls_retriever_and_llm():
    driver = AsyncMock()
    engine = RAGEngine(driver, "billing")

    engine.retriever.retrieve = AsyncMock(return_value=[{"claim_id": "C001"}])
    engine.llm.generate = AsyncMock(return_value="Resubmit with corrected modifier.")

    answer = await engine.query("Why was claim C001 denied?")
    assert answer == "Resubmit with corrected modifier."
    engine.retriever.retrieve.assert_awaited_once()
    engine.llm.generate.assert_awaited_once()
