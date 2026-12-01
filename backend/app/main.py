"""CareerCompass API application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.resume import router as resume_router
from app.api.rag import router as rag_router
from app.api.eligibility import router as eligibility_router
from app.api.jobs import router as jobs_router
from app.core.config import settings
from app.core.middleware import SecurityHeadersMiddleware

app = FastAPI(
    title=settings.app_name,
    description=(
        "Backend API for CareerCompass. The original React career assessments "
        "remain in the frontend while platform services are added incrementally."
    ),
    version="0.1.0",
    docs_url="/docs" if settings.app_env != "production" else None,
    redoc_url="/redoc" if settings.app_env != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Request-ID"],
)

app.add_middleware(SecurityHeadersMiddleware, production=settings.app_env == "production")

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(admin_router, prefix=settings.api_v1_prefix)
app.include_router(resume_router, prefix=settings.api_v1_prefix)
app.include_router(rag_router, prefix=settings.api_v1_prefix)
app.include_router(eligibility_router, prefix=settings.api_v1_prefix)
app.include_router(jobs_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["System"], summary="API welcome")
async def root() -> dict[str, str]:
    return {
        "message": "CareerCompass API is running",
        "docs": "/docs" if settings.app_env != "production" else "disabled",
        "health": f"{settings.api_v1_prefix}/health",
    }
