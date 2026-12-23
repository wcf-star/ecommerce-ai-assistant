from fastapi import Request
from fastapi.responses import JSONResponse


async def business_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "服务器内部错误", "detail": str(exc)},
    )
