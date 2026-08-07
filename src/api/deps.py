"""Shared FastAPI dependencies."""
from src.db.session import get_db  # re-exported for convenience

__all__ = ["get_db"]
