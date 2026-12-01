"""Small server-side Supabase Auth/REST client built on httpx.

The browser receives only HttpOnly cookies; Supabase access and refresh tokens
are never returned to JavaScript or written to localStorage/sessionStorage.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx
from fastapi import HTTPException, status

from app.core.config import settings


class SupabaseUnavailable(RuntimeError):
    pass


def ensure_supabase_configured(*, require_service_role: bool = False) -> None:
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(status_code=503, detail="Supabase authentication is not configured. Add SUPABASE_URL and SUPABASE_ANON_KEY to backend/.env.")
    if require_service_role and not settings.supabase_service_role_key:
        raise HTTPException(status_code=503, detail="Company onboarding requires SUPABASE_SERVICE_ROLE_KEY in backend/.env.")


def _base_url() -> str:
    return settings.supabase_url.rstrip("/")


def _headers(access_token: str | None = None, *, service: bool = False) -> dict[str, str]:
    key = settings.supabase_service_role_key if service else settings.supabase_anon_key
    headers = {"apikey": key, "Content-Type": "application/json"}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    elif service:
        headers["Authorization"] = f"Bearer {settings.supabase_service_role_key}"
    return headers


async def auth_request(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    ensure_supabase_configured()
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(f"{_base_url()}/auth/v1/{path}", headers=_headers(), json=payload)
    if response.status_code >= 400:
        try:
            body = response.json()
            detail = body.get("msg") or body.get("message") or body.get("error_description") or body.get("error")
        except ValueError:
            detail = None
        if response.status_code in (400, 401, 422):
            raise HTTPException(status_code=400 if response.status_code != 401 else 401, detail=detail or "Supabase authentication request failed.")
        raise HTTPException(status_code=502, detail=detail or "Supabase Auth service could not complete the request.")
    return response.json() if response.content else {}


async def get_auth_user(access_token: str) -> dict[str, Any]:
    ensure_supabase_configured()
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"{_base_url()}/auth/v1/user", headers=_headers(access_token))
    if response.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session has expired. Please sign in again.")
    return response.json()


async def rest_select(table: str, query: str, access_token: str) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            f"{_base_url()}/rest/v1/{table}?{query}",
            headers=_headers(access_token),
        )

    if response.status_code >= 400:
        try:
            error = response.json()
            error_code = error.get("code", "UNKNOWN")
            error_message = error.get("message", "Unknown Supabase error")
        except ValueError:
            error_code = "UNKNOWN"
            error_message = "Invalid Supabase response"

        print(
            f"SUPABASE SELECT ERROR | table={table} "
            f"| status={response.status_code} "
            f"| code={error_code} "
            f"| message={error_message}",
            flush=True,
        )

        raise HTTPException(
            status_code=502,
            detail=f"Could not load account data from Supabase table: {table}.",
        )

    return response.json()


async def rest_patch(table: str, query: str, payload: dict[str, Any], access_token: str) -> None:
    headers = _headers(access_token)
    headers["Prefer"] = "return=minimal"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.patch(f"{_base_url()}/rest/v1/{table}?{query}", headers=headers, json=payload)
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Could not update your account profile.")


async def rest_upsert(table: str, payload: dict[str, Any], access_token: str, *, on_conflict: str) -> None:
    headers = _headers(access_token)
    headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(f"{_base_url()}/rest/v1/{table}?on_conflict={quote(on_conflict)}", headers=headers, json=payload)
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Could not save your profile details.")


async def register_company(user_id: str, company: dict[str, Any]) -> str:
    ensure_supabase_configured(require_service_role=True)
    headers = _headers(service=True)
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{_base_url()}/rest/v1/rpc/register_company_for_user",
            headers=headers,
            json={
                "p_user_id": user_id,
                "p_name": company["name"],
                "p_website": company.get("website"),
                "p_industry": company.get("industry"),
                "p_description": company.get("description"),
            },
        )
    if response.status_code >= 400:
        try:
            message = response.json().get("message", "Company registration could not be completed.")
        except ValueError:
            message = "Company registration could not be completed."
        raise HTTPException(status_code=400, detail=message)
    result = response.json()
    return str(result)


async def rest_insert(table: str, payload: dict[str, Any], access_token: str) -> list[dict[str, Any]]:
    headers = _headers(access_token)
    headers["Prefer"] = "return=representation"
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(f"{_base_url()}/rest/v1/{table}", headers=headers, json=payload)
    if response.status_code >= 400:
        try:
            detail = response.json().get("message") or response.json().get("details")
        except ValueError:
            detail = None
        if response.status_code == 409:
            raise HTTPException(status_code=409, detail="This action conflicts with an existing record.")
        raise HTTPException(status_code=400, detail=detail or f"Could not create {table} record.")
    return response.json() if response.content else []


async def rest_delete(table: str, query: str, access_token: str) -> None:
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.delete(f"{_base_url()}/rest/v1/{table}?{query}", headers=_headers(access_token))
    if response.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Could not delete {table} record.")


async def storage_upload(bucket: str, path: str, content: bytes, content_type: str) -> None:
    """Upload a private object using the server-only Supabase service role."""
    ensure_supabase_configured(require_service_role=True)
    headers = _headers(service=True)
    headers["Content-Type"] = content_type or "application/octet-stream"
    headers["x-upsert"] = "false"
    object_path = quote(path, safe="/")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(f"{_base_url()}/storage/v1/object/{quote(bucket)}/{object_path}", headers=headers, content=content)
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="The private resume file could not be stored securely.")


async def storage_download(bucket: str, path: str) -> bytes:
    """Download a private object using the server-only Supabase service role."""
    ensure_supabase_configured(require_service_role=True)
    headers = _headers(service=True)
    object_path = quote(path, safe="/")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(f"{_base_url()}/storage/v1/object/{quote(bucket)}/{object_path}", headers=headers)
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="The applicant's resume file is no longer available.")
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="The private resume file could not be retrieved.")
    return response.content


async def storage_delete(bucket: str, path: str) -> None:
    ensure_supabase_configured(require_service_role=True)
    headers = _headers(service=True)
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.delete(f"{_base_url()}/storage/v1/object/{quote(bucket)}/{quote(path, safe='/')}", headers=headers)
    if response.status_code >= 400 and response.status_code != 404:
        raise HTTPException(status_code=502, detail="The private resume file could not be removed.")
