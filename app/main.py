from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from app.utils.api import register_routes
from app.utils.config import settings
from fastapi.exceptions import RequestValidationError, HTTPException
from pydantic import ValidationError
from app.utils.exception_handler import validation_exception_handler, pydantic_validation_exception_handler, http_exception_handler
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
import os
from pathlib import Path

from .utils.logging import configure_logging, LogLevels


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.API_TITLE,
        description=settings.API_DESCRIPTION,
        version=settings.API_VERSION,
        debug=settings.DEBUG
    )

    configure_logging(log_level=LogLevels.info)
    
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(ValidationError, pydantic_validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Application lifecycle events
    @app.on_event("startup")
    async def startup_event():
        print(f"{settings.API_TITLE} v{settings.API_VERSION} started - Environment: {settings.ENVIRONMENT}")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        print(f"{settings.API_TITLE} shutting down gracefully")
 
    @app.get("/api/health")
    async def health_check():
        return {
            "status": "ok",
            "message": f"{settings.API_TITLE} is running",
            "version": settings.API_VERSION,
            "environment": settings.ENVIRONMENT
        }
    
    register_routes(app)
    
    frontend_dir = Path(os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend"))
    if frontend_dir.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
    
    return app

app = create_app()