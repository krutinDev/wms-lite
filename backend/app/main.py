from __future__ import annotations

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status

from app.api.router import api_router
from app.core.config import settings
from app.core.responses import err
from app.db.session import engine, SessionLocal
from app.db.base import Base
from app.models import User, Role
from app.core.security import hash_password
from app.repositories.user_repo import UserRepository


def create_app() -> FastAPI:
    app = FastAPI(title=settings.APP_NAME)

    origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()] if settings.CORS_ORIGINS else ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins if origins != ["*"] else ["*"],
        allow_credentials=True,
        allow_methods=["*"] ,
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        # Единый формат ошибок валидации
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=err(
                code="VALIDATION_ERROR",
                message="Ошибка валидации входящих данных",
                details=exc.errors(),
            ),
        )

    # HTTPException отдельным хендлером, чтобы упаковывать detail
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail and "message" in detail:
            return JSONResponse(
                status_code=exc.status_code,
                content=err(code=detail.get("code"), message=detail.get("message"), details=detail.get("details")),
            )
        return JSONResponse(status_code=exc.status_code, content=err(code="HTTP_ERROR", message=str(detail)))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content=err(code="INTERNAL_ERROR", message="Внутренняя ошибка сервера"),
        )
    
    @app.on_event("startup")
    def on_startup():
        if settings.AUTO_CREATE_DB:
            Base.metadata.create_all(bind=engine)

        # Создаём первого админа (если его ещё нет)
        db = SessionLocal()
        try:
            repo = UserRepository(db)
            admin = repo.get_by_email(settings.FIRST_ADMIN_EMAIL)
            if not admin:
                user = User(
                    email=settings.FIRST_ADMIN_EMAIL,
                    hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
                    full_name="Admin",
                    role=Role.ADMIN,
                    is_active=True,
                )
                repo.add(user)
                db.commit()
        finally:
            db.close()

    return app


app = create_app()
