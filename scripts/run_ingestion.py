"""CLI entrypoint for the ingestion pipeline."""

import asyncio
import argparse
from pathlib import Path
from src.core.config import settings
from src.graph.connection import get_driver, close_driver
from src.ingestion.pipeline import run


async def ingest_file(path: Path) -> None:
    driver = await get_driver()
    await run(driver, path)
    await close_driver()


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest an 835 EDI or EOB file into the graph.")
    parser.add_argument("--file", type=Path, help="Path to a single file to ingest")
    parser.add_argument("--watch", type=Path, help="Directory to watch for new files")
    args = parser.parse_args()

    if args.file:
        asyncio.run(ingest_file(args.file))
    elif args.watch:
        # TODO: implement inotify/polling watch loop
        raise NotImplementedError("--watch mode not yet implemented")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
