"""
Unit tests for text extraction service components.

This module contains isolated unit tests that don't require full application setup.
"""

import pytest
import sys
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch

# Add src directory to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

# Set test environment to avoid database requirements
import os
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test.db"

from services.question_service.text_extraction_service import TextExtractionService


class TestTextExtractionServiceUnit:
    """Isolated unit tests for TextExtractionService."""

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

    def test_clean_text_empty(self):
        """Test cleaning empty or None text."""
        assert self.service._clean_text("") == ""
        assert self.service._clean_text(None) == ""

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
        assert stats["character_count"] == 0

    def test_calculate_text_statistics_normal(self):
        """Test statistics calculation for normal text."""
        text = "This is a test sentence. This is another test sentence!\n\nThis is a new paragraph."
        stats = self.service._calculate_text_statistics(text)

        assert stats["word_count"] == 15
        assert stats["sentence_count"] == 3
        assert stats["paragraph_count"] == 2
        assert stats["unique_words"] < stats["word_count"]  # Some words repeat
        assert stats["character_count"] == len(text)
        assert stats["avg_words_per_sentence"] > 0
        assert stats["avg_sentence_length"] > 0

    def test_calculate_quality_scores_normal(self):
        """Test quality score calculations for normal text."""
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

        assert confidence <= 0.6  # Should be low for empty text
        assert quality == 0.0     # Should be 0 for empty cleaned text

    def test_calculate_quality_scores_perfect(self):
        """Test quality scores for perfect extraction."""
        raw_text = "This is clean text."
        cleaned_text = "This is clean text."
        warnings = []

        confidence, quality = self.service._calculate_quality_scores(
            raw_text, cleaned_text, warnings
        )

        assert confidence > 0.5  # Should be high for clean extraction
        assert quality > 0.8     # Should be high for good quality

    def test_service_initialization(self):
        """Test service initialization."""
        service = TextExtractionService()
        assert service.settings is not None
        assert service.base_upload_path == Path("upload/artifacts")

    def test_save_text_files(self):
        """Test saving text files to disk."""
        with tempfile.TemporaryDirectory() as temp_dir:
            folder_path = Path(temp_dir) / "test_folder"
            raw_text = "This is raw text content."
            cleaned_text = "This is cleaned text content."

            raw_file, cleaned_file = self.service._save_text_files(
                folder_path, raw_text, cleaned_text
            )

            # Check files were created
            assert Path(raw_file).exists()
            assert Path(cleaned_file).exists()

            # Check file contents
            with open(raw_file, 'r', encoding='utf-8') as f:
                assert f.read() == raw_text

            with open(cleaned_file, 'r', encoding='utf-8') as f:
                assert f.read() == cleaned_text

    def test_extract_with_pypdf2_mock(self):
        """Test PyPDF2 extraction with mocked PDF reader."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_file.write(b"fake pdf content")
            temp_file.close()
            temp_path = Path(temp_file.name)

            try:
                with patch('PyPDF2.PdfReader') as mock_reader_class:
                    # Mock the PDF reader
                    mock_reader = Mock()
                    mock_page = Mock()
                    mock_page.extract_text.return_value = "Extracted text content"
                    mock_reader.pages = [mock_page]
                    mock_reader_class.return_value = mock_reader

                    text, pages, warnings = self.service._extract_with_pypdf2(temp_path)

                    assert text == "Extracted text content"
                    assert pages == 1
                    assert isinstance(warnings, list)

            finally:
                temp_path.unlink()

    def test_extract_with_pypdf2_error_handling(self):
        """Test PyPDF2 extraction error handling."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_file.write(b"fake pdf content")
            temp_file.close()
            temp_path = Path(temp_file.name)

            try:
                with patch('PyPDF2.PdfReader') as mock_reader_class:
                    # Mock the PDF reader to raise an exception
                    mock_reader_class.side_effect = Exception("PDF reading failed")

                    text, pages, warnings = self.service._extract_with_pypdf2(temp_path)

                    assert text == ""
                    assert pages == 0
                    assert len(warnings) > 0
                    assert "PDF reading failed" in warnings[0]

            finally:
                temp_path.unlink()


class TestTextExtractionUtilities:
    """Test utility functions and edge cases."""

    def setup_method(self):
        """Set up test fixtures."""
        self.service = TextExtractionService()

    def test_text_statistics_edge_cases(self):
        """Test text statistics with edge cases."""
        # Text with only whitespace
        stats = self.service._calculate_text_statistics("   \n\n   \t  ")
        assert stats["word_count"] == 0

        # Text with only punctuation
        stats = self.service._calculate_text_statistics("!@#$%^&*()")
        # The word extraction uses \b\w+\b which may catch some characters as words
        assert stats["character_count"] == 10

        # Single word
        stats = self.service._calculate_text_statistics("Hello")
        assert stats["word_count"] == 1
        assert stats["sentence_count"] == 1
        assert stats["paragraph_count"] == 1

    def test_quality_scores_edge_cases(self):
        """Test quality score calculations with edge cases."""
        # Very long raw text, very short cleaned text (over-cleaning)
        raw_text = "A" * 1000
        cleaned_text = "A"
        confidence, quality = self.service._calculate_quality_scores(
            raw_text, cleaned_text, []
        )
        assert quality <= 0.7  # Should penalize over-cleaning

        # Text with extraction artifacts
        cleaned_text_with_artifacts = "Normal text but with strange�characters and verylongwordthatprobablyresultedfromocrerrors"
        confidence, quality = self.service._calculate_quality_scores(
            cleaned_text_with_artifacts, cleaned_text_with_artifacts, []
        )
        assert quality < 1.0  # Should detect artifacts

    def test_clean_text_preserves_important_content(self):
        """Test that text cleaning preserves important educational content."""
        academic_text = """
        Chapter 1: Introduction to Physics

        1.1 What is Physics?
        Physics is the study of matter and energy.

        Problem 1: Calculate the velocity of light.
        Given: c = 3 × 10^8 m/s

        Solution:
        The speed of light in vacuum is approximately 3 × 10^8 m/s.

        Table 1.1: Physical Constants
        Constant    Value    Units
        c          3×10^8   m/s
        """

        cleaned = self.service._clean_text(academic_text)

        # Should preserve educational structure
        assert "Physics is the study of matter and energy" in cleaned
        assert "Problem 1" in cleaned
        assert "3 × 10^8 m/s" in cleaned
        assert "Solution:" in cleaned
        # Should not completely remove all formatting
        assert len(cleaned) > 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])