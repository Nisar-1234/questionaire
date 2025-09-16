"""
Pydantic schemas for file upload and processing operations.

This module contains schemas for file upload responses and file-related
API operations.
"""

from datetime import datetime
from typing import Optional
from pathlib import Path

from pydantic import BaseModel, Field, field_validator


class FileUploadResponse(BaseModel):
    """Schema for file upload response data."""

    file_name: str = Field(
        ...,
        description="Original filename of the uploaded file"
    )
    file_size: int = Field(
        ...,
        ge=0,
        description="Size of the uploaded file in bytes"
    )
    artifact_path: str = Field(
        ...,
        description="Path where the file is stored/processed"
    )
    file_type: Optional[str] = Field(
        None,
        description="MIME type of the uploaded file"
    )
    status: str = Field(
        default="success",
        description="Upload status (success, processing, failed)"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the file was uploaded"
    )

    # Additional metadata
    file_id: Optional[str] = Field(
        None,
        description="Unique identifier for the uploaded file"
    )
    processing_status: Optional[str] = Field(
        None,
        description="Processing status (pending, processing, completed, failed)"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message if upload/processing failed"
    )

    @field_validator("file_name")
    @classmethod
    def validate_file_name(cls, v: str) -> str:
        """Validate file name."""
        if not v.strip():
            raise ValueError("File name cannot be empty")

        # Basic security check for file name
        forbidden_chars = ['..', '/', '\\', '<', '>', ':', '"', '|', '?', '*']
        for char in forbidden_chars:
            if char in v:
                raise ValueError(f"File name cannot contain '{char}'")

        return v.strip()

    @field_validator("file_size")
    @classmethod
    def validate_file_size(cls, v: int) -> int:
        """Validate file size."""
        if v < 0:
            raise ValueError("File size cannot be negative")

        # Maximum file size 50MB (configurable)
        max_size = 50 * 1024 * 1024  # 50MB
        if v > max_size:
            raise ValueError(f"File size cannot exceed {max_size / (1024*1024):.1f}MB")

        return v

    @field_validator("artifact_path")
    @classmethod
    def validate_artifact_path(cls, v: str) -> str:
        """Validate artifact path."""
        if not v.strip():
            raise ValueError("Artifact path cannot be empty")

        # Ensure it's a valid path format
        try:
            Path(v)
        except Exception as e:
            raise ValueError(f"Invalid artifact path: {e}")

        return v.strip()

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate upload status."""
        allowed_statuses = {"success", "processing", "failed", "pending"}
        if v not in allowed_statuses:
            raise ValueError(f"Status must be one of {allowed_statuses}")
        return v

    @field_validator("processing_status")
    @classmethod
    def validate_processing_status(cls, v: Optional[str]) -> Optional[str]:
        """Validate processing status."""
        if v is not None:
            allowed_statuses = {"pending", "processing", "completed", "failed"}
            if v not in allowed_statuses:
                raise ValueError(f"Processing status must be one of {allowed_statuses}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "file_name": "physics_chapter_1.pdf",
                "file_size": 1048576,
                "artifact_path": "/uploads/artifacts/2024/01/15/physics_chapter_1_abc123.pdf",
                "file_type": "application/pdf",
                "status": "success",
                "created_at": "2024-01-15T10:30:00Z",
                "file_id": "file_abc123def456",
                "processing_status": "pending",
                "error_message": None
            }
        }
    }