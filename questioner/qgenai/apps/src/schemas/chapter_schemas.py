"""
Pydantic schemas for Chapter model API operations.

This module contains schemas for creating and responding with Chapter data
in API endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ChapterCreate(BaseModel):
    """Schema for creating a new chapter."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Chapter title"
    )
    number: int = Field(
        ...,
        ge=0,
        description="Chapter number (must be >= 0)"
    )
    description: Optional[str] = Field(
        None,
        description="Optional description of the chapter"
    )
    book_id: int = Field(
        ...,
        gt=0,
        description="ID of the book this chapter belongs to"
    )
    is_active: bool = Field(
        True,
        description="Whether the chapter is active"
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate chapter title."""
        if not v.strip():
            raise ValueError("Chapter title cannot be empty or only whitespace")
        return v.strip()

    @field_validator("number")
    @classmethod
    def validate_number(cls, v: int) -> int:
        """Validate chapter number."""
        if v < 0:
            raise ValueError("Chapter number must be >= 0")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Wave Optics",
                "number": 1,
                "description": "Study of light as electromagnetic waves",
                "book_id": 1,
                "is_active": True
            }
        }
    }


class ChapterResponse(BaseModel):
    """Schema for chapter response data."""

    id: int = Field(..., description="Unique identifier for the chapter")
    title: str = Field(..., description="Chapter title")
    number: int = Field(..., description="Chapter number")
    description: Optional[str] = Field(None, description="Chapter description")
    book_id: int = Field(..., description="Book ID")
    is_active: bool = Field(..., description="Whether the chapter is active")
    status: str = Field(default="success", description="Response status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    # Optional nested data
    book_title: Optional[str] = Field(None, description="Book title")
    book_grade: Optional[str] = Field(None, description="Book grade")
    book_subject: Optional[str] = Field(None, description="Book subject")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "title": "Wave Optics",
                "number": 1,
                "description": "Study of light as electromagnetic waves",
                "book_id": 1,
                "is_active": True,
                "status": "success",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "book_title": "Modern Physics for Class 12",
                "book_grade": "Class 12",
                "book_subject": "Physics"
            }
        }
    }