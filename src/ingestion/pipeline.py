"""Orchestrates a full ingestion run: parse input → validate → write to graph."""

from pathlib import Path
from neo4j import AsyncDriver
from src.core.config import settings
from src.ingestion.edi.parser_835 import parse_835_file
from src.graph import graph_builder


async def run(driver: AsyncDriver, file_path: Path) -> None:
    """Ingest an 835 EDI file into the graph."""
    eobs = parse_835_file(file_path)
    for eob in eobs:
        await graph_builder.ingest_eob(driver, settings.neo4j_database, eob)
