import logging
from pathlib import Path
from typing import Optional
from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class SupabaseFileStorage:
    """
    Persists raw exam binaries to Supabase Storage (`exam-papers/{workspace_id}/{year}/{source_id}_{filename}`)
    when SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY are configured, while always keeping a local
    fallback copy under `backend/.storage/` so ZIP exports (F12) and CI tests work seamlessly offline.
    """

    def __init__(
        self,
        settings: Optional[Settings] = None,
        local_root: Optional[Path] = None,
    ) -> None:
        self._settings = settings
        self._local_root = local_root or (Path(__file__).resolve().parents[3] / ".storage")
        self._supabase_client = None

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def _get_supabase(self):
        if self._supabase_client is not None:
            return self._supabase_client
        s = self.settings
        key = s.supabase_service_role_key or s.supabase_anon_key
        if not s.supabase_url or not key:
            return None
        try:
            from supabase import create_client

            self._supabase_client = create_client(s.supabase_url, key)
            return self._supabase_client
        except Exception as exc:
            logger.warning("Supabase Storage client unavailable, using local fallback: %s", exc)
            return None

    def _local_path(self, storage_path: str) -> Path:
        root = self._local_root.resolve()
        clean = storage_path.lstrip("/")
        target = (root / clean).resolve()
        if not target.is_relative_to(root):
            raise ValueError(f"Invalid storage path: {storage_path}")
        return target

    def save_file(
        self,
        *,
        storage_path: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        # Always persist locally for fast offline access & F12 ZIP export
        local_file = self._local_path(storage_path)
        local_file.parent.mkdir(parents=True, exist_ok=True)
        local_file.write_bytes(data)

        client = self._get_supabase()
        if client is not None:
            try:
                bucket = self.settings.supabase_storage_bucket or "exam-papers"
                client.storage.from_(bucket).upload(
                    path=storage_path,
                    file=data,
                    file_options={"content-type": content_type, "upsert": "true"},
                )
            except Exception as exc:
                logger.warning("Supabase Storage upload failed for %s (kept local copy): %s", storage_path, exc)

        return storage_path

    def get_file_bytes(self, storage_path: str) -> Optional[bytes]:
        local_file = self._local_path(storage_path)
        if local_file.exists():
            return local_file.read_bytes()

        client = self._get_supabase()
        if client is not None:
            try:
                bucket = self.settings.supabase_storage_bucket or "exam-papers"
                data = client.storage.from_(bucket).download(storage_path)
                if isinstance(data, bytes):
                    return data
            except Exception as exc:
                logger.warning("Supabase Storage download failed for %s: %s", storage_path, exc)
        return None

    def delete_file(self, storage_path: str) -> bool:
        deleted = False
        local_file = self._local_path(storage_path)
        if local_file.exists():
            local_file.unlink()
            deleted = True

        client = self._get_supabase()
        if client is not None:
            try:
                bucket = self.settings.supabase_storage_bucket or "exam-papers"
                client.storage.from_(bucket).remove([storage_path])
                deleted = True
            except Exception as exc:
                logger.warning("Supabase Storage delete failed for %s: %s", storage_path, exc)
        return deleted

    def get_public_or_signed_url(self, storage_path: str, expires_in: int = 3600) -> Optional[str]:
        client = self._get_supabase()
        if client is not None:
            try:
                bucket = self.settings.supabase_storage_bucket or "exam-papers"
                res = client.storage.from_(bucket).create_signed_url(storage_path, expires_in)
                if isinstance(res, dict):
                    return res.get("signedURL") or res.get("signedUrl")
            except Exception as exc:
                logger.warning("Supabase signed URL failed for %s: %s", storage_path, exc)
        local_file = self._local_path(storage_path)
        if local_file.exists():
            return f"file://{local_file}"
        return None


_storage_singleton: Optional[SupabaseFileStorage] = None


def get_file_storage() -> SupabaseFileStorage:
    global _storage_singleton
    if _storage_singleton is None:
        _storage_singleton = SupabaseFileStorage()
    return _storage_singleton

