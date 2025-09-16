"""
Pydantic schemas for question generation operations.

This module contains schemas for question generation requests and responses
in API endpoints.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class TaxonomyLevel(str, Enum):
    """Bloom's taxonomy levels for question generation."""
    REMEMBER = "remember"
    UNDERSTAND = "understand"
    APPLY = "apply"
    ANALYZE = "analyze"
    EVALUATE = "evaluate"
    CREATE = "create"


class QuestionType(str, Enum):
    """Types of questions that can be generated."""
    MULTIPLE_CHOICE = "multiple_choice"
    SHORT_ANSWER = "short_answer"
    LONG_ANSWER = "long_answer"
    TRUE_FALSE = "true_false"
    FILL_IN_BLANK = "fill_in_blank"
    NUMERICAL = "numerical"


class DifficultyLevel(str, Enum):
    """Difficulty levels for questions."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class GenerationStatus(str, Enum):
    """Status of question generation process."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class QuestionGenerationRequest(BaseModel):
    """Schema for question generation request."""

    # Content source
    file_id: Optional[str] = Field(
        None,
        description="ID of uploaded file to generate questions from"
    )
    content_text: Optional[str] = Field(
        None,
        description="Direct text content to generate questions from"
    )
    chapter_id: Optional[int] = Field(
        None,
        description="Chapter ID to generate questions for"
    )

    # Question parameters
    taxonomy_level: List[TaxonomyLevel] = Field(
        default=[TaxonomyLevel.UNDERSTAND, TaxonomyLevel.APPLY],
        description="Bloom's taxonomy levels for questions"
    )
    num_questions: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Number of questions to generate (1-50)"
    )
    question_type: List[QuestionType] = Field(
        default=[QuestionType.MULTIPLE_CHOICE],
        description="Types of questions to generate"
    )
    difficulty_levels: List[DifficultyLevel] = Field(
        default=[DifficultyLevel.MEDIUM],
        description="Difficulty levels for questions"
    )

    # Subject context
    subject_id: Optional[int] = Field(
        None,
        description="Subject ID for context"
    )
    grade_id: Optional[int] = Field(
        None,
        description="Grade ID for context"
    )

    @field_validator("taxonomy_level")
    @classmethod
    def validate_taxonomy_level(cls, v: List[TaxonomyLevel]) -> List[TaxonomyLevel]:
        """Validate taxonomy levels."""
        if not v:
            raise ValueError("At least one taxonomy level must be specified")
        return list(set(v))  # Remove duplicates

    @field_validator("question_type")
    @classmethod
    def validate_question_type(cls, v: List[QuestionType]) -> List[QuestionType]:
        """Validate question types."""
        if not v:
            raise ValueError("At least one question type must be specified")
        return list(set(v))  # Remove duplicates

    @field_validator("difficulty_levels")
    @classmethod
    def validate_difficulty_levels(cls, v: List[DifficultyLevel]) -> List[DifficultyLevel]:
        """Validate difficulty levels."""
        if not v:
            raise ValueError("At least one difficulty level must be specified")
        return list(set(v))  # Remove duplicates

    model_config = {
        "json_schema_extra": {
            "example": {
                "file_id": "file_abc123",
                "taxonomy_level": ["understand", "apply"],
                "num_questions": 10,
                "question_type": ["multiple_choice", "short_answer"],
                "difficulty_levels": ["medium", "hard"],
                "subject_id": 1,
                "grade_id": 2
            }
        }
    }


class QuestionGenerationResponse(BaseModel):
    """Schema for question generation response data."""

    # Generation parameters
    taxonomy_level: List[TaxonomyLevel] = Field(
        ...,
        description="Bloom's taxonomy levels used"
    )
    num_questions: int = Field(
        ...,
        description="Number of questions requested/generated"
    )
    question_type: List[QuestionType] = Field(
        ...,
        description="Types of questions generated"
    )
    questions_file: Optional[str] = Field(
        None,
        description="Path to generated questions file"
    )
    status: GenerationStatus = Field(
        ...,
        description="Generation status"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when generation was started"
    )

    # Additional metadata
    generation_id: Optional[str] = Field(
        None,
        description="Unique identifier for this generation request"
    )
    file_id: Optional[str] = Field(
        None,
        description="Source file ID"
    )
    difficulty_levels: Optional[List[DifficultyLevel]] = Field(
        None,
        description="Difficulty levels used"
    )
    subject_id: Optional[int] = Field(
        None,
        description="Subject context"
    )
    grade_id: Optional[int] = Field(
        None,
        description="Grade context"
    )

    # Results
    questions_generated: Optional[int] = Field(
        None,
        description="Actual number of questions generated"
    )
    processing_time_seconds: Optional[float] = Field(
        None,
        description="Time taken to generate questions"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message if generation failed"
    )
    quality_score: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Quality score of generated questions (0-1)"
    )

    # Preview data
    sample_questions: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Sample of generated questions for preview"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "taxonomy_level": ["understand", "apply"],
                "num_questions": 10,
                "question_type": ["multiple_choice", "short_answer"],
                "questions_file": "/artifacts/questions/2024/01/15/physics_questions_abc123.json",
                "status": "completed",
                "created_at": "2024-01-15T10:30:00Z",
                "generation_id": "gen_xyz789",
                "file_id": "file_abc123",
                "difficulty_levels": ["medium", "hard"],
                "subject_id": 1,
                "grade_id": 2,
                "questions_generated": 10,
                "processing_time_seconds": 45.2,
                "error_message": None,
                "quality_score": 0.85,
                "sample_questions": [
                    {
                        "id": 1,
                        "type": "multiple_choice",
                        "question": "What is the speed of light in vacuum?",
                        "options": ["3×10^8 m/s", "3×10^6 m/s", "3×10^9 m/s", "3×10^7 m/s"],
                        "correct_answer": "3×10^8 m/s",
                        "difficulty": "medium",
                        "taxonomy_level": "remember"
                    }
                ]
            }
        }
    }