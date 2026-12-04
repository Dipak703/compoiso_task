class ApiError(Exception):
    def __init__(self, status_code: int, message: str, errors: list | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.errors = errors or []

    @classmethod
    def bad_request(cls, message: str, errors: list | None = None) -> "ApiError":
        return cls(400, message, errors)

    @classmethod
    def not_found(cls, message: str = "Not found") -> "ApiError":
        return cls(404, message)

    @classmethod
    def unprocessable(cls, message: str, errors: list | None = None) -> "ApiError":
        return cls(422, message, errors)

    @classmethod
    def too_many_requests(cls, message: str) -> "ApiError":
        return cls(429, message)

    @classmethod
    def service_unavailable(cls, message: str) -> "ApiError":
        return cls(503, message)

    @classmethod
    def internal(cls, message: str = "Something went wrong") -> "ApiError":
        return cls(500, message)
