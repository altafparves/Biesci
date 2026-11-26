from typing import Optional
from supabase import Client, create_client
from app.config import get_settings

_supabase_client: Optional[Client] = None


def get_supabase_client() -> Optional[Client]:
    """Returns an initialized Supabase client if SUPABASE_URL and a key are configured."""
    global _supabase_client
    settings = get_settings()
    key = settings.supabase_service_role_key or settings.supabase_anon_key
    if not settings.supabase_url or not key:
        return None
    if _supabase_client is None:
        _supabase_client = create_client(settings.supabase_url, key)
    return _supabase_client
