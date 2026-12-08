from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    admin_router,
    auth_router,
    health_router,
    investigator_router,
    items_router,
    matches_router,
    recovery_router,
    student_router,
    verification_router,
)
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=settings.app_version)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        logger.warning("Handled domain/infra error (%s): %s", exc.status_code, exc.message)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    app.include_router(auth_router)
    app.include_router(student_router)
    app.include_router(admin_router)
    app.include_router(health_router)
    app.include_router(items_router)
    app.include_router(matches_router)
    app.include_router(investigator_router)
    app.include_router(verification_router)
    app.include_router(recovery_router)
    return app


app = create_app()
