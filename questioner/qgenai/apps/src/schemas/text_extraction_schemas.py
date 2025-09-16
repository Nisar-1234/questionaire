"""
Pydantic schemas for text extraction operations.

This module contains schemas for text extraction requests and responses
from PDF documents and uploaded files.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class ExtractionMethod(str, Enum):
    """Text extraction methods available."""
    PDFPLUMBER = "pdfplumber"
    PYPDF2 = "pypdf2"
    LANGCHAIN = "langchain"


class ExtractionStatus(str, Enum):
    """Status of text extraction process."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TextExtractionRequest(BaseModel):
    """Schema for text extraction request."""

    # Input source (either chapter_id or file_id)
    chapter_id: Optional[int] = Field(
        None,
        description="Chapter ID to extract text from associated files"
    )
    file_id: Optional[int] = Field(
        None,
        description="Specific file ID to extract text from"
    )

    # Extraction options
    extraction_method: ExtractionMethod = Field(
        default=ExtractionMethod.PDFPLUMBER,
        description="Method to use for text extraction"
    )
    clean_text: bool = Field(
        default=True,
        description="Whether to clean the extracted text"
    )
    save_artifacts: bool = Field(
        default=True,
        description="Whether to save raw and cleaned text files"
    )

    # Processing options
    preserve_formatting: bool = Field(
        default=False,
        description="Attempt to preserve text formatting"
    )
    extract_tables: bool = Field(
        default=False,
        description="Extract table content separately"
    )

    @field_validator("chapter_id", "file_id")
    @classmethod
    def validate_input_source(cls, v, info):
        """Validate that either chapter_id or file_id is provided."""
        data = info.data if hasattr(info, 'data') else {}
        chapter_id = data.get("chapter_id")
        file_id = data.get("file_id")

        # At least one must be provided
        if not chapter_id and not file_id:
            raise ValueError("Either chapter_id or file_id must be provided")

        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "file_id": 123,
                "extraction_method": "pdfplumber",
                "clean_text": True,
                "save_artifacts": True,
                "preserve_formatting": False,
                "extract_tables": False
            }
        }
    }


class TextExtractionResponse(BaseModel):
    """Schema for text extraction response data."""

    # Extraction results
    extraction_id: Optional[str] = Field(
        None,
        description="Unique identifier for this extraction"
    )
    status: ExtractionStatus = Field(
        ...,
        description="Extraction status"
    )
    extraction_method: ExtractionMethod = Field(
        ...,
        description="Method used for extraction"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when extraction was started"
    )

    # Source information
    source_file_id: Optional[int] = Field(
        None,
        description="Source file ID"
    )
    source_file_name: Optional[str] = Field(
        None,
        description="Source file name"
    )
    chapter_id: Optional[int] = Field(
        None,
        description="Associated chapter ID"
    )

    # Text content lengths
    raw_text_length: Optional[int] = Field(
        None,
        description="Length of raw extracted text"
    )
    cleaned_text_length: Optional[int] = Field(
        None,
        description="Length of cleaned text"
    )

    # File locations
    raw_text_file: Optional[str] = Field(
        None,
        description="Path to raw text file"
    )
    cleaned_text_file: Optional[str] = Field(
        None,
        description="Path to cleaned text file"
    )

    # Processing metadata
    pages_processed: Optional[int] = Field(
        None,
        description="Number of pages processed"
    )
    processing_time_seconds: Optional[float] = Field(
        None,
        description="Time taken for extraction"
    )
    tables_extracted: Optional[int] = Field(
        None,
        description="Number of tables extracted"
    )

    # Quality metrics
    extraction_confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Confidence score for extraction quality (0-1)"
    )
    text_quality_score: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Quality score of extracted text (0-1)"
    )

    # Error information
    error_message: Optional[str] = Field(
        None,
        description="Error message if extraction failed"
    )
    warnings: Optional[list[str]] = Field(
        None,
        description="List of warnings during extraction"
    )

    # Text statistics
    text_statistics: Optional[Dict[str, Any]] = Field(
        None,
        description="Statistics about the extracted text"
    )

    # Preview content
    text_preview: Optional[str] = Field(
        None,
        max_length=500,
        description="Preview of extracted text (first 500 characters)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "extraction_id": "ext_abc123",
                "status": "completed",
                "extraction_method": "pdfplumber",
                "created_at": "2024-01-15T10:30:00Z",
                "source_file_id": 123,
                "source_file_name": "physics_chapter_1.pdf",
                "chapter_id": 5,
                "raw_text_length": 15847,
                "cleaned_text_length": 14205,
                "raw_text_file": "upload/artifacts/cbse/12/physics/wave_optics/raw_text.txt",
                "cleaned_text_file": "upload/artifacts/cbse/12/physics/wave_optics/cleaned_text.txt",
                "pages_processed": 25,
                "processing_time_seconds": 3.2,
                "tables_extracted": 3,
                "extraction_confidence": 0.95,
                "text_quality_score": 0.88,
                "error_message": None,
                "warnings": ["Some pages had poor OCR quality"],
                "text_statistics": {
                    "word_count": 2456,
                    "sentence_count": 142,
                    "paragraph_count": 48,
                    "unique_words": 892
                },
                "text_preview": "Chapter 1: Wave Optics\n\nIntroduction\nWave optics is the branch of optics that studies the wave nature of light..."
            }
        }
    }