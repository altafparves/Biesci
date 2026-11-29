"""File storage adapters (Supabase Storage + local fallback)."""

from app.infrastructure.storage.base import IFileStorage
from app.infrastructure.storage.supabase_storage import (
    SupabaseFileStorage,
    get_file_storage,
)

__all__ = ["IFileStorage", "SupabaseFileStorage", "get_file_storage"]

