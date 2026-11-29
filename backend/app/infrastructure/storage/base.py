from typing import Optional, Protocol, runtime_checkable


@runtime_checkable
class IFileStorage(Protocol):
    def save_file(
        self,
        *,
        storage_path: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str: ...

    def get_file_bytes(self, storage_path: str) -> Optional[bytes]: ...

    def delete_file(self, storage_path: str) -> bool: ...

    def get_public_or_signed_url(self, storage_path: str, expires_in: int = 3600) -> Optional[str]: ...

