#!/usr/bin/env python3
"""
Test script for file upload functionality.

This script tests the file upload service, controller, and database integration
to ensure proper file handling and metadata storage.
"""

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from datetime import datetime

# Add the src directory to the path for imports
src_path = Path(__file__).parent / "apps" / "src"
sys.path.insert(0, str(src_path))

# Set environment variables for testing
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test_file_upload.db"
os.environ["ENVIRONMENT"] = "test"

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from io import BytesIO

from database_connection.database_connection import (
    create_dev_tables,
    drop_dev_tables,
    _get_session_maker,
    FileMetadata
)
from services.common_service.file_service import FileService
from schemas.file_schemas import FileUploadResponse


class MockUploadFile:
    """Mock UploadFile for testing purposes."""

    def __init__(self, filename: str, content: bytes, content_type: str = "application/pdf"):
        self.filename = filename
        self.content_type = content_type
        self.size = len(content)
        self._content = content
        self._position = 0

    async def read(self, size: int = -1) -> bytes:
        """Read file content."""
        if size == -1:
            result = self._content[self._position:]
            self._position = len(self._content)
        else:
            result = self._content[self._position:self._position + size]
            self._position += len(result)
        return result

    async def seek(self, position: int) -> None:
        """Seek to position."""
        self._position = position

    async def close(self) -> None:
        """Close file."""
        pass


async def create_test_file(filename: str, content: str = "Test PDF content") -> MockUploadFile:
    """Create a test file for upload testing."""
    file_content = content.encode('utf-8')
    return MockUploadFile(filename=filename, content=file_content)


async def test_file_service():
    """Test the FileService class functionality."""
    print("🧪 Testing FileService...")

    file_service = FileService()

    # Test file validation
    try:
        test_file = await create_test_file("test.pdf")
        file_service._validate_file(test_file)
        print("  ✅ File validation passed")
    except Exception as e:
        print(f"  ❌ File validation failed: {e}")
        return False

    # Test path sanitization
    sanitized = file_service._sanitize_path_component("Wave Optics-Chapter 1")
    assert sanitized == "wave_optics_chapter_1"
    print("  ✅ Path sanitization works")

    # Test folder creation
    folder_path = file_service._create_folder_structure("CBSE", "12", "Physics", "Wave Optics")
    assert folder_path.exists()
    print("  ✅ Folder structure creation works")

    # Test unique filename generation
    unique_name = file_service._generate_unique_filename("test.pdf", folder_path)
    assert unique_name == "test.pdf"
    print("  ✅ Unique filename generation works")

    return True


async def test_file_upload_with_database():
    """Test file upload with database integration."""
    print("🧪 Testing file upload with database...")

    # Create tables
    await create_dev_tables()

    # Get database session
    session_maker = _get_session_maker()

    async with session_maker() as db:
        try:
            file_service = FileService()

            # Create test file
            test_file = await create_test_file("physics_chapter_1.pdf", "Sample physics content for testing")

            # Upload file
            result = await file_service.upload_file(
                file=test_file,
                grade=12,
                subject="Physics",
                chapter="Wave Optics",
                board="CBSE",
                db=db
            )

            # Verify response
            assert isinstance(result, FileUploadResponse)
            assert result.file_name == "physics_chapter_1.pdf"
            assert result.file_size > 0
            assert result.status == "success"
            assert result.artifact_path is not None

            print("  ✅ File upload successful")
            print(f"    File: {result.file_name}")
            print(f"    Size: {result.file_size} bytes")
            print(f"    Path: {result.artifact_path}")
            print(f"    Status: {result.status}")

            # Verify file exists on disk
            file_path = Path(result.artifact_path)
            assert file_path.exists()
            print("  ✅ File saved to disk successfully")

            # Verify database record
            if result.file_id:
                metadata = await file_service.get_file_metadata(int(result.file_id), db)
                assert metadata is not None
                # Note: filename might be modified for uniqueness, so check original name
                assert metadata.original_name == "physics_chapter_1.pdf"
                assert metadata.grade_name == "12"
                assert metadata.subject_name == "Physics"
                assert metadata.chapter_name == "Wave Optics"
                assert metadata.board == "CBSE"

                print("  ✅ Database record created successfully")
                print(f"    DB ID: {metadata.id}")
                print(f"    Original Name: {metadata.original_name}")
                print(f"    File Name: {metadata.file_name}")
                print(f"    Grade: {metadata.grade_name}")
                print(f"    Subject: {metadata.subject_name}")
                print(f"    Chapter: {metadata.chapter_name}")

            return True

        except Exception as e:
            print(f"  ❌ File upload test failed: {e}")
            import traceback
            traceback.print_exc()
            return False


async def test_file_validation_errors():
    """Test file validation error cases."""
    print("🧪 Testing file validation errors...")

    file_service = FileService()

    # Test invalid file extension
    try:
        invalid_file = await create_test_file("malicious.exe")
        file_service._validate_file(invalid_file)
        print("  ❌ Should have rejected .exe file")
        return False
    except Exception:
        print("  ✅ Correctly rejected invalid file extension")

    # Test file with forbidden characters
    try:
        bad_name_file = await create_test_file("../../../etc/passwd")
        file_service._validate_file(bad_name_file)
        print("  ❌ Should have rejected malicious filename")
        return False
    except Exception:
        print("  ✅ Correctly rejected malicious filename")

    # Test oversized file (simulate)
    try:
        large_content = "x" * (60 * 1024 * 1024)  # 60MB
        large_file = await create_test_file("large.pdf", large_content)
        file_service._validate_file(large_file)
        print("  ❌ Should have rejected oversized file")
        return False
    except Exception:
        print("  ✅ Correctly rejected oversized file")

    return True


async def test_folder_structure():
    """Test folder structure creation and organization."""
    print("🧪 Testing folder structure...")

    file_service = FileService()

    # Test multiple uploads with different contexts
    test_cases = [
        ("CBSE", "10", "Mathematics", "Quadratic Equations"),
        ("ICSE", "12", "Physics", "Wave Optics"),
        ("State Board", "11", "Chemistry", "Organic Chemistry")
    ]

    for board, grade, subject, chapter in test_cases:
        folder_path = file_service._create_folder_structure(board, grade, subject, chapter)

        # Verify folder exists
        assert folder_path.exists()

        # Verify folder structure
        path_parts = folder_path.parts
        assert any("cbse" in part.lower() or "icse" in part.lower() or "state_board" in part.lower() for part in path_parts)
        assert any(grade in part for part in path_parts)

        print(f"  ✅ Created folder: {folder_path}")

    return True


async def cleanup_test_files():
    """Clean up test files and database."""
    print("🧹 Cleaning up test files...")

    try:
        # Remove test database
        db_file = Path("test_file_upload.db")
        if db_file.exists():
            db_file.unlink()

        # Remove upload artifacts
        upload_dir = Path("upload")
        if upload_dir.exists():
            import shutil
            shutil.rmtree(upload_dir)

        print("  ✅ Cleanup completed")

    except Exception as e:
        print(f"  ⚠️ Cleanup warning: {e}")


async def run_all_tests():
    """Run all file upload tests."""
    print("🚀 Starting file upload tests...")
    print("=" * 60)

    try:
        # Test file service functionality
        if not await test_file_service():
            return False

        # Test validation errors
        if not await test_file_validation_errors():
            return False

        # Test folder structure
        if not await test_folder_structure():
            return False

        # Test file upload with database
        if not await test_file_upload_with_database():
            return False

        print("=" * 60)
        print("🎉 All file upload tests passed successfully!")
        return True

    except Exception as e:
        print("=" * 60)
        print(f"❌ File upload tests failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        await cleanup_test_files()


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)