"""Serializes graph subgraph data into LLM-readable plain text context."""


def build_context(subgraph: list[dict]) -> str:
    """Convert graph records into a structured text block for the LLM prompt."""
    if not subgraph:
        return "No relevant claims data found in the graph."
    lines = []
    for record in subgraph:
        lines.append(str(record))
    return "\n".join(lines)
