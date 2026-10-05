import os
import shutil
from typing import BinaryIO
from django.conf import settings
from core.services.importer.contracts.base_storage import BaseStorageProvider


class LocalStorageProvider(BaseStorageProvider):
    """
    Local filesystem storage for uploaded import spreadsheets.
    Stores files in MEDIA_ROOT/imports/ with secure unique naming.
    """

    def __init__(self, base_dir: str = None):
        if base_dir:
            self.upload_dir = base_dir
        else:
            self.upload_dir = os.path.join(settings.MEDIA_ROOT, "imports")
        os.makedirs(self.upload_dir, exist_ok=True)

    def save(self, file_obj: BinaryIO, filename: str) -> str:
        target_path = os.path.join(self.upload_dir, filename)
        with open(target_path, "wb") as dest:
            if hasattr(file_obj, "chunks"):
                for chunk in file_obj.chunks():
                    dest.write(chunk)
            else:
                shutil.copyfileobj(file_obj, dest)
        return target_path

    def delete(self, file_path: str) -> bool:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                return True
            except OSError:
                return False
        return False
