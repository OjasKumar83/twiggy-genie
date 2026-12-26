class DomainError(Exception):
    """A rule said no. `code` is stable for clients; `message` is safe to show to users and models."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
