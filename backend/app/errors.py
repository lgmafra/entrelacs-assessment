class ServiceError(Exception):
    """A request that the domain rejects, mapped to an HTTP response by the app."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)
