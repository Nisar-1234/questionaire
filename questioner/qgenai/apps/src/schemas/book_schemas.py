"""
Pydantic schemas for Book model API operations.

This module contains schemas for creating and responding with Book data
in API endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class BookCreate(BaseModel):
    """Schema for creating a new book."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Book title"
    )
    isbn: Optional[str] = Field(
        None,
        description="ISBN number (10 or 13 digits)"
    )
    description: Optional[str] = Field(
        None,
        description="Optional description of the book"
    )
    cover_image: Optional[str] = Field(
        None,
        max_length=100,
        description="Path to cover image file"
    )
    grade_id: int = Field(
        ...,
        gt=0,
        description="ID of the grade this book belongs to"
    )
    subject_id: int = Field(
        ...,
        gt=0,
        description="ID of the subject this book covers"
    )
    is_active: bool = Field(
        True,
        description="Whether the book is active"
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate book title."""
        if not v.strip():
            raise ValueError("Book title cannot be empty or only whitespace")
        return v.strip()

    @field_validator("isbn")
    @classmethod
    def validate_isbn(cls, v: Optional[str]) -> Optional[str]:
        """Validate ISBN format."""
        if v is not None:
            # Remove any hyphens or spaces
            isbn_clean = v.replace("-", "").replace(" ", "")
            if not isbn_clean.isdigit():
                raise ValueError("ISBN must contain only digits (and optional hyphens/spaces)")
            if len(isbn_clean) not in [10, 13]:
                raise ValueError("ISBN must be 10 or 13 digits long")
            return isbn_clean
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Modern Physics for Class 12",
                "isbn": "9781234567890",
                "description": "Comprehensive physics textbook for higher secondary",
                "cover_image": "covers/physics_12.jpg",
                "grade_id": 2,
                "subject_id": 1,
                "is_active": True
            }
        }
    }


class BookResponse(BaseModel):
    """Schema for book response data."""

    id: int = Field(..., description="Unique identifier for the book")
    title: str = Field(..., description="Book title")
    isbn: Optional[str] = Field(None, description="ISBN number")
    description: Optional[str] = Field(None, description="Book description")
    cover_image: Optional[str] = Field(None, description="Cover image path")
    grade_id: int = Field(..., description="Grade ID")
    subject_id: int = Field(..., description="Subject ID")
    is_active: bool = Field(..., description="Whether the book is active")
    status: str = Field(default="success", description="Response status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    # Optional nested data
    grade_name: Optional[str] = Field(None, description="Grade name")
    subject_name: Optional[str] = Field(None, description="Subject name")
    chapter_count: Optional[int] = Field(None, description="Number of chapters")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "title": "Modern Physics for Class 12",
                "isbn": "9781234567890",
                "description": "Comprehensive physics textbook for higher secondary",
                "cover_image": "covers/physics_12.jpg",
                "grade_id": 2,
                "subject_id": 1,
                "is_active": True,
                "status": "success",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "grade_name": "Class 12",
                "subject_name": "Physics",
                "chapter_count": 15
            }
        }
    }