import os
import shutil
from abc import ABC, abstractmethod
from app.config import settings

class Storage(ABC):
    @abstractmethod
    def save_file(self, file_content: bytes, relative_path: str) -> str:
        """
        Saves file content to the storage provider.
        Returns the persistent reference (e.g., relative filepath or URL).
        """
        pass

    @abstractmethod
    def delete_file(self, relative_path: str) -> None:
        """Deletes a file from the storage provider by its reference."""
        pass

    @abstractmethod
    def read_file(self, relative_path: str) -> bytes:
        """Reads a file and returns its binary content."""
        pass

    @abstractmethod
    def file_exists(self, relative_path: str) -> bool:
        """Checks if a file exists in the storage provider."""
        pass

class LocalStorage(Storage):
    def __init__(self, base_dir: str = settings.STORAGE_DIR):
        self.base_dir = os.path.abspath(base_dir)
        os.makedirs(self.base_dir, exist_ok=True)

    def _get_full_path(self, relative_path: str) -> str:
        # Prevent directory traversal attacks
        normalized_rel = os.path.normpath(relative_path).lstrip(os.path.sep)
        # Handle cases where relative path already contains 'assets' or similar
        # Since STORAGE_DIR maps to the assets folder, we store relative to base_dir
        if normalized_rel.startswith("assets" + os.path.sep):
            normalized_rel = normalized_rel[len("assets" + os.path.sep):]
        return os.path.join(self.base_dir, normalized_rel)

    def save_file(self, file_content: bytes, relative_path: str) -> str:
        full_path = self._get_full_path(relative_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "wb") as f:
            f.write(file_content)
        # Return a relative path starting with 'assets/' for client consumption
        normalized_rel = os.path.normpath(relative_path).lstrip(os.path.sep)
        if not normalized_rel.startswith("assets" + os.path.sep):
            return f"assets/{normalized_rel.replace(os.path.sep, '/')}"
        return normalized_rel.replace(os.path.sep, "/")

    def delete_file(self, relative_path: str) -> None:
        full_path = self._get_full_path(relative_path)
        if os.path.exists(full_path):
            os.remove(full_path)

    def read_file(self, relative_path: str) -> bytes:
        full_path = self._get_full_path(relative_path)
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"File not found: {relative_path}")
        with open(full_path, "rb") as f:
            return f.read()

    def file_exists(self, relative_path: str) -> bool:
        full_path = self._get_full_path(relative_path)
        return os.path.exists(full_path)

# Dependency injection helper
def get_storage() -> Storage:
    return LocalStorage()
