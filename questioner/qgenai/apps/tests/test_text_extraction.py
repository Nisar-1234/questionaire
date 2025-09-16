"""
Tests for text extraction functionality.

This module contains comprehensive tests for the text extraction service,
controller, and related components.
"""

import pytest
import tempfile
import asyncio
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

import sys
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from main import app
from database_connection.database_connection import FileMetadata, get_db
from schemas.text_extraction_schemas import (
    TextExtractionRequest,
    TextExtractionResponse,
    ExtractionMethod,
    ExtractionStatus
)
from services.question_service.text_extraction_service import TextExtractionService


class TestTextExtractionService:
    """Test cases for TextExtractionService."""

    def setup_method(self):
        """Set up test fixtures."""
        self.service = TextExtractionService()

    def test_clean_text_basic(self):
        """Test basic text cleaning functionality."""
        raw_text = "  This is a test.  \n\n\n  Another line.  \n\n  "
        cleaned = self.service._clean_text(raw_text)

        assert "This is a test." in cleaned
        assert "Another line." in cleaned
        assert cleaned.strip() == cleaned
        # Should normalize excessive whitespace
        assert "\n\n\n" not in cleaned

    def test_clean_text_removes_artifacts(self):
        """Test that cleaning removes common PDF artifacts."""
        raw_text = """Page 1

        Chapter 1 Introduction

        This is the actual content.

        www.example.com

        123

        More content here."""

        cleaned = self.service._clean_text(raw_text)

        # Should remove page numbers, headers, URLs, and standalone numbers
        assert "Page 1" not in cleaned
        assert "Chapter 1 Introduction" not in cleaned
        assert "www.example.com" not in cleaned
        assert "This is the actual content." in cleaned
        assert "More content here." in cleaned

    def test_calculate_text_statistics_empty(self):
        """Test statistics calculation for empty text."""
        stats = self.service._calculate_text_statistics("")

        assert stats["word_count"] == 0
        assert stats["sentence_count"] == 0
        assert stats["paragraph_count"] == 0
        assert stats["unique_words"] == 0

    def test_calculate_text_statistics_normal(self):
        """Test statistics calculation for normal text."""
        text = "This is a test sentence. This is another test sentence!\n\nThis is a new paragraph."
        stats = self.service._calculate_text_statistics(text)

        assert stats["word_count"] == 15
        assert stats["sentence_count"] == 3
        assert stats["paragraph_count"] == 2
        assert stats["unique_words"] < stats["word_count"]  # Some words repeat
        assert stats["character_count"] == len(text)

    def test_calculate_quality_scores(self):
        """Test quality score calculations."""
        raw_text = "This is some raw text with artifacts and extra spaces."
        cleaned_text = "This is some cleaned text."
        warnings = ["Some warning"]

        confidence, quality = self.service._calculate_quality_scores(
            raw_text, cleaned_text, warnings
        )

        assert 0.0 <= confidence <= 1.0
        assert 0.0 <= quality <= 1.0
        # Should have reduced confidence due to warnings
        assert confidence < 1.0

    def test_calculate_quality_scores_empty_text(self):
        """Test quality scores for empty text."""
        confidence, quality = self.service._calculate_quality_scores("", "", [])

        assert confidence < 0.6  # Should be low for empty text
        assert quality == 0.0   # Should be 0 for empty cleaned text

    @pytest.fixture
    def mock_db_session(self):
        """Create a mock database session."""
        session = AsyncMock(spec=AsyncSession)
        return session

    @pytest.fixture
    def sample_file_metadata(self):
        """Create sample file metadata."""
        return FileMetadata(
            id=1,
            file_name="test.pdf",
            original_name="test.pdf",
            storage_path="/tmp/test.pdf",
            file_size=1000,
            chapter_id=1,
            created_at=datetime.now()
        )

    def create_sample_pdf(self, content="Sample PDF content"):
        """Create a sample PDF file for testing."""
        # This is a simplified version - in real tests you'd use a proper PDF library
        temp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        temp_file.write(content.encode())
        temp_file.close()
        return Path(temp_file.name)

    @patch('services.question_service.text_extraction_service.pdfplumber')
    async def test_extract_with_pdfplumber(self, mock_pdfplumber, mock_db_session, sample_file_metadata):
        """Test text extraction using pdfplumber."""
        # Mock pdfplumber behavior
        mock_pdf = Mock()
        mock_page = Mock()
        mock_page.extract_text.return_value = "Sample text from PDF"
        mock_page.extract_tables.return_value = []
        mock_pdf.pages = [mock_page]
        mock_pdfplumber.open.return_value.__enter__.return_value = mock_pdf

        # Create a temporary PDF file
        pdf_path = self.create_sample_pdf()

        try:
            text, pages, warnings, tables = self.service._extract_with_pdfplumber(pdf_path)

            assert text == "Sample text from PDF"
            assert pages == 1
            assert isinstance(warnings, list)
            assert tables == 0

        finally:
            pdf_path.unlink()  # Clean up

    async def test_get_file_metadata_by_file_id(self, mock_db_session, sample_file_metadata):
        """Test retrieving file metadata by file ID."""
        # Mock database query result
        mock_result = Mock()
        mock_result.scalars.return_value.first.return_value = sample_file_metadata
        mock_db_session.execute.return_value = mock_result

        result = await self.service._get_file_metadata(mock_db_session, file_id=1)

        assert result == sample_file_metadata
        mock_db_session.execute.assert_called_once()

    async def test_get_file_metadata_not_found(self, mock_db_session):
        """Test handling when file metadata is not found."""
        # Mock database query result with no results
        mock_result = Mock()
        mock_result.scalars.return_value.first.return_value = None
        mock_db_session.execute.return_value = mock_result

        result = await self.service._get_file_metadata(mock_db_session, file_id=999)

        assert result is None


class TestTextExtractionController:
    """Test cases for text extraction controller."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)

    def test_get_extraction_methods(self, client):
        """Test the extraction methods endpoint."""
        response = client.get("/text-extraction/methods")

        assert response.status_code == 200
        data = response.json()

        assert "extraction_methods" in data
        assert "pdfplumber" in data["extraction_methods"]
        assert "pypdf2" in data["extraction_methods"]
        assert "langchain" in data["extraction_methods"]
        assert "recommendations" in data

    def test_text_extraction_health(self, client):
        """Test the health check endpoint."""
        response = client.get("/text-extraction/health")

        assert response.status_code == 200
        data = response.json()

        assert "status" in data
        assert "service" in data
        assert data["service"] == "text_extraction"

    @patch('controller.question_controller.text_extraction_controller.TextExtractionService')
    def test_extract_text_success(self, mock_service_class, client):
        """Test successful text extraction."""
        # Mock the service
        mock_service = Mock()
        mock_service_class.return_value = mock_service

        # Mock successful extraction
        mock_response = TextExtractionResponse(
            extraction_id="test_123",
            status=ExtractionStatus.COMPLETED,
            extraction_method=ExtractionMethod.PDFPLUMBER,
            created_at=datetime.now(),
            source_file_id=1,
            source_file_name="test.pdf",
            chapter_id=None,
            raw_text_length=100,
            cleaned_text_length=90,
            raw_text_file="/path/to/raw.txt",
            cleaned_text_file="/path/to/cleaned.txt",
            pages_processed=1,
            processing_time_seconds=1.5,
            tables_extracted=0,
            extraction_confidence=0.9,
            text_quality_score=0.85,
            error_message=None,
            warnings=None,
            text_statistics={"word_count": 15},
            text_preview="Sample text preview..."
        )

        mock_service.extract_text.return_value = mock_response

        # Mock database dependency
        def override_get_db():
            return AsyncMock(spec=AsyncSession)

        app.dependency_overrides[get_db] = override_get_db

        try:
            response = client.post("/text-extraction/extract", json={
                "file_id": 1,
                "extraction_method": "pdfplumber",
                "clean_text": True,
                "save_artifacts": True
            })

            assert response.status_code == 200
            data = response.json()

            assert data["extraction_id"] == "test_123"
            assert data["status"] == "completed"
            assert data["source_file_id"] == 1

        finally:
            app.dependency_overrides.clear()

    def test_extract_text_invalid_request(self, client):
        """Test extraction with invalid request."""
        # Mock database dependency
        def override_get_db():
            return AsyncMock(spec=AsyncSession)

        app.dependency_overrides[get_db] = override_get_db

        try:
            # Request without file_id or chapter_id should fail validation
            response = client.post("/text-extraction/extract", json={
                "extraction_method": "pdfplumber",
                "clean_text": True
            })

            # Should return 422 for validation error
            assert response.status_code == 422

        finally:
            app.dependency_overrides.clear()

    def test_bulk_extract_too_many_requests(self, client):
        """Test bulk extraction with too many requests."""
        # Mock database dependency
        def override_get_db():
            return AsyncMock(spec=AsyncSession)

        app.dependency_overrides[get_db] = override_get_db

        try:
            # Create 11 requests (exceeds limit of 10)
            requests = [
                {
                    "file_id": i,
                    "extraction_method": "pdfplumber",
                    "clean_text": True
                }
                for i in range(11)
            ]

            response = client.post("/text-extraction/bulk-extract", json=requests)

            assert response.status_code == 400
            assert "Maximum batch size" in response.json()["detail"]

        finally:
            app.dependency_overrides.clear()

    def test_get_extraction_status(self, client):
        """Test getting extraction status."""
        response = client.get("/text-extraction/status/test_123")

        assert response.status_code == 200
        data = response.json()

        assert data["extraction_id"] == "test_123"
        assert "status" in data
        assert "message" in data


class TestTextExtractionIntegration:
    """Integration tests for text extraction functionality."""

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session for integration tests."""
        session = AsyncMock(spec=AsyncSession)
        return session

    @pytest.fixture
    def sample_request(self):
        """Sample extraction request."""
        return TextExtractionRequest(
            file_id=1,
            extraction_method=ExtractionMethod.PDFPLUMBER,
            clean_text=True,
            save_artifacts=True,
            preserve_formatting=False,
            extract_tables=False
        )

    async def test_full_extraction_workflow(self, mock_db_session, sample_request):
        """Test the complete extraction workflow."""
        service = TextExtractionService()

        # Mock file metadata
        file_metadata = FileMetadata(
            id=1,
            file_name="test.pdf",
            original_name="test.pdf",
            storage_path="/tmp/test.pdf",
            file_size=1000,
            chapter_id=1,
            created_at=datetime.now()
        )

        # Mock database queries
        mock_result = Mock()
        mock_result.scalars.return_value.first.return_value = file_metadata
        mock_db_session.execute.return_value = mock_result

        # Create a temporary PDF file
        temp_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        temp_pdf.write(b"Sample PDF content")
        temp_pdf.close()

        # Update file metadata to point to temp file
        file_metadata.storage_path = temp_pdf.name

        try:
            # This would require actual PDF processing, so we'll mock the extraction methods
            with patch.object(service, '_extract_with_pdfplumber') as mock_extract:
                mock_extract.return_value = ("Sample extracted text", 1, [], 0)

                with patch.object(service, '_save_text_files') as mock_save:
                    mock_save.return_value = ("/path/raw.txt", "/path/cleaned.txt")

                    result = await service.extract_text(sample_request, mock_db_session)

                    assert isinstance(result, TextExtractionResponse)
                    assert result.status == ExtractionStatus.COMPLETED
                    assert result.source_file_id == 1
                    assert result.raw_text_length > 0

        finally:
            Path(temp_pdf.name).unlink()  # Clean up


# Pytest configuration
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])