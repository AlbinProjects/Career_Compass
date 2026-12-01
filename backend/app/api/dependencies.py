"""Shared authenticated-user dependency exports."""
from app.api.auth import require_user

__all__ = ["require_user"]
