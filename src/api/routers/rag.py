"""RAG query endpoints — natural language over the claims graph."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from neo4j import AsyncDriver
from src.api.dependencies import get_neo4j, get_database
from src.rag.engine import RAGEngine

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


@router.post("/query")
async def rag_query(
    body: QueryRequest,
    driver: AsyncDriver = Depends(get_neo4j),
    database: str = Depends(get_database),
) -> dict:
    engine = RAGEngine(driver, database)
    answer = await engine.query(body.question)
    return {"answer": answer}
