from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


class ApiResponse:
    @staticmethod
    def success(message: str, data: Any = None, status_code: int = 200) -> JSONResponse:
        body = {"success": True, "message": message, "data": jsonable_encoder(data)}

        return JSONResponse(status_code=status_code, content=body)

    @staticmethod
    def created(message: str, data: Any = None) -> JSONResponse:
        return ApiResponse.success(message, data, status_code=201)

    @staticmethod
    def error(status_code: int, message: str, errors: list | None = None) -> JSONResponse:
        body = {"success": False, "message": message, "errors": errors or []}

        return JSONResponse(status_code=status_code, content=body)
