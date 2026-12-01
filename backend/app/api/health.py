"""Liveness and readiness endpoints."""

from fastapi import APIRouter, HTTPException

from app.core.config import settings

router = APIRouter(tags=["System"])


@router.get("/health", summary="Service health")
async def health_check() -> dict[str, object]:
    """Report service health and whether optional integrations are configured.

    Never return credential values or other secrets from this endpoint.
    """
    integrations = {
        "supabase_configured": bool(settings.supabase_url and settings.supabase_anon_key),
        "gemini_configured": bool(settings.gemini_api_key),
    }
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "api_version": "v1",
        "integrations": integrations,
    }


@router.get("/health/live", summary="Liveness probe")
async def liveness_check() -> dict[str, str]:
    """A lightweight probe used by local tooling and hosting platforms."""
    return {"status": "alive"}


@router.get("/health/ready", summary="Deployment readiness probe")
async def readiness_check() -> dict[str, object]:
    """Fail readiness when mandatory platform credentials are absent.

    This checks configuration presence only; it never exposes credential values
    and does not claim that remote providers are reachable.
    """
    required = {
        "supabase_url": bool(settings.supabase_url),
        "supabase_anon_key": bool(settings.supabase_anon_key),
        "supabase_service_role_key": bool(settings.supabase_service_role_key),
    }
    missing = [name for name, configured in required.items() if not configured]
    integrations = {
        "supabase_configured": all(required.values()),
        "gemini_configured": bool(settings.gemini_api_key),
    }
    payload = {
        "status": "not_ready" if missing else "ready",
        "service": settings.app_name,
        "environment": settings.app_env,
        "integrations": integrations,
        "missing_required_configuration": missing,
    }
    if missing:
        raise HTTPException(status_code=503, detail=payload)
    return payload
