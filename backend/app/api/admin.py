"""Platform-admin endpoints. All privileged writes use the server-only key."""
from __future__ import annotations

from typing import Any
from datetime import datetime, timezone
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.auth import require_user
from app.schemas.admin import CompanyVerificationUpdate
from app.services.supabase_auth import _base_url, _headers, ensure_supabase_configured, rest_select

router = APIRouter(prefix="/admin", tags=["Platform administration"])


async def require_admin(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    rows = await rest_select("profiles", "select=role&id=eq." + user["id"], user["_access_token"])
    if not rows or rows[0].get("role") != "admin":
        raise HTTPException(status_code=403, detail="Platform administrator access is required.")
    return user


@router.get("/companies")
async def list_companies(
    verification_status: str = Query(default="pending", pattern="^(pending|verified|rejected|all)$"),
    _: dict[str, Any] = Depends(require_admin),
) -> list[dict[str, Any]]:
    ensure_supabase_configured(require_service_role=True)
    query = "select=id,name,website,industry,description,verification_status,created_at,created_by&order=created_at.desc"
    if verification_status != "all":
        query += "&verification_status=eq." + verification_status
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"{_base_url()}/rest/v1/companies?{query}", headers=_headers(service=True))
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Could not load company verification requests.")
    return response.json()


@router.patch("/companies/{company_id}/verification")
async def update_company_verification(
    company_id: UUID,
    payload: CompanyVerificationUpdate,
    _: dict[str, Any] = Depends(require_admin),
) -> dict[str, str]:
    ensure_supabase_configured(require_service_role=True)
    headers = _headers(service=True)
    headers["Prefer"] = "return=representation"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.patch(
            f"{_base_url()}/rest/v1/companies?id=eq.{company_id}",
            headers=headers,
            json={"verification_status": payload.verification_status},
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Company verification status could not be updated.")
    if not response.json():
        raise HTTPException(status_code=404, detail="Company was not found.")
    return {"message": "Company verification status updated.", "verification_status": payload.verification_status}


async def _table_count(table: str, filters: str = "") -> int:
    """Return an exact row count without downloading table contents."""
    ensure_supabase_configured(require_service_role=True)
    headers = _headers(service=True)
    headers["Prefer"] = "count=exact"
    headers["Range"] = "0-0"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            f"{_base_url()}/rest/v1/{table}?select=id{filters}",
            headers=headers,
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Could not load platform analytics for {table}.")
    content_range = response.headers.get("content-range", "")
    try:
        return int(content_range.rsplit("/", 1)[1])
    except (IndexError, ValueError):
        return len(response.json()) if response.content else 0


@router.get("/overview")
async def platform_overview(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    """Aggregate platform counts for admins; no personal student data is returned."""
    import asyncio

    keys = [
        ("students", "profiles", "&role=eq.student"),
        ("companies", "companies", ""),
        ("pending_companies", "companies", "&verification_status=eq.pending"),
        ("verified_companies", "companies", "&verification_status=eq.verified"),
        ("jobs", "jobs", ""),
        ("published_jobs", "jobs", "&status=eq.published"),
        ("applications", "job_applications", ""),
        ("shortlisted_applications", "job_applications", "&status=in.(shortlisted,interview,hired)"),
        ("assessment_profiles", "assessment_snapshots", ""),
    ]
    values = await asyncio.gather(*(_table_count(table, filters) for _, table, filters in keys))
    return {"generated_at": datetime.now(timezone.utc).isoformat(), **{key: value for (key, _, _), value in zip(keys, values)}}
