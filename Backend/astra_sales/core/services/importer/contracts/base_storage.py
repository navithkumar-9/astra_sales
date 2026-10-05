from abc import ABC, abstractmethod
from typing import BinaryIO


class BaseStorageProvider(ABC):
    """
    Interface for storage backends (Local disk, S3, Azure Blob, etc.).
    Follows Dependency Inversion Principle (DIP).
    """

    @abstractmethod
    def save(self, file_obj: BinaryIO, filename: str) -> str:
        """Saves file stream and returns absolute filesystem path or key."""
        pass

    @abstractmethod
    def delete(self, file_path: str) -> bool:
        """Deletes file from storage."""
        pass
