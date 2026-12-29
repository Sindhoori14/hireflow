"""FastAPI application factory for HireFlow."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import RequestIDMiddleware, configure_logging
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security_headers import SecurityHeadersMiddleware


def create_app() -> FastAPI:
    configure_logging("DEBUG" if settings.debug else "INFO")

    app = FastAPI(
        title=f"{settings.app_name} API",
        version="1.0.0",
        description="AI-Powered Recruitment and Applicant Tracking Platform",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIDMiddleware)
    if settings.app_env != "test":
        app.add_middleware(SlidingWindowRateLimiter)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {"service": "hireflow-api", "version": "1.0.0", "status": "ok"}

    return app


app = create_app()
