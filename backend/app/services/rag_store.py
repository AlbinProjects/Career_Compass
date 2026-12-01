"""Supabase RPC wrappers. All document access is performed with the user's JWT and RLS."""
from __future__ import annotations
from typing import Any
import httpx
from fastapi import HTTPException
from app.services.supabase_auth import _base_url, _headers, ensure_supabase_configured

async def rpc(name: str, payload: dict[str, Any], access_token: str) -> Any:
    ensure_supabase_configured()
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(f"{_base_url()}/rest/v1/rpc/{name}", headers=_headers(access_token), json=payload)
    if response.status_code >= 400:
        # Keep provider/database internals out of the public API response.
        raise HTTPException(status_code=502, detail="The document knowledge store could not complete this operation. Check that the Phase 4 database migration has been applied.")
    return response.json() if response.content else None
