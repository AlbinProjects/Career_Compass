
"""Authentication, self-service profile and company onboarding endpoints."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
import httpx

from app.core.config import settings
from app.schemas.auth import (
    CompanyOnboardingRequest,
    ProfileUpdateRequest,
    SignInRequest,
    SignUpRequest,
)
from app.services.supabase_auth import (
    auth_request,
    get_auth_user,
    register_company,
    rest_patch,
    rest_select,
    rest_upsert,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

ACCESS_COOKIE = "cc_access_token"
REFRESH_COOKIE = "cc_refresh_token"
COOKIE_MAX_AGE = 60 * 60 * 24 * 7


def _cookie_options(max_age: int = COOKIE_MAX_AGE) -> dict[str, Any]:
    return {
        "httponly": True,
        "secure": settings.app_env == "production",
        "samesite": settings.cookie_samesite.lower(),
        "path": "/",
        "max_age": max_age,
    }


def _set_session_cookies(response: Response, session: dict[str, Any]) -> None:
    access = session.get("access_token")
    refresh = session.get("refresh_token")

    if access:
        access_max_age = int(
            session.get("expires_in") or COOKIE_MAX_AGE
        )
        response.set_cookie(
            ACCESS_COOKIE,
            access,
            **_cookie_options(max_age=access_max_age),
        )

    if refresh:
        response.set_cookie(
            REFRESH_COOKIE,
            refresh,
            **_cookie_options(),
        )


def _clear_session_cookies(response: Response) -> None:
    response.delete_cookie(
        ACCESS_COOKIE,
        path="/",
        httponly=True,
        secure=settings.app_env == "production",
        samesite=settings.cookie_samesite.lower(),
    )
    response.delete_cookie(
        REFRESH_COOKIE,
        path="/",
        httponly=True,
        secure=settings.app_env == "production",
        samesite=settings.cookie_samesite.lower(),
    )


async def require_user(
    access_token: str | None = Cookie(
        default=None,
        alias=ACCESS_COOKIE,
    ),
) -> dict[str, Any]:

    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please sign in to continue.",
        )

    user = await get_auth_user(access_token)
    user["_access_token"] = access_token

    return user


@router.post("/signup", status_code=201)
async def sign_up(
    payload: SignUpRequest,
    response: Response,
) -> dict[str, Any]:

    result = await auth_request(
        "signup",
        {
            "email": payload.email,
            "password": payload.password,
            "data": {
                "full_name": payload.full_name,
                "requested_account_type": payload.account_type,
            },
        },
    )

    session = (
        result
        if result.get("access_token")
        else result.get("session") or {}
    )

    if session.get("access_token"):
        _set_session_cookies(response, session)

    return {
        "message": (
            "Account created. Check your email to confirm your address "
            "if confirmation is enabled."
            if not session
            else "Account created and signed in."
        ),
        "authenticated": bool(session.get("access_token")),
        "email_confirmation_required": not bool(
            session.get("access_token")
        ),
    }


@router.post("/login")
async def sign_in(
    payload: SignInRequest,
    response: Response,
) -> dict[str, Any]:

    session = await auth_request(
        "token?grant_type=password",
        {
            "email": payload.email,
            "password": payload.password,
        },
    )

    if not session.get("access_token") or not session.get("refresh_token"):
        raise HTTPException(
            status_code=502,
            detail="Supabase did not return a valid session.",
        )

    _set_session_cookies(response, session)

    user = session.get("user") or {}

    return {
        "message": "Signed in successfully.",
        "authenticated": True,
        "email": user.get("email"),
    }


@router.post("/refresh")
async def refresh_session(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE,
    ),
) -> dict[str, bool]:

    if not refresh_token:
        raise HTTPException(
            status_code=401,
            detail="Your session has expired. Please sign in again.",
        )

    try:
        session = await auth_request(
            "token?grant_type=refresh_token",
            {"refresh_token": refresh_token},
        )

    except HTTPException as exc:
        if exc.status_code in (400, 401):
            _clear_session_cookies(response)
            raise HTTPException(
                status_code=401,
                detail="Your session has expired. Please sign in again.",
            ) from exc
        raise

    _set_session_cookies(response, session)

    return {"authenticated": True}


@router.post("/logout", status_code=204)
async def sign_out(
    response: Response,
    user: dict[str, Any] = Depends(require_user),
) -> Response:

    try:
        from app.services.supabase_auth import _base_url, _headers

        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                f"{_base_url()}/auth/v1/logout",
                headers=_headers(user["_access_token"]),
            )

    except Exception:
        # Clear local cookies even if the remote session has expired.
        pass

    _clear_session_cookies(response)
    response.status_code = 204

    return response


@router.get("/me")
async def get_me(
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:

    token = user["_access_token"]

    # Supabase profiles table uses display_name, not full_name.
    # Email is retrieved from Supabase Auth, not the profiles table.
    profiles = await rest_select(
        "profiles",
        "select=id,role,display_name,created_at&id=eq." + user["id"],
        token,
    )

    profile = profiles[0] if profiles else {
        "id": user["id"],
        "role": "student",
        "display_name": (
            user.get("user_metadata", {}).get("full_name", "")
        ),
        "created_at": None,
    }

    # Keep full_name available for frontend compatibility.
    profile["full_name"] = profile.get("display_name") or ""

    # Email comes from the authenticated Supabase user.
    profile["email"] = user.get("email")

    student_rows = await rest_select(
        "student_profiles",
        (
            "select=education_level,institution,graduation_year,skills"
            "&user_id=eq." + user["id"]
        ),
        token,
    )

    company_rows = (
        await rest_select(
            "company_members",
            (
                "select=member_role,"
                "companies(id,name,website,industry,description,verification_status)"
                "&user_id=eq." + user["id"]
            ),
            token,
        )
        if profile.get("role") == "company"
        else []
    )

    return {
        "user": {
            "id": user["id"],
            "email": user.get("email"),
            "email_confirmed": bool(user.get("email_confirmed_at")),
        },
        "profile": profile,
        "student_profile": (
            student_rows[0] if student_rows else None
        ),
        "company_memberships": company_rows,
        "requested_account_type": (
            user.get("user_metadata", {}).get(
                "requested_account_type",
                "student",
            )
        ),
    }


@router.patch("/me")
async def update_me(
    payload: ProfileUpdateRequest,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, str]:

    token = user["_access_token"]

    # Update display_name because profiles has no full_name column.
    await rest_patch(
        "profiles",
        "id=eq." + user["id"],
        {"display_name": payload.full_name},
        token,
    )

    profiles = await rest_select(
        "profiles",
        "select=role&id=eq." + user["id"],
        token,
    )

    if profiles and profiles[0].get("role") == "student":
        await rest_upsert(
            "student_profiles",
            {
                "user_id": user["id"],
                "education_level": payload.education_level,
                "institution": payload.institution,
                "graduation_year": payload.graduation_year,
            },
            token,
            on_conflict="user_id",
        )

    return {"message": "Profile updated."}


@router.post("/company-onboarding", status_code=201)
async def company_onboarding(
    payload: CompanyOnboardingRequest,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, str]:

    company_id = await register_company(
        user["id"],
        payload.model_dump(),
    )

    return {
        "message": "Company profile submitted for verification.",
        "company_id": company_id,
        "verification_status": "pending",
    }
