"""RAG query endpoints — natural language over the claims graph."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.rag.engine import RAGEngine
from src.rag import guardrails

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


@router.post("/query")
async def rag_query(
    body: QueryRequest,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> dict:
    allowed, refusal = await guardrails.check(body.question)
    if not allowed:
        return {"answer": refusal, "blocked": True}

    engine = RAGEngine(driver, database)
    answer = await engine.query(body.question)
    return {"answer": answer, "blocked": False}
