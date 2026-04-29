"""Custom exception hierarchy for the application."""


class AppError(Exception):
    """Base error for all application exceptions."""


class GraphError(AppError):
    """Raised when a Neo4j graph operation fails."""


class IngestionError(AppError):
    """Raised when parsing or loading data fails."""


class EDIParseError(IngestionError):
    """Raised on malformed 835 EDI input."""


class EOBParseError(IngestionError):
    """Raised on malformed EOB PDF input."""


class RAGError(AppError):
    """Raised when retrieval or LLM generation fails."""


class PMSClientError(AppError):
    """Raised when PMS API communication fails."""
