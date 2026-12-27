class RouterError(Exception):
    """Base exception for all router-related errors."""


class RouterConnectionError(RouterError):
    """Raised when a router provider cannot be reached."""


class RouterServiceError(RouterError):
    """Raised when a router provider returns an HTTP error."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(
            f"Router provider returned HTTP {status_code}."
        )


class RouterResponseError(RouterError):
    """Raised when a router provider returns an invalid response."""