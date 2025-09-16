"""
Pydantic schemas for Grade model API operations.

This module contains schemas for creating and responding with Grade data
in API endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class GradeCreate(BaseModel):
    """Schema for creating a new grade."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Grade name (e.g., 'Class 10', 'Grade 12')"
    )
    code: Optional[str] = Field(
        None,
        max_length=20,
        description="Grade code (e.g., 'CL10', 'GR12')"
    )
    description: Optional[str] = Field(
        None,
        description="Optional description of the grade"
    )
    is_active: bool = Field(
        True,
        description="Whether the grade is active"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate grade name."""
        if not v.strip():
            raise ValueError("Grade name cannot be empty or only whitespace")
        return v.strip()

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: Optional[str]) -> Optional[str]:
        """Validate grade code."""
        if v is not None:
            v = v.strip().upper()
            if not v:
                return None
            if not v.isalnum():
                raise ValueError("Grade code must contain only alphanumeric characters")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Class 10",
                "code": "CL10",
                "description": "Secondary School Certificate",
                "is_active": True
            }
        }
    }


class GradeResponse(BaseModel):
    """Schema for grade response data."""

    id: int = Field(..., description="Unique identifier for the grade")
    name: str = Field(..., description="Grade name")
    code: Optional[str] = Field(None, description="Grade code")
    description: Optional[str] = Field(None, description="Grade description")
    is_active: bool = Field(..., description="Whether the grade is active")
    status: str = Field(default="success", description="Response status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "name": "Class 10",
                "code": "CL10",
                "description": "Secondary School Certificate",
                "is_active": True,
                "status": "success",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z"
            }
        }
    }