from __future__ import annotations

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Базовое исключение домена. Делаем так, чтобы ошибки были предсказуемыми."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        http_status: int = status.HTTP_400_BAD_REQUEST,
        details=None,
    ):
        super().__init__(status_code=http_status, detail={"code": code, "message": message, "details": details})


class NotFound(AppException):
    def __init__(self, message: str = "Не найдено", details=None):
        super().__init__(code="NOT_FOUND", message=message, http_status=404, details=details)


class Forbidden(AppException):
    def __init__(self, message: str = "Недостаточно прав", details=None):
        super().__init__(code="FORBIDDEN", message=message, http_status=403, details=details)


class Unauthorized(AppException):
    def __init__(self, message: str = "Не авторизован", details=None):
        super().__init__(code="UNAUTHORIZED", message=message, http_status=401, details=details)


class Conflict(AppException):
    def __init__(self, message: str = "Конфликт данных", details=None):
        super().__init__(code="CONFLICT", message=message, http_status=409, details=details)
