"""Application errors and stable HTTP error payloads."""


class NotFoundError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message


class ConflictError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message


class DatabaseUnavailableError(Exception):
    """Raised when PostgreSQL cannot serve a required operation."""

    def __init__(self, message: str = "Database is temporarily unavailable.") -> None:
        self.message = message
