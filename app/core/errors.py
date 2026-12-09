"""Application errors and stable HTTP error payloads."""


class NotFoundError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message


class ConflictError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
