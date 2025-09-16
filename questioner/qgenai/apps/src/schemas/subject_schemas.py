"""
Pydantic schemas for Subject model API operations.

This module contains schemas for creating and responding with Subject data
in API endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class SubjectCreate(BaseModel):
    """Schema for creating a new subject."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Subject name (e.g., 'Physics', 'Mathematics')"
    )
    code: Optional[str] = Field(
        None,
        max_length=50,
        description="Subject code (e.g., 'PHY', 'MATH')"
    )
    description: Optional[str] = Field(
        None,
        description="Optional description of the subject"
    )
    is_active: bool = Field(
        True,
        description="Whether the subject is active"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate subject name."""
        if not v.strip():
            raise ValueError("Subject name cannot be empty or only whitespace")
        return v.strip()

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: Optional[str]) -> Optional[str]:
        """Validate subject code."""
        if v is not None:
            v = v.strip().upper()
            if not v:
                return None
            if not v.replace("_", "").isalnum():
                raise ValueError("Subject code must contain only alphanumeric characters and underscores")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Physics",
                "code": "PHY",
                "description": "Natural science that studies matter and its motion",
                "is_active": True
            }
        }
    }


class SubjectResponse(BaseModel):
    """Schema for subject response data."""

    id: int = Field(..., description="Unique identifier for the subject")
    name: str = Field(..., description="Subject name")
    code: Optional[str] = Field(None, description="Subject code")
    description: Optional[str] = Field(None, description="Subject description")
    is_active: bool = Field(..., description="Whether the subject is active")
    status: str = Field(default="success", description="Response status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "name": "Physics",
                "code": "PHY",
                "description": "Natural science that studies matter and its motion",
                "is_active": True,
                "status": "success",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z"
            }
        }
    }