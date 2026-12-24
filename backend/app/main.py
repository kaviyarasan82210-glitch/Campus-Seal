"""FastAPI entry point for Campus Seal — University Document Authenticity Platform."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.circulars import router as circulars_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.keys import router as keys_router
from app.api.routes.platform import router as platform_router
from app.api.routes.users import router as users_router
from app.core.config import get_settings
from app.core.rate_limit import rate_limit_middleware
from app.db.migrations import run_migrations
from app import models as _models  # noqa: F401

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure runtime folders, schema migrations, and Anna University seeds exist."""
    settings.ensure_runtime_directories()
    run_migrations()
    yield


app = FastAPI(
    title=f"{settings.app_name} API",
    description=(
        "Verify Before You Trust — AI-Assisted University Document Authenticity "
        "Verification Platform (zero mandatory API keys, Anna University supported)."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next) -> Response:
    """Apply lightweight rate limiting and baseline HTTP security headers."""
    response = await rate_limit_middleware(request, call_next)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(keys_router, prefix="/api")
app.include_router(circulars_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(platform_router, prefix="/api")


@app.get("/", tags=["root"], summary="API welcome message")
def read_root() -> dict[str, str]:
    """Basic root endpoint pointing users to health check and Swagger docs."""
    return {
        "message": f"Welcome to the {settings.app_name} Document Authenticity API",
        "tagline": "Verify Before You Trust.",
        "api_keys_required": "false",
        "health": "/api/health",
        "docs": "/docs",
    }
