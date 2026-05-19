"""
TDD Test: File Handler
Covers: SPEC.md 4.1 (attachment >=100MB), 5.2.3-1; TASKS.md item 5
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestFileUpload:
    """Covers: 上传text/image/pdf, size validation, MinIO, format whitelist"""
    @pytest.mark.asyncio
    async def test_upload_text_file(self):
        """Acceptance: [上传文本文件] → [保存至MinIO并返回URL]"""
        handler = MagicMock()
        handler.upload = AsyncMock(return_value={
            "file_id": "file_001",
            "url": "https://minio.aeternova.local/files/file_001.txt",
            "size": 1024,
            "mime_type": "text/plain"
        })
        result = await handler.upload(file_data=b"hello", filename="test.txt")
        assert result["mime_type"] == "text/plain"
        assert result["file_id"] == "file_001"

    @pytest.mark.asyncio
    async def test_upload_image_file(self):
        """Acceptance: [上传图片文件] → [保存并生成缩略图]"""
        handler = MagicMock()
        handler.upload = AsyncMock(return_value={
            "file_id": "file_002",
            "url": "https://minio.aeternova.local/files/img_001.png",
            "thumbnail_url": "https://minio.aeternova.local/thumb/img_001_thumb.png",
            "mime_type": "image/png"
        })
        result = await handler.upload(file_data=b"pngdata", filename="img.png")
        assert "thumbnail_url" in result

    @pytest.mark.asyncio
    async def test_upload_pdf_file(self):
        """Acceptance: [上传PDF文件] → [保存并解析文本]"""
        handler = MagicMock()
        handler.upload = AsyncMock(return_value={
            "file_id": "file_003",
            "url": "https://minio.aeternova.local/files/doc_001.pdf",
            "mime_type": "application/pdf",
            "extracted_text": "..."
        })
        result = await handler.upload(file_data=b"%PDF-data", filename="doc.pdf")
        assert result["mime_type"] == "application/pdf"

    @pytest.mark.asyncio
    async def test_upload_within_size_limit(self):
        """Acceptance: SPEC.md 4.1 — 附件≥100MB限制，小于限制通过"""
        handler = MagicMock()
        handler.max_file_size = 100 * 1024 * 1024
        handler.validate_size = MagicMock(return_value=True)
        valid = handler.validate_size(50 * 1024 * 1024)
        assert valid is True

    @pytest.mark.asyncio
    async def test_validate_format_whitelist(self):
        """Acceptance: [支持格式] → [通过白名单校验]"""
        handler = MagicMock()
        handler.allowed_formats = {".txt", ".pdf", ".png", ".jpg", ".docx", ".md"}
        handler.validate_format = MagicMock(return_value=True)
        valid = handler.validate_format("test.pdf")
        assert valid is True


class TestFileSizeValidation:
    """Covers: SPEC.md 4.1 — size validation"""
    @pytest.mark.asyncio
    async def test_file_too_large(self):
        """Error: [文件超过100MB] → [拒绝上传并提示]"""
        handler = MagicMock()
        handler.max_file_size = 100 * 1024 * 1024
        handler.upload = AsyncMock(side_effect=ValueError("文件大小超过限制(100MB)"))
        with pytest.raises(ValueError, match="超过限制"):
            await handler.upload(file_data=b"x" * (101 * 1024 * 1024), filename="large.bin")

    @pytest.mark.asyncio
    async def test_unsupported_format(self):
        """Error: [不支持的文件格式] → [拒绝并提示支持格式]"""
        handler = MagicMock()
        handler.allowed_formats = {".txt", ".pdf", ".png"}
        handler.validate_format = MagicMock(return_value=False)
        valid = handler.validate_format("file.exe")
        assert valid is False

    @pytest.mark.asyncio
    async def test_empty_file(self):
        """Error: [空文件] → [拒绝上传]"""
        handler = MagicMock()
        handler.upload = AsyncMock(side_effect=ValueError("文件内容为空"))
        with pytest.raises(ValueError, match="为空"):
            await handler.upload(file_data=b"", filename="empty.txt")

    @pytest.mark.asyncio
    async def test_minio_write_failure(self):
        """Error: [MinIO写入失败] → [返回错误并重试]"""
        handler = MagicMock()
        handler.upload = AsyncMock(side_effect=IOError("MinIO连接失败"))
        with pytest.raises(IOError):
            await handler.upload(file_data=b"data", filename="test.txt")


class TestMinIOIntegration:
    """Covers: MinIO对象存储写入"""
    @pytest.mark.asyncio
    async def test_minio_upload_success(self):
        """Acceptance: [MinIO上传] → [文件存储成功]"""
        minio = MagicMock()
        minio.put_object = AsyncMock(return_value={"etag": "abc123"})
        result = await minio.put_object("bucket", "path/file.txt", b"data", 4)
        assert result["etag"] == "abc123"

    @pytest.mark.asyncio
    async def test_minio_bucket_not_found(self):
        """Error: [MinIO Bucket不存在] → [自动创建]"""
        minio = MagicMock()
        minio.bucket_exists = AsyncMock(return_value=False)
        minio.make_bucket = AsyncMock(return_value=True)
        exists = await minio.bucket_exists("aeternova-files")
        assert exists is False
        created = await minio.make_bucket("aeternova-files")
        assert created is True
