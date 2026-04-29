"""Main RAG engine: retrieve relevant graph context then generate with Claude."""

from neo4j import AsyncDriver
from src.rag.retriever.graph_retriever import GraphRetriever
from src.rag.retriever.context_builder import build_context
from src.rag.llm.anthropic_client import AnthropicClient


class RAGEngine:
    def __init__(self, driver: AsyncDriver, database: str) -> None:
        self.retriever = GraphRetriever(driver, database)
        self.llm = AnthropicClient()

    async def query(self, question: str) -> str:
        """Retrieve graph context and generate a grounded answer."""
        subgraph = await self.retriever.retrieve(question)
        context = build_context(subgraph)
        return await self.llm.generate(question=question, context=context)
