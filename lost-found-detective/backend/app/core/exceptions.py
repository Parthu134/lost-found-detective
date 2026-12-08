class AppError(Exception):
    """Base domain/infrastructure error mapped to HTTP responses at the API layer."""

    status_code: int = 500

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class PayloadTooLargeError(AppError):
    status_code = 413


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class ConfigurationError(AppError):
    status_code = 500


class StorageError(AppError):
    status_code = 502


class DatabaseError(AppError):
    status_code = 502
