"""FastAPI application factory for HireFlow."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="HireFlow API",
        version="0.1.0",
        description="AI-Powered Recruitment and Applicant Tracking Platform",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api/v1")

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {"service": "hireflow-api", "version": "0.1.0", "status": "ok"}

    return app


app = create_app()
