"""
Pydantic schemas for QGenAI API input/output validation.

This package contains all Pydantic models used for API request/response
validation and serialization.
"""

from .grade_schemas import GradeCreate, GradeResponse
from .subject_schemas import SubjectCreate, SubjectResponse
from .book_schemas import BookCreate, BookResponse
from .chapter_schemas import ChapterCreate, ChapterResponse
from .file_schemas import FileUploadResponse
from .question_schemas import QuestionGenerationResponse

__all__ = [
    "GradeCreate",
    "GradeResponse",
    "SubjectCreate",
    "SubjectResponse",
    "BookCreate",
    "BookResponse",
    "ChapterCreate",
    "ChapterResponse",
    "FileUploadResponse",
    "QuestionGenerationResponse",
]