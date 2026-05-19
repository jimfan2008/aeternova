import os
import uuid
import logging
from enum import Enum

from minio import Minio
from minio.error import S3Error

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 100 * 1024 * 1024

TEXT_FORMATS = {".txt", ".md", ".json", ".yaml", ".yml", ".xml", ".csv"}
IMAGE_FORMATS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"}
PDF_FORMATS = {".pdf"}
ALLOWED_FORMATS = TEXT_FORMATS | IMAGE_FORMATS | PDF_FORMATS


class FileType(Enum):
    TEXT = "text"
    IMAGE = "image"
    PDF = "pdf"


class FileTooLargeError(Exception):
    pass


class UnsupportedFormatError(Exception):
    pass


class EmptyFileError(Exception):
    pass


class MinIOFailureError(Exception):
    pass


class FileHandler:
    def __init__(self, minio_client: Minio, bucket_name: str = "aeternova-files"):
        self._client = minio_client
        self._bucket = bucket_name
        self._ensure_bucket()

    def _ensure_bucket(self):
        if not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)

    def _detect_file_type(self, filename: str) -> FileType:
        ext = os.path.splitext(filename)[1].lower()
        if ext in TEXT_FORMATS:
            return FileType.TEXT
        if ext in IMAGE_FORMATS:
            return FileType.IMAGE
        if ext in PDF_FORMATS:
            return FileType.PDF
        raise UnsupportedFormatError(f"不支持的文件格式: {ext}")

    def _validate_format(self, filename: str):
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_FORMATS:
            raise UnsupportedFormatError(f"不支持的文件格式: {ext}，支持的格式: {', '.join(sorted(ALLOWED_FORMATS))}")

    async def upload(self, filename: str, content: bytes, content_type: str = "") -> dict:
        if not content or len(content) == 0:
            raise EmptyFileError("空文件不允许上传")

        if len(content) > MAX_FILE_SIZE:
            raise FileTooLargeError(f"文件大小超过限制: {len(content)} > {MAX_FILE_SIZE}")

        self._validate_format(filename)

        file_type = self._detect_file_type(filename)
        file_id = str(uuid.uuid4())
        object_name = f"{file_id}/{filename}"

        try:
            self._client.put_object(
                self._bucket,
                object_name,
                content,
                length=len(content),
                content_type=content_type or "application/octet-stream",
            )
        except S3Error as e:
            raise MinIOFailureError(f"MinIO上传失败: {e}")

        return {
            "file_id": file_id,
            "filename": filename,
            "file_type": file_type.value,
            "size": len(content),
            "object_name": object_name,
            "bucket": self._bucket,
        }

    async def upload_multipart(self, form_field_name: str, raw_data: bytes, filename: str, content_type: str = "") -> dict:
        return await self.upload(filename, raw_data, content_type)

    async def get_download_url(self, object_name: str, expires: int = 3600) -> str:
        try:
            url = self._client.presigned_get_object(self._bucket, object_name, expires=expires)
            return url
        except S3Error as e:
            raise MinIOFailureError(f"获取下载链接失败: {e}")

    async def delete_file(self, object_name: str):
        try:
            self._client.remove_object(self._bucket, object_name)
        except S3Error as e:
            raise MinIOFailureError(f"MinIO删除失败: {e}")
